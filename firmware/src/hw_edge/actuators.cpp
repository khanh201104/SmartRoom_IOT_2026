#include <Arduino.h>
#include "config.h"
#include "hw_edge.h"

// =========================================================================
// CO CAU CHAP HANH (TV 1): Den = Relay 1 + LED xanh la (GPIO26),
// Quat = Relay 2 + LED do (GPIO25), Coi chu dong (GPIO18),
// 2 nut bam cuc bo (GPIO32, GPIO33).
// =========================================================================

// Module coi thuc te KICH MUC THAP: LOW = keu, HIGH = im.
// Dat o day vi config.h la file khoa cung dung chung; dung #ifndef de sau nay
// nhom co the chuyen 2 macro nay vao config.h ma khong phai sua file nay.
#ifndef BUZZER_ON_LEVEL
#define BUZZER_ON_LEVEL  LOW
#define BUZZER_OFF_LEVEL HIGH
#endif

// Nut bam da chong doi (INPUT_PULLUP: nha = HIGH, bam = LOW).
struct Button {
    uint8_t pin;
    int stable;                  // muc logic da on dinh (sau chong doi)
    int last_raw;                // muc doc tho lan truoc
    unsigned long raw_change_ms; // thoi diem muc tho doi lan cuoi
    unsigned long press_start_ms;// thoi diem bat dau bam (de do thoi gian giu)
    bool long_handled;           // da xu ly "giu lau" cho lan bam nay chua
};

static Button g_btn_light = {PIN_BTN_LIGHT, HIGH, HIGH, 0, 0, false};
static Button g_btn_fan   = {PIN_BTN_FAN,   HIGH, HIGH, 0, 0, false};

// Tra ve true khi muc da on dinh vua thay doi. Chi chap nhan muc moi khi tin
// hieu tho giu nguyen >= DEBOUNCE_DELAY_MS (50 ms) -> loc rung tiep diem cua
// nut 6x6 mm (tiep diem co hoc rung vai ms tao nhieu xung gia).
static bool button_update(Button& b, unsigned long now) {
    int raw = digitalRead(b.pin);
    if (raw != b.last_raw) {
        b.last_raw = raw;
        b.raw_change_ms = now;
    }
    if (raw != b.stable && (now - b.raw_change_ms) >= DEBOUNCE_DELAY_MS) {
        b.stable = raw;
        return true;
    }
    return false;
}

void actuators_init() {
    // Khoi tao coi TRUOC TIEN: ghi muc tat (HIGH) ca truoc va ngay sau khi
    // chuyen chan sang OUTPUT -> coi kich muc thap khong hu luc khoi dong.
    digitalWrite(PIN_BUZZER, BUZZER_OFF_LEVEL);
    pinMode(PIN_BUZZER, OUTPUT);
    digitalWrite(PIN_BUZZER, BUZZER_OFF_LEVEL);

    // Jumper relay dat o H -> RELAY_ON_LEVEL = HIGH (config.h); ban dau tat.
    pinMode(PIN_LIGHT_OUT, OUTPUT);
    pinMode(PIN_FAN_OUT, OUTPUT);
    digitalWrite(PIN_LIGHT_OUT, RELAY_OFF_LEVEL);
    digitalWrite(PIN_FAN_OUT, RELAY_OFF_LEVEL);

    // Nut noi xuong GND, dung dien tro keo len noi -> khong can tro ngoai.
    pinMode(PIN_BTN_LIGHT, INPUT_PULLUP);
    pinMode(PIN_BTN_FAN, INPUT_PULLUP);
}

// Xuat trang thai logic ra chan GPIO (goi moi vong lap).
void actuators_apply(const DeviceState& dev) {
    digitalWrite(PIN_LIGHT_OUT, dev.light_on  ? RELAY_ON_LEVEL  : RELAY_OFF_LEVEL);
    digitalWrite(PIN_FAN_OUT,   dev.fan_on    ? RELAY_ON_LEVEL  : RELAY_OFF_LEVEL);
    digitalWrite(PIN_BUZZER,    dev.buzzer_on ? BUZZER_ON_LEVEL : BUZZER_OFF_LEVEL);
}

void actuators_poll_buttons(SystemContext* ctx) {
    unsigned long now = millis();

    // --- Nut 1 (GPIO32): moi lan bam dao trang thai Den (kich hoat manual override) ---
    if (button_update(g_btn_light, now) && g_btn_light.stable == LOW) {
        hw_set_light(!ctx->device.light_on, "local_button", true);
        Serial.printf("[TV1][BTN1] Den -> %s\n", ctx->device.light_on ? "ON" : "OFF");
    }

    // --- Nut 2 (GPIO33): bam ngan dao Quat, giu >= 2 s tat coi ---
    if (button_update(g_btn_fan, now)) {
        if (g_btn_fan.stable == LOW) {
            // Bat dau bam: ghi lai thoi diem de do thoi gian giu.
            g_btn_fan.press_start_ms = now;
            g_btn_fan.long_handled = false;
        } else if (!g_btn_fan.long_handled) {
            // Nha ra truoc 2 s -> bam ngan.
            hw_set_fan(!ctx->device.fan_on, "local_button", true);
            Serial.printf("[TV1][BTN2] Quat -> %s\n", ctx->device.fan_on ? "ON" : "OFF");
        }
    }
    // Giu lau: xu ly ngay khi dang giu du 2 s (nguoi dung nghe coi tat luon),
    // luc nha ra khong dao quat nua.
    if (g_btn_fan.stable == LOW && !g_btn_fan.long_handled &&
        (now - g_btn_fan.press_start_ms) >= BTN_LONG_PRESS_MS) {
        g_btn_fan.long_handled = true;
        hw_silence_buzzer("local_button");
        Serial.println("[TV1][BTN2] Giu 2s -> Tat coi");
    }
}
