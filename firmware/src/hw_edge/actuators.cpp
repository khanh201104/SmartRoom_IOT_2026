#include <Arduino.h>
#include "config.h"
#include "hw_edge.h"

static int g_btn1_last = HIGH;
static unsigned long g_btn1_change_ms = 0;

static int g_btn2_last = HIGH;
static unsigned long g_btn2_press_start_ms = 0;
static bool g_btn2_long_handled = false;

void actuators_init() {
    pinMode(PIN_LIGHT_OUT, OUTPUT);
    pinMode(PIN_FAN_OUT, OUTPUT);
    pinMode(PIN_BUZZER, OUTPUT);

    digitalWrite(PIN_LIGHT_OUT, RELAY_OFF_LEVEL);
    digitalWrite(PIN_FAN_OUT, RELAY_OFF_LEVEL);
    digitalWrite(PIN_BUZZER, LOW);

    pinMode(PIN_BTN_LIGHT, INPUT_PULLUP);
    pinMode(PIN_BTN_FAN, INPUT_PULLUP);
}

void actuators_apply(const DeviceState& dev) {
    digitalWrite(PIN_LIGHT_OUT, dev.light_on ? RELAY_ON_LEVEL : RELAY_OFF_LEVEL);
    digitalWrite(PIN_FAN_OUT,   dev.fan_on   ? RELAY_ON_LEVEL : RELAY_OFF_LEVEL);
    digitalWrite(PIN_BUZZER,    dev.buzzer_on ? HIGH : LOW);
}

void actuators_poll_buttons(SystemContext* ctx) {
    unsigned long now = millis();

    // --- Nut 1 (GPIO 32): Bam de dao trang thai Den cuc bo ---
    int b1 = digitalRead(PIN_BTN_LIGHT);
    if (b1 != g_btn1_last && (now - g_btn1_change_ms) > DEBOUNCE_DELAY_MS) {
        g_btn1_change_ms = now;
        g_btn1_last = b1;
        if (b1 == LOW) {
            hw_set_light(!ctx->device.light_on, "local_button", true);
            Serial.printf("[TV1][BTN1] Den -> %s\n", ctx->device.light_on ? "ON" : "OFF");
        }
    }

    // --- Nut 2 (GPIO 33): Bam ngan dao Quat | Giu >= 2s tat coi bao dong ---
    int b2 = digitalRead(PIN_BTN_FAN);
    if (b2 == LOW && g_btn2_last == HIGH) {
        g_btn2_press_start_ms = now;
        g_btn2_long_handled = false;
    } else if (b2 == LOW && !g_btn2_long_handled && (now - g_btn2_press_start_ms) >= BTN_LONG_PRESS_MS) {
        g_btn2_long_handled = true;
        hw_silence_buzzer("local_button");
        Serial.println("[TV1][BTN2] Giu 2s -> Tat coi bao dong cuc bo");
    } else if (b2 == HIGH && g_btn2_last == LOW) {
        if (!g_btn2_long_handled && (now - g_btn2_press_start_ms) > DEBOUNCE_DELAY_MS) {
            hw_set_fan(!ctx->device.fan_on, "local_button", true);
            Serial.printf("[TV1][BTN2] Quat -> %s\n", ctx->device.fan_on ? "ON" : "OFF");
        }
    }
    g_btn2_last = b2;
}
