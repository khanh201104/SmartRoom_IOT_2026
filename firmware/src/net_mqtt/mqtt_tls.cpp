#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <atomic>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/task.h>
#include "config.h"
#include "net_internal.h"

#if __has_include("secrets.h")
  #include "secrets.h"
#else
  #include "secrets.h.example"
#endif

#if __has_include("ca_cert.h")
  #include "ca_cert.h"
#else
  #include "ca_cert.h.example"
#endif

// Chap nhan ca 2 ten macro token (secrets.h.example dung TB_ACCESS_TOKEN, mot so ban mau dung TB_TOKEN)
#if !defined(TB_ACCESS_TOKEN) && defined(TB_TOKEN)
  #define TB_ACCESS_TOKEN TB_TOKEN
#endif
#ifndef TB_ACCESS_TOKEN
  #error "Thieu TB_ACCESS_TOKEN trong firmware/include/secrets.h"
#endif
#ifndef TB_MQTTS_PORT
  #define TB_MQTTS_PORT 8883
#endif
// IP may ThingsBoard khi ESP32 dung Hotspot 4G (laptop thuong nhan IP khac).
// Khai bao BACKUP_TB_HOST trong secrets.h neu can; khong co thi dung chung TB_HOST.
#ifndef BACKUP_TB_HOST
  #define BACKUP_TB_HOST TB_HOST
#endif

// ---- Topic theo hop dong giao tiep (README muc 2 & docs/TEAM_HANDOVER.md muc 3) ----
static const char TOPIC_TELEMETRY[]  = "v1/devices/me/telemetry";
static const char TOPIC_ATTRIBUTES[] = "v1/devices/me/attributes";
static const char TOPIC_RPC_REQ[]    = "v1/devices/me/rpc/request/";
static const char TOPIC_RPC_RESP[]   = "v1/devices/me/rpc/response/";
static const char TOPIC_ATTR_REQ[]   = "v1/devices/me/attributes/request/1";
static const char TOPIC_ATTR_RESP[]  = "v1/devices/me/attributes/response/";
static const char SHARED_KEYS_REQ[]  =
    "{\"sharedKeys\":\"temp_fan_on,temp_fan_off,temp_alarm,light_th,timeout_s\"}";

// ---- Thong so module mang ----
static const uint32_t      NET_TASK_STACK       = 12288;   // bat tay TLS can stack lon
static const BaseType_t    NET_TASK_CORE        = 0;       // Core 0: Wi-Fi/TLS | Core 1: loop()
static const UBaseType_t   QUEUE_DEPTH          = 12;
static const size_t        TOPIC_MAX            = 64;
static const size_t        PAYLOAD_MAX          = 384;
static const unsigned long BACKOFF_MIN_MS       = 2000UL;  // 2s -> 4s -> 8s -> 16s -> 30s
static const unsigned long BACKOFF_MAX_MS       = 30000UL;
static const unsigned long DRAIN_INTERVAL_MS    = 200UL;   // gui bu 200ms/goi (README 4.2.C)
static const unsigned long NTP_WAIT_MAX_MS      = 20000UL; // cho NTP toi da 20s truoc khi bat tay TLS
static const unsigned long ATTR_MIN_INTERVAL_MS = 100UL;   // toi da 10 lan gui attributes / giay

enum OutKind : uint8_t { OUT_TELEMETRY = 0, OUT_ATTRIBUTES = 1, OUT_RPC_RESPONSE = 2 };

struct InMsg {                 // Core 0 -> Core 1: lenh RPC, nguong Shared Attributes
    char topic[TOPIC_MAX];
    char payload[PAYLOAD_MAX];
};

struct OutMsg {                // Core 1 -> Core 0: telemetry, Client Attributes, phan hoi RPC
    uint8_t kind;
    bool has_ts;
    char topic[TOPIC_MAX];
    char payload[PAYLOAD_MAX];
};

static WiFiClientSecure g_tls_client;
static PubSubClient     g_mqtt(g_tls_client);

static SystemContext*        g_ctx_net = nullptr;   // chi dung tren Core 1
static QueueHandle_t         g_in_q = nullptr;
static QueueHandle_t         g_out_q = nullptr;
static std::atomic<bool>     g_online{false};       // Core 0 ghi, Core 1 doc
static std::atomic<int>      g_buffered{0};         // Core 0 ghi, Core 1 doc
static std::atomic<uint32_t> g_connect_count{0};

// =========================================================================
//                      PHAN CHAY TREN CORE 0 (task mang)
// =========================================================================

