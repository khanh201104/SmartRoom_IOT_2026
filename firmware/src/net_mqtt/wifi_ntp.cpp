#include <Arduino.h>
#include <WiFi.h>
#include <time.h>
#include <sys/time.h>
#include "net_internal.h"

#if __has_include("secrets.h")
  #include "secrets.h"
#else
  #include "secrets.h.example"
#endif

// Qua 15s khong vao duoc Wi-Fi hien tai -> doi sang mang con lai (chinh <-> Hotspot 4G)
static const unsigned long WIFI_SWITCH_AFTER_MS = 15000UL;
// Moc 2023-11-14: dong ho nho hon moc nay nghia la chua dong bo NTP
static const time_t NTP_VALID_EPOCH = 1700000000L;

static bool g_use_backup = false;
static bool g_was_connected = false;
static bool g_ntp_started = false;
static bool g_ntp_logged = false;
static unsigned long g_last_attempt_ms = 0;
static unsigned long g_connected_since_ms = 0;

static void start_wifi_connect() {
    const char* ssid = g_use_backup ? BACKUP_SSID : WIFI_SSID;
    const char* pass = g_use_backup ? BACKUP_PASS : WIFI_PASS;
    Serial.printf("[TV2][WIFI] Dang ket noi toi \"%s\"%s...\n", ssid, g_use_backup ? " (du phong)" : "");
    WiFi.disconnect();
    WiFi.begin(ssid, pass);
    g_last_attempt_ms = millis();
}

void wifi_ntp_init() {
    WiFi.mode(WIFI_STA);
    WiFi.setSleep(false);        // Tat modem-sleep: giam tre lenh RPC tu Web (muc tieu <= 2s)
    WiFi.setAutoReconnect(true);
    start_wifi_connect();
}

bool wifi_is_connected() {
    return WiFi.status() == WL_CONNECTED;
}

bool wifi_on_backup() {
    return g_use_backup;
}

unsigned long wifi_connected_since_ms() {
    return g_connected_since_ms;
}

bool ntp_is_synced() {
    return time(nullptr) > NTP_VALID_EPOCH;
}

void wifi_ntp_loop() {
    unsigned long now = millis();

    if (wifi_is_connected()) {
        if (!g_was_connected) {
            g_was_connected = true;
            g_connected_since_ms = now;
            Serial.printf("[TV2][WIFI] Da vao \"%s\" | IP ESP32=%s | RSSI=%d dBm\n",
                          WiFi.SSID().c_str(), WiFi.localIP().toString().c_str(), WiFi.RSSI());
        }
        if (!g_ntp_started) {
            // Goi DUY NHAT 1 lan. SNTP tu chay ngam va tu dong bo lai dinh ky,
            // nen khong can (va khong duoc) goi lai/cho getLocalTime() trong vong lap.
            configTime(0, 0, "pool.ntp.org", "time.google.com");
            g_ntp_started = true;
        }
        if (!g_ntp_logged && ntp_is_synced()) {
            g_ntp_logged = true;
            Serial.printf("[TV2][NTP] Da dong bo gio UTC: %lu\n", (unsigned long)time(nullptr));
        }
        return;
    }

    if (g_was_connected) {
        // Vua rot mang: cho ESP32 tu ket noi lai mang cu trong 15s truoc khi doi mang
        g_was_connected = false;
        g_last_attempt_ms = now;
        Serial.println("[TV2][WIFI] Mat ket noi Wi-Fi -> chuyen Edge Mode, luu dem LittleFS");
    }

    if (now - g_last_attempt_ms > WIFI_SWITCH_AFTER_MS) {
        g_use_backup = !g_use_backup;
        start_wifi_connect();
    }
}

uint64_t net_get_utc_ms() {
    struct timeval tv;
    gettimeofday(&tv, nullptr);
    if (tv.tv_sec < NTP_VALID_EPOCH) {
        return 0; // Chua dong bo NTP
    }
    return (uint64_t)tv.tv_sec * 1000ULL + (uint64_t)(tv.tv_usec / 1000);
}
