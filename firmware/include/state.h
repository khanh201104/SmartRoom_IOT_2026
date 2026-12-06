#ifndef SMARTROOM_STATE_H
#define SMARTROOM_STATE_H

#include <Arduino.h>

// =========================================================================
// HOP DONG DU LIEU DUNG CHUNG GIUA TV 1 (hw_edge) VA TV 2 (net_mqtt)
// Chi thay doi file nay qua Pull Request duoc ca TV 1, TV 2 va TV 3 duyet!
// =========================================================================

struct SensorData {
    float temp = 0.0f;          // Do C (DHT22)
    float hum = 0.0f;           // %RH  (DHT22)
    int light_pct = 50;         // 0..100% (LDR tren ADC1)
    int motion = 0;             // 0 = khong nguoi, 1 = co chuyen dong (PIR)
    bool dht_valid = false;
    unsigned long last_motion_ms = 0;
};

struct DeviceState {
    bool light_on = false;
    bool fan_on = false;
    bool buzzer_on = false;
    bool away_mode = false;     // Che do vang nha (chong trom)
    bool auto_mode = true;      // Bat/tat 4 luat tu dong hoa
    bool is_online = false;     // Trang thai ket noi MQTTS
    bool state_dirty = false;   // true -> TV 2 gui ngay Client Attributes len Web
    bool manual_light_override = false;
    bool manual_fan_override = false;
    unsigned long manual_light_until_ms = 0;
    unsigned long manual_fan_until_ms = 0;
    char last_source[24] = "boot"; // "boot", "auto", "local_button", "remote"
    int offline_buffered_count = 0;
};

struct Thresholds {
    float temp_fan_on = 32.0f;   // Bat quat khi T > 32C
    float temp_fan_off = 30.0f;  // Tat quat khi T < 30C (Hysteresis 2C)
    float temp_alarm = 38.0f;    // Qua nhiet > 38C -> bat quat + hu coi
    int light_dark_th = 40;      // Troi toi khi light_pct < 40%
    unsigned long no_motion_timeout_s = 60; // Tat den sau 60s khong nguoi
};

struct SystemContext {
    SensorData sensor;
    DeviceState device;
    Thresholds cfg;
};

extern SystemContext g_ctx;

#endif // SMARTROOM_STATE_H
