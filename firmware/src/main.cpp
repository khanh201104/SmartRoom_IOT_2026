#include <Arduino.h>
#include "config.h"
#include "state.h"
#include "hw_edge.h"
#include "net_mqtt.h"

// Bien trang thai dung chung duy nhat giua TV 1 (hw_edge) va TV 2 (net_mqtt)
SystemContext g_ctx;

void setup() {
    Serial.begin(115200);
    delay(300);
    Serial.println();
    Serial.println("=== SmartRoom Mini IoT (IT4735) - Booting ===");
    Serial.printf("Firmware version: %s | Schema v%d\n", FW_VERSION, SCHEMA_VERSION);

    hw_init(&g_ctx);   // TV 1: Khoi tao cam bien, LCD, Relay/LED, nut bam
    net_init(&g_ctx);  // TV 2: Khoi tao LittleFS, Wi-Fi, NTP UTC, MQTTS TLS
}

void loop() {
    // Vong lap non-blocking: KHONG dung delay() o day!
    hw_loop();         // TV 1: Doc cam bien, nut bam cuc bo, 4 luat tu dong, LCD
    net_loop();        // TV 2: Duy tri Wi-Fi/MQTTS, gui telemetry, xu ly RPC & gui bu LittleFS
}
