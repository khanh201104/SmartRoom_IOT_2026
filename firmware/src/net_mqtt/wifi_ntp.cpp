#include <Arduino.h>
#include <WiFi.h>
#include <time.h>
#include "net_mqtt.h"

#if __has_include("secrets.h")
  #include "secrets.h"
#else
  #include "secrets.h.example"
#endif

static bool g_ntp_synced = false;
static bool g_use_backup = false;
static unsigned long g_last_wifi_attempt_ms = 0;

static void start_wifi_connect() {
    const char* ssid = g_use_backup ? BACKUP_SSID : WIFI_SSID;
    const char* pass = g_use_backup ? BACKUP_PASS : WIFI_PASS;
    Serial.printf("[TV2][WIFI] Dang ket noi toi %s...\n", ssid);
    WiFi.mode(WIFI_STA);
    WiFi.begin(ssid, pass);
    g_last_wifi_attempt_ms = millis();
}

void wifi_ntp_init() {
    start_wifi_connect();
}

bool wifi_is_connected() {
    return WiFi.status() == WL_CONNECTED;
}

void wifi_ntp_loop() {
    if (wifi_is_connected()) {
        if (!g_ntp_synced) {
            // Dong bo thoi gian chuan UTC (offset = 0) - bat buoc cho TLS & LittleFS
            configTime(0, 0, "pool.ntp.org", "time.google.com");
            struct tm timeinfo;
            if (getLocalTime(&timeinfo, 500)) {
                g_ntp_synced = true;
                Serial.println("[TV2][NTP] Da dong bo dong ho chuan UTC!");
            }
        }
        return;
    }

    // Neu qua 15s chua vao duoc Wi-Fi -> tu chuyen sang Hotspot 4G du phong
    if (millis() - g_last_wifi_attempt_ms > 15000UL) {
        g_use_backup = !g_use_backup;
        start_wifi_connect();
    }
}

uint64_t net_get_utc_ms() {
    struct timeval tv;
    gettimeofday(&tv, nullptr);
    if (tv.tv_sec < 1700000000L) {
        return 0; // Chua dong bo NTP xong
    }
    return (uint64_t)tv.tv_sec * 1000ULL + (uint64_t)(tv.tv_usec / 1000ULL);
}
