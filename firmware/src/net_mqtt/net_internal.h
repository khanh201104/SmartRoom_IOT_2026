#ifndef SMARTROOM_NET_INTERNAL_H
#define SMARTROOM_NET_INTERNAL_H

// =========================================================================
// HEADER NOI BO CUA TV 2 - chi dung giua cac file trong firmware/src/net_mqtt/
// (Giao dien public van giu nguyen trong firmware/include/net_mqtt.h)
//
// KIEN TRUC 2 NHAN (DUAL-CORE):
//  - CORE 1 (loop() Arduino): hw_loop() cua TV 1 + net_loop() cua TV 2.
//    net_loop() KHONG BAO GIO block: ap dung lenh RPC/nguong vao g_ctx,
//    dong goi JSON telemetry/attributes roi day vao hang doi cho Core 0.
//  - CORE 0 (task "net_mqtt"): Wi-Fi, NTP, bat tay TLS 8883, PubSubClient,
//    Backoff reconnect, bo dem LittleFS. Duoc phep block (TLS mat vai giay)
//    ma KHONG lam cham nut bam / 4 luat tu dong cua TV 1 (< 0,2 s).
//  - Quy uoc an toan da luong: CHI Core 1 doc/ghi g_ctx. Task Core 0 khong
//    dung vao g_ctx, chi trao doi voi Core 1 qua 2 hang doi FreeRTOS.
// =========================================================================

#include <Arduino.h>
#include "net_mqtt.h"

// ---- wifi_ntp.cpp (Core 0) ----
bool wifi_on_backup();                   // true neu dang dung Hotspot 4G du phong
unsigned long wifi_connected_since_ms(); // millis() luc vao Wi-Fi gan nhat
bool ntp_is_synced();

// ---- json_codec.cpp (Core 1) ----
void codec_load_thresholds(SystemContext* ctx);   // nap nguong da luu NVS luc khoi dong

#endif // SMARTROOM_NET_INTERNAL_H
