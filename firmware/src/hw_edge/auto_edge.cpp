#include <Arduino.h>
#include <cstring>
#include "config.h"
#include "hw_edge.h"

// =========================================================================
// TU DONG HOA TAI BIEN (TV 1): hw_init/hw_loop, cac ham hw_set_* (TV 2 goi
// khi nhan RPC tu Web) va 4 luat tu dong. Cac luat chi dung du lieu trong
// g_ctx nen van chay dung khi mat ket noi MQTT (is_online == false) -> "Edge Mode".
// =========================================================================

// Qua nhiet duoc xoa khi temp <= temp_alarm - 3 C (38 -> 35 C), khop Rule Chain
// backend (Alarm MAJOR tu Clear khi temp <= 35 C). Khoang 3 C la vung tre
// (hysteresis) de coi khong bat/tat lien tuc quanh 38 C.
static const float OVERHEAT_CLEAR_DELTA_C = 3.0f;

static SystemContext* g_ctx_ptr = nullptr;
static bool g_overheat = false;       // trang thai qua nhiet da chot (co vung tre)
static bool g_alarm_silenced = false; // nguoi dung da tat coi trong dot bao dong hien tai

static void set_source(const char* src) {
    strncpy(g_ctx_ptr->device.last_source, src, sizeof(g_ctx_ptr->device.last_source) - 1);
    g_ctx_ptr->device.last_source[sizeof(g_ctx_ptr->device.last_source) - 1] = '\0';
}

// Kiem tra "da den han" an toan khi millis() tran so (~49.7 ngay):
// dung phep tru khong dau roi ep kieu co dau thay vi so sanh truc tiep now > deadline.
static bool time_reached(unsigned long now, unsigned long deadline) {
    return (long)(now - deadline) >= 0;
}

// Diem duy nhat thay doi coi: cap nhat GPIO + ghi nguon + bat co state_dirty.
static void set_buzzer(bool on, const char* source) {
    if (g_ctx_ptr->device.buzzer_on == on) return;
    g_ctx_ptr->device.buzzer_on = on;
    set_source(source);
    g_ctx_ptr->device.state_dirty = true;
    actuators_apply(g_ctx_ptr->device);
}

void hw_set_light(bool on, const char* source, bool is_manual_action) {
    if (!g_ctx_ptr) return;
    if (is_manual_action) {
        // Thao tac tay (nut/Web) tam dung Luat 1 trong MANUAL_OVERRIDE_MS (120 s),
        // neu khong luat tu dong se dao lai ngay lua chon cua nguoi dung.
        g_ctx_ptr->device.manual_light_override = true;
        g_ctx_ptr->device.manual_light_until_ms = millis() + MANUAL_OVERRIDE_MS;
    }
    if (g_ctx_ptr->device.light_on != on) {
        g_ctx_ptr->device.light_on = on;
        set_source(source);
        g_ctx_ptr->device.state_dirty = true;  // TV 2 day Client Attributes ngay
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
        g_ctx_ptr->device.buzzer_on = false;  // tat che do vang nha -> dung bao dong trom
    }
    set_source(source);
    g_ctx_ptr->device.state_dirty = true;
    actuators_apply(g_ctx_ptr->device);
}

void hw_set_auto(bool on, const char* source) {
    if (!g_ctx_ptr) return;
    g_ctx_ptr->device.auto_mode = on;
    if (on) {
        // Bat lai Auto -> tra quyen dieu khien cho cac luat ngay lap tuc.
        g_ctx_ptr->device.manual_light_override = false;
        g_ctx_ptr->device.manual_fan_override = false;
    }
    set_source(source);
    g_ctx_ptr->device.state_dirty = true;
}

void hw_silence_buzzer(const char* source) {
    if (!g_ctx_ptr) return;
    // Ghi nho viec tat coi cho den khi het dieu kien bao dong; neu khong,
    // Luat 3/4 se bat lai coi ngay o vong lap tiep theo.
    g_alarm_silenced = true;
    g_ctx_ptr->device.buzzer_on = false;
    set_source(source);
    g_ctx_ptr->device.state_dirty = true;
    actuators_apply(g_ctx_ptr->device);
}