static const char* mqtt_rc_hint(int rc) {
    switch (rc) {
        case -4: return "het thoi gian cho CONNACK (server qua tai/dang khoi dong)";
        case -3: return "mat ket noi giua chung";
        case -2: return "khong mo duoc TCP/TLS: sai IP/cong, firewall, server tat, hoac chung chi CA/SAN";
        case -1: return "da ngat ket noi";
        case 1:  return "sai phien ban giao thuc";
        case 2:  return "client id bi tu choi";
        case 3:  return "broker khong san sang";
        case 4:  return "sai Access Token";
        case 5:  return "khong duoc phep (sai Access Token)";
        default: return "khong ro";
    }
}

// Callback PubSubClient (Core 0): KHONG dung vao g_ctx, chi chep ban tin vao hang doi
static void on_mqtt_message(char* topic, byte* payload, unsigned int length) {
    if (strlen(topic) >= TOPIC_MAX || length >= PAYLOAD_MAX) {
        Serial.printf("[TV2][MQTT] Bo qua ban tin qua dai (%u bytes) tu %s\n", length, topic);
        return;
    }
    InMsg m;
    strncpy(m.topic, topic, TOPIC_MAX - 1);
    m.topic[TOPIC_MAX - 1] = '\0';
    memcpy(m.payload, payload, length);
    m.payload[length] = '\0';
    Serial.printf("[TV2][MQTT] RX %s => %s\n", m.topic, m.payload);
    if (xQueueSend(g_in_q, &m, 0) != pdTRUE) {
        Serial.println("[TV2][MQTT] Hang doi lenh day, bo qua ban tin!");
    }
}

// Yeu cau TEAM_HANDOVER 4.2: dong bo gio UTC qua NTP TRUOC khi bat tay TLS
// (de kiem tra han chung chi & gan ts). Neu mang khong ra Internet thi sau 20s van thu.
static bool ntp_ready_for_tls() {
    static bool waiting_logged = false;
    static bool timeout_logged = false;
    if (ntp_is_synced()) {
        waiting_logged = false;
        timeout_logged = false;
        return true;
    }
    if (millis() - wifi_connected_since_ms() >= NTP_WAIT_MAX_MS) {
        if (!timeout_logged) {
            timeout_logged = true;
            Serial.println("[TV2][NTP] Qua 20s chua co gio NTP (mang khong ra Internet?) -> van thu ket noi TLS");
        }
        return true;
    }
    if (!waiting_logged) {
        waiting_logged = true;
        Serial.println("[TV2][NTP] Dang cho dong bo gio UTC truoc khi bat tay TLS...");
    }
    return false;
}

static unsigned long g_backoff_ms = BACKOFF_MIN_MS;   // thoi gian cho cua lan that bai KE TIEP
static unsigned long g_wait_ms = 0;                   // dang cho bao lau truoc lan thu nay (0 = thu ngay)
static unsigned long g_last_try_ms = 0;

static void mqtt_try_connect() {
    unsigned long now = millis();
    if (now - g_last_try_ms < g_wait_ms) return;
    g_last_try_ms = now;

    const char* host = wifi_on_backup() ? BACKUP_TB_HOST : TB_HOST;
    g_mqtt.setServer(host, TB_MQTTS_PORT);
    String client_id = "SmartRoom_" + String((uint32_t)ESP.getEfuseMac(), HEX);

    Serial.printf("[TV2][MQTTS] Ket noi %s:%u ...\n", host, (unsigned)TB_MQTTS_PORT);
    unsigned long t0 = millis();
    if (g_mqtt.connect(client_id.c_str(), TB_ACCESS_TOKEN, nullptr)) {
        uint32_t nth = ++g_connect_count;
        Serial.printf("[TV2][MQTTS] Ket noi TLS thanh cong sau %lu ms (lan %u, da xac minh CA)\n",
                      millis() - t0, (unsigned)nth);
        g_backoff_ms = BACKOFF_MIN_MS;
        g_wait_ms = 0;                    // lan rot mang sau se thu lai ngay, roi 2s, 4s, 8s...
        g_mqtt.subscribe("v1/devices/me/rpc/request/+", 1);
        g_mqtt.subscribe(TOPIC_ATTRIBUTES, 1);
        g_mqtt.subscribe("v1/devices/me/attributes/response/+", 1);
        // Subscribe chi nhan thay doi MOI -> phai hoi lai nguong hien tai sau moi lan ket noi
        g_mqtt.publish(TOPIC_ATTR_REQ, SHARED_KEYS_REQ);
        g_online = true;
    } else {
        int rc = g_mqtt.state();
        char tls_err[100] = "-";
        g_tls_client.lastError(tls_err, sizeof(tls_err));
        g_last_try_ms = millis();                                   // Tinh thoi gian cho tu luc that bai
        g_wait_ms = g_backoff_ms;                                   // Exponential Backoff:
        g_backoff_ms = min(g_backoff_ms * 2UL, BACKOFF_MAX_MS);     // 2s -> 4s -> 8s -> 16s -> 30s
        Serial.printf("[TV2][MQTTS] That bai rc=%d (%s) | TLS: %s | thu lai sau %lus\n",
                      rc, mqtt_rc_hint(rc), tls_err, g_wait_ms / 1000UL);
    }
}

