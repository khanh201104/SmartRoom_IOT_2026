#include <Arduino.h>
#include <cstring>
#include "config.h"
#include "hw_edge.h"

static SystemContext* g_ctx_ptr = nullptr;

static void set_source(const char* src) {
    strncpy(g_ctx_ptr->device.last_source, src, sizeof(g_ctx_ptr->device.last_source) - 1);
    g_ctx_ptr->device.last_source[sizeof(g_ctx_ptr->device.last_source) - 1] = '\0';
}

void hw_set_light(bool on, const char* source, bool is_manual_action) {
    if (!g_ctx_ptr) return;
    if (is_manual_action) {
        g_ctx_ptr->device.manual_light_override = true;
        g_ctx_ptr->device.manual_light_until_ms = millis() + MANUAL_OVERRIDE_MS;
    }
    if (g_ctx_ptr->device.light_on != on) {
        g_ctx_ptr->device.light_on = on;
        set_source(source);
        g_ctx_ptr->device.state_dirty = true;
        actuators_apply(g_ctx_ptr->device);
    }
}

void hw_set_fan(bool on, const char* source, bool is_manual_action) {
    if (!g_ctx_ptr) return;
    if (is_manual_action) {
        g_ctx_ptr->device.manual_fan_override = true;
        g_ctx_ptr->device.manual_fan_until_ms = millis() + MANUAL_OVERRIDE_MS;
    }
    if (g_ctx_ptr->device.fan_on != on) {
        g_ctx_ptr->device.fan_on = on;
        set_source(source);
        g_ctx_ptr->device.state_dirty = true;
        actuators_apply(g_ctx_ptr->device);
    }
}

void hw_set_away(bool on, const char* source) {
    if (!g_ctx_ptr) return;
    g_ctx_ptr->device.away_mode = on;
    if (!on) {
        g_ctx_ptr->device.buzzer_on = false;
    }
    set_source(source);
    g_ctx_ptr->device.state_dirty = true;
    actuators_apply(g_ctx_ptr->device);
}

void hw_set_auto(bool on, const char* source) {
    if (!g_ctx_ptr) return;
    g_ctx_ptr->device.auto_mode = on;
    if (on) {
        g_ctx_ptr->device.manual_light_override = false;
        g_ctx_ptr->device.manual_fan_override = false;
    }
    set_source(source);
    g_ctx_ptr->device.state_dirty = true;
}

void hw_silence_buzzer(const char* source) {
    if (!g_ctx_ptr) return;
    g_ctx_ptr->device.buzzer_on = false;
    set_source(source);
    g_ctx_ptr->device.state_dirty = true;
    actuators_apply(g_ctx_ptr->device);
}

static void run_edge_automation(SystemContext* ctx) {
    unsigned long now = millis();

    // Het thoi gian Manual Override -> tra lai quyen tu dong
    if (ctx->device.manual_light_override && now > ctx->device.manual_light_until_ms) {
        ctx->device.manual_light_override = false;
    }
    if (ctx->device.manual_fan_override && now > ctx->device.manual_fan_until_ms) {
        ctx->device.manual_fan_override = false;
    }

    // --- LUAT 3 & 4 (UU TIEN CAO NHAT): Bao dong chong trom & Qua nhiet ---
    bool intrusion = ctx->device.away_mode && (ctx->sensor.motion == 1);
    bool overheat  = ctx->sensor.dht_valid && (ctx->sensor.temp > ctx->cfg.temp_alarm);

    if (intrusion || overheat) {
        if (!ctx->device.buzzer_on) {
            ctx->device.buzzer_on = true;
            set_source("auto_alarm");
            ctx->device.state_dirty = true;
        }
        if (overheat && !ctx->device.fan_on) {
            hw_set_fan(true, "auto_overheat", false);
        }
    }

    if (!ctx->device.auto_mode) {
        return;
    }

    // --- LUAT 1: Den tu dong (PIR + LDR + Timeout) ---
    if (!ctx->device.manual_light_override) {
        bool is_dark = (ctx->sensor.light_pct < ctx->cfg.light_dark_th);
        unsigned long idle_ms = now - ctx->sensor.last_motion_ms;
        if (ctx->sensor.motion == 1 && is_dark && !ctx->device.away_mode) {
            hw_set_light(true, "auto", false);
        } else if (ctx->device.light_on &&
                   (idle_ms > ctx->cfg.no_motion_timeout_s * 1000UL || !is_dark)) {
            hw_set_light(false, "auto", false);
        }
    }

    // --- LUAT 2: Quat tu dong co Hysteresis (>32C bat, <30C tat) ---
    if (!ctx->device.manual_fan_override && ctx->sensor.dht_valid && !overheat) {
        if (!ctx->device.fan_on && ctx->sensor.temp > ctx->cfg.temp_fan_on) {
            hw_set_fan(true, "auto", false);
        } else if (ctx->device.fan_on && ctx->sensor.temp < ctx->cfg.temp_fan_off) {
            hw_set_fan(false, "auto", false);
        }
    }
}

void hw_init(SystemContext* ctx) {
    g_ctx_ptr = ctx;
    sensors_init();
    actuators_init();
    lcd_init_display();
}

void hw_loop() {
    if (!g_ctx_ptr) return;
    sensors_update(g_ctx_ptr);
    actuators_poll_buttons(g_ctx_ptr);
    run_edge_automation(g_ctx_ptr);
    actuators_apply(g_ctx_ptr->device);
    lcd_update_display(g_ctx_ptr);
}