static void run_edge_automation(SystemContext* ctx) {
    unsigned long now = millis();

    // Het thoi gian Manual Override -> tra lai quyen cho cac luat tu dong.
    if (ctx->device.manual_light_override && time_reached(now, ctx->device.manual_light_until_ms)) {
        ctx->device.manual_light_override = false;
    }
    if (ctx->device.manual_fan_override && time_reached(now, ctx->device.manual_fan_until_ms)) {
        ctx->device.manual_fan_override = false;
    }

    // --- LUAT 3 & 4 (an toan, uu tien cao nhat, chay ca khi auto_mode tat) ---
    // Luat 4 qua nhiet co vung tre: bat khi > temp_alarm, xoa khi <= temp_alarm - 3 C.
    if (ctx->sensor.dht_valid) {
        if (!g_overheat && ctx->sensor.temp > ctx->cfg.temp_alarm) {
            g_overheat = true;
            Serial.printf("[TV1][LUAT4] Qua nhiet %.1fC > %.1fC\n", ctx->sensor.temp, ctx->cfg.temp_alarm);
        } else if (g_overheat && ctx->sensor.temp <= ctx->cfg.temp_alarm - OVERHEAT_CLEAR_DELTA_C) {
            g_overheat = false;
            Serial.println("[TV1][LUAT4] Het qua nhiet");
        }
    }
    // Luat 3 chong trom: cung dieu kien voi Alarm CRITICAL cua backend.
    bool intrusion = ctx->device.away_mode && (ctx->sensor.motion == 1);
    bool alarm_active = intrusion || g_overheat;

    if (alarm_active) {
        if (!g_alarm_silenced) {
            set_buzzer(true, "auto");
        }
        // Qua nhiet ep bat quat ke ca khi dang manual override (uu tien an toan).
        if (g_overheat) {
            hw_set_fan(true, "auto", false);
        }
    } else {
        // Het dot bao dong: tat coi va "nap lai" de dot sau van keu.
        g_alarm_silenced = false;
        set_buzzer(false, "auto");
    }

    if (!ctx->device.auto_mode) {
        return;
    }

    // --- LUAT 1: Den tu dong (PIR + LDR + timeout khong co nguoi) ---
    if (!ctx->device.manual_light_override) {
        bool is_dark = (ctx->sensor.light_pct < ctx->cfg.light_dark_th);
        unsigned long idle_ms = now - ctx->sensor.last_motion_ms;
        if (ctx->sensor.motion == 1 && is_dark && !ctx->device.away_mode) {
            hw_set_light(true, "auto", false);
        } else if (ctx->device.light_on && idle_ms > ctx->cfg.no_motion_timeout_s * 1000UL) {
            // Chi tat theo timeout, KHONG tat khi phong sang len: chinh den lam
            // LDR thay sang -> tat -> toi -> bat lai -> den chop lien tuc.
            hw_set_light(false, "auto", false);
        }
    }

    // --- LUAT 2: Quat tu dong co vung tre (bat > 32 C, tat < 30 C) ---
    // Vung tre 2 C giup relay khong dong/ngat lien tuc khi nhiet do dao dong quanh 1 nguong.
    if (!ctx->device.manual_fan_override && ctx->sensor.dht_valid && !g_overheat) {
        if (!ctx->device.fan_on && ctx->sensor.temp > ctx->cfg.temp_fan_on) {
            hw_set_fan(true, "auto", false);
        } else if (ctx->device.fan_on && ctx->sensor.temp < ctx->cfg.temp_fan_off) {
            hw_set_fan(false, "auto", false);
        }
    }
}

void hw_init(SystemContext* ctx) {
    g_ctx_ptr = ctx;
    actuators_init();   // dau tien: dua coi kich muc thap ve trang thai im cang som cang tot
    sensors_init();
    lcd_init_display();
    Serial.println("[TV1] hw_edge san sang");
}

void hw_loop() {
    if (!g_ctx_ptr) return;
    sensors_update(g_ctx_ptr);        // PIR moi vong lap, DHT22 + LDR moi 2 s
    actuators_poll_buttons(g_ctx_ptr);
    run_edge_automation(g_ctx_ptr);
    actuators_apply(g_ctx_ptr->device);
    lcd_update_display(g_ctx_ptr);    // ben trong tu gioi han 1 s/lan
}