static void handle_outbound() {
    OutMsg m;
    while (xQueueReceive(g_out_q, &m, 0) == pdTRUE) {
        bool connected = g_mqtt.connected();
        if (m.kind == OUT_TELEMETRY) {
            // Con hang doi cu thi xep ban moi xuong cuoi de giu dung thu tu thoi gian
            if (connected && (buffer_count() == 0 || !m.has_ts) &&
                g_mqtt.publish(TOPIC_TELEMETRY, m.payload)) {
                continue;
            }
            if (m.has_ts) {
                buffer_push(String(m.payload), nullptr);
                Serial.printf("[TV2][BUF] %s -> luu dem LittleFS (%d/%d)\n",
                              connected ? "Dang gui bu" : "Mat mang", buffer_count(), MAX_OFFLINE_BUFFER);
            } else {
                // Chua co gio NTP thi khong luu: gui bu sau se bi gan sai moc thoi gian
                Serial.println("[TV2][BUF] Chua dong bo NTP -> khong luu dem ban tin nay");
            }
        } else if (connected) {
            // Attributes / phan hoi RPC: mat mang thi bo, vi khi online lai Core 1 se gui lai trang thai that
            g_mqtt.publish(m.topic, m.payload);
        }
    }
}

static unsigned long g_last_drain_ms = 0;

// Xa hang doi LittleFS: moi 200ms gui 1 goi, giu nguyen "ts" qua khu de bieu do noi lien
static void drain_offline_buffer() {
    if (!g_mqtt.connected() || buffer_count() == 0) return;
    unsigned long now = millis();
    if (now - g_last_drain_ms < DRAIN_INTERVAL_MS) return;
    g_last_drain_ms = now;

    String line;
    if (buffer_peek(line) && g_mqtt.publish(TOPIC_TELEMETRY, line.c_str())) {
        buffer_pop(nullptr);
        Serial.printf("[TV2][BUF] Da gui bu 1 goi, con lai %d goi\n", buffer_count());
    }
}

static void net_task(void*) {
    for (;;) {
        wifi_ntp_loop();

        if (wifi_is_connected()) {
            if (g_mqtt.connected()) {
                g_mqtt.loop();
            } else {
                if (g_online) {
                    g_online = false;
                    Serial.println("[TV2][MQTTS] Mat ket noi broker -> Edge Mode, bat dau Backoff");
                }
                if (ntp_ready_for_tls()) mqtt_try_connect();
            }
        } else {
            if (g_mqtt.connected()) g_mqtt.disconnect();
            g_online = false;
        }

        handle_outbound();
        drain_offline_buffer();
        g_buffered = buffer_count();

        vTaskDelay(pdMS_TO_TICKS(10));   // nhuong CPU cho Wi-Fi stack & idle task (tranh watchdog)
    }
}

// =========================================================================
//                    PHAN CHAY TREN CORE 1 (cung loop() voi TV 1)
// =========================================================================

static bool enqueue_out(uint8_t kind, const char* topic, const String& payload, bool has_ts) {
    if (payload.length() >= PAYLOAD_MAX) {
        Serial.printf("[TV2][ERR] JSON qua dai (%u bytes), bo qua\n", (unsigned)payload.length());
        return false;
    }
    OutMsg m;
    m.kind = kind;
    m.has_ts = has_ts;
    strncpy(m.topic, topic, TOPIC_MAX - 1);
    m.topic[TOPIC_MAX - 1] = '\0';
    memcpy(m.payload, payload.c_str(), payload.length() + 1);
    return xQueueSend(g_out_q, &m, 0) == pdTRUE;
}

