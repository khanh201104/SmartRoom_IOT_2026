#include <Arduino.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include "config.h"
#include "net_mqtt.h"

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

static SystemContext* g_net_ctx = nullptr;
static WiFiClientSecure g_tls_client;
static PubSubClient g_mqtt(g_tls_client);

static unsigned long g_last_reconnect_ms = 0;
static unsigned long g_backoff_ms = 2000UL;
static unsigned long g_last_telemetry_ms = 0;
static unsigned long g_last_drain_ms = 0;

static void on_mqtt_message(char* topic, byte* payload, unsigned int length) {
    String msg;
    msg.reserve(length + 1);
    for (unsigned int i = 0; i < length; i++) msg += (char)payload[i];

    String t(topic);
    Serial.printf("[TV2][MQTT] RX %s => %s\n", topic, msg.c_str());

    if (t.startsWith("v1/devices/me/rpc/request/")) {
        String req_id = t.substring(strlen("v1/devices/me/rpc/request/"));
        String resp;
        codec_handle_rpc(msg.c_str(), g_net_ctx, resp);
        String resp_topic = "v1/devices/me/rpc/response/" + req_id;
        g_mqtt.publish(resp_topic.c_str(), resp.c_str());
    } else if (t == "v1/devices/me/attributes") {
        codec_handle_shared_attributes(msg.c_str(), g_net_ctx);
    }
}

static void try_reconnect_mqtt() {
    unsigned long now = millis();
    if (now - g_last_reconnect_ms < g_backoff_ms) return;
    g_last_reconnect_ms = now;

    Serial.printf("[TV2][MQTTS] Ket noi %s:%d (backoff=%lus)...\n", TB_HOST, TB_MQTTS_PORT, g_backoff_ms / 1000UL);
    String client_id = "SmartRoom_" + String((uint32_t)ESP.getEfuseMac(), HEX);

    if (g_mqtt.connect(client_id.c_str(), TB_ACCESS_TOKEN, nullptr)) {
        Serial.println("[TV2][MQTTS] Ket noi TLS thanh cong!");
        g_backoff_ms = 2000UL;
        g_net_ctx->device.is_online = true;
        g_net_ctx->device.state_dirty = true; // Dong bo lai trang thai that ngay khi online
        g_mqtt.subscribe("v1/devices/me/rpc/request/+");
        g_mqtt.subscribe("v1/devices/me/attributes");
    } else {
        Serial.printf("[TV2][MQTTS] That bai (rc=%d)\n", g_mqtt.state());
        g_net_ctx->device.is_online = false;
        g_backoff_ms = min(g_backoff_ms * 2UL, 30000UL); // Exponential Backoff max 30s
    }
}

void net_init(SystemContext* ctx) {
    g_net_ctx = ctx;
    buffer_init(ctx);
    wifi_ntp_init();

    // Xac minh chung chi CA - TUYET DOI KHONG dung setInsecure()
    g_tls_client.setCACert(ROOT_CA_CERT);
    g_mqtt.setServer(TB_HOST, TB_MQTTS_PORT);
    g_mqtt.setBufferSize(1024);
    g_mqtt.setCallback(on_mqtt_message);
}

void net_loop() {
    if (!g_net_ctx) return;
    wifi_ntp_loop();

    if (wifi_is_connected()) {
        if (!g_mqtt.connected()) {
            g_net_ctx->device.is_online = false;
            try_reconnect_mqtt();
        } else {
            g_net_ctx->device.is_online = true;
            g_mqtt.loop();
        }
    } else {
        g_net_ctx->device.is_online = false;
    }

    unsigned long now = millis();

    // 1. Dong bo ngay trang thai that (Client Attributes) khi co thay doi
    if (g_net_ctx->device.is_online && g_net_ctx->device.state_dirty) {
        String attr = codec_build_attributes_json(g_net_ctx);
        if (g_mqtt.publish("v1/devices/me/attributes", attr.c_str())) {
            g_net_ctx->device.state_dirty = false;
        }
    }

    // 2. Xa hang doi gui bu LittleFS (moi 200ms/goi de khong nghen mang)
    if (g_net_ctx->device.is_online && buffer_count() > 0 && (now - g_last_drain_ms >= 200UL)) {
        g_last_drain_ms = now;
        String queued;
        if (buffer_peek(queued) && g_mqtt.publish("v1/devices/me/telemetry", queued.c_str())) {
            buffer_pop(g_net_ctx);
            Serial.printf("[TV2][BUF] Da gui bu 1 goi, con lai %d goi.\n", buffer_count());
        }
    }

    // 3. Gui telemetry dinh ky 5 giay (hoac luu dem LittleFS neu dang mat mang)
    if (now - g_last_telemetry_ms >= TELEMETRY_INTERVAL_MS) {
        g_last_telemetry_ms = now;
        String payload = codec_build_telemetry_json(g_net_ctx, net_get_utc_ms());
        if (g_net_ctx->device.is_online && buffer_count() == 0) {
            if (!g_mqtt.publish("v1/devices/me/telemetry", payload.c_str())) {
                buffer_push(payload, g_net_ctx);
            }
        } else {
            buffer_push(payload, g_net_ctx);
            Serial.printf("[TV2][OFFLINE] Da luu dem LittleFS (%d/%d).\n", buffer_count(), MAX_OFFLINE_BUFFER);
        }
    }
}