void net_init(SystemContext* ctx) {
    g_ctx_net = ctx;

    // Nguong lan cuoi nhan tu Web (luu NVS) -> khoi dong luc mat mang van dung nguong moi
    codec_load_thresholds(ctx);

    buffer_init(ctx);
    g_buffered = buffer_count();
    ctx->device.is_online = false;

    g_in_q  = xQueueCreate(QUEUE_DEPTH, sizeof(InMsg));
    g_out_q = xQueueCreate(QUEUE_DEPTH, sizeof(OutMsg));

    // Bat buoc xac minh chung chi may chu bang Root CA (KHONG bao gio tat buoc xac minh nay)
    g_tls_client.setCACert(ROOT_CA_CERT);
    g_tls_client.setHandshakeTimeout(10);   // giay; mac dinh rat lau neu server treo giua chung
    g_mqtt.setBufferSize(1024);
    g_mqtt.setKeepAlive(10);                // phat hien mat ket noi nhanh hon (giay)
    g_mqtt.setSocketTimeout(5);             // cho CONNACK toi da 5s
    g_mqtt.setCallback(on_mqtt_message);

    wifi_ntp_init();
    xTaskCreatePinnedToCore(net_task, "net_mqtt", NET_TASK_STACK, nullptr, 1, nullptr, NET_TASK_CORE);
    Serial.println("[TV2][NET] Task mang da chay tren Core 0");
}

static unsigned long g_last_telemetry_ms = 0;
static unsigned long g_last_attr_ms = 0;
static bool g_prev_online = false;
static int g_prev_buffered = 0;

void net_loop() {
    if (!g_ctx_net || !g_in_q || !g_out_q) return;
    SystemContext* ctx = g_ctx_net;
    unsigned long now = millis();

    // 0. Cap nhat co ONLINE/OFFLINE cho LCD (TV 1) va so ban tin dang cho gui bu
    bool online = g_online;
    int buffered = g_buffered;
    if ((online && !g_prev_online) || (online && g_prev_buffered > 0 && buffered == 0)) {
        ctx->device.state_dirty = true;   // vua online lai hoac vua xa bu xong -> dong bo Web ngay
    }
    g_prev_online = online;
    g_prev_buffered = buffered;
    ctx->device.is_online = online;
    ctx->device.offline_buffered_count = buffered;

    // 1. Ap dung lenh tu Cloud. Chay tren Core 1 nen khong tranh chap voi hw_loop() cua TV 1
    InMsg in;
    while (xQueueReceive(g_in_q, &in, 0) == pdTRUE) {
        if (strncmp(in.topic, TOPIC_RPC_REQ, sizeof(TOPIC_RPC_REQ) - 1) == 0) {
            const char* req_id = in.topic + sizeof(TOPIC_RPC_REQ) - 1;
            String resp;
            codec_handle_rpc(in.payload, ctx, resp);   // goi hw_set_*() cua TV 1 -> doi GPIO ngay
            String resp_topic = String(TOPIC_RPC_RESP) + req_id;
            enqueue_out(OUT_RPC_RESPONSE, resp_topic.c_str(), resp, false);
        } else if (strcmp(in.topic, TOPIC_ATTRIBUTES) == 0 ||
                   strncmp(in.topic, TOPIC_ATTR_RESP, sizeof(TOPIC_ATTR_RESP) - 1) == 0) {
            codec_handle_shared_attributes(in.payload, ctx);
        }
    }

    // 2. Trang thai that thay doi -> gui Client Attributes de Web doi mau nut
    if (online && ctx->device.state_dirty && (now - g_last_attr_ms >= ATTR_MIN_INTERVAL_MS)) {
        g_last_attr_ms = now;
        if (enqueue_out(OUT_ATTRIBUTES, TOPIC_ATTRIBUTES, codec_build_attributes_json(ctx), false)) {
            ctx->device.state_dirty = false;
        }
    }

    // 3. Telemetry dinh ky 5s. Task Core 0 tu quyet dinh gui ngay hay luu dem LittleFS
    if (now - g_last_telemetry_ms >= TELEMETRY_INTERVAL_MS) {
        g_last_telemetry_ms = now;
        uint64_t ts = net_get_utc_ms();
        if (!enqueue_out(OUT_TELEMETRY, TOPIC_TELEMETRY, codec_build_telemetry_json(ctx, ts), ts > 0)) {
            Serial.println("[TV2][WARN] Hang doi gui day, bo 1 ban tin telemetry");
        }
    }
}
