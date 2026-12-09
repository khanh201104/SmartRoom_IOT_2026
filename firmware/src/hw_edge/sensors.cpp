#include <Arduino.h>
#include <DHT.h>
#include "config.h"
#include "hw_edge.h"

// =========================================================================
// CAM BIEN (TV 1): DHT22 (GPIO4), PIR HC-SR501 (GPIO27), chan AO module LDR (GPIO34).
// =========================================================================

// Chieu cua LDR. Tren module LM393 4 chan va photoresistor cua Wokwi, LDR nam o
// nua duoi cau phan ap -> CANG SANG thi dien ap AO CANG THAP.
// Doi thanh false neu module thuc te mac nguoc lai.
static const bool LDR_BRIGHT_IS_LOW_VOLTAGE = true;
static const int  LDR_SAMPLES = 5;      // lay trung binh 5 mau de giam nhieu ADC
static const int  ADC_MAX = 4095;       // ADC1 cua ESP32, 12 bit

static DHT g_dht(PIN_DHT22, DHT22);
static unsigned long g_last_read_ms = 0;

void sensors_init() {
    g_dht.begin();
    pinMode(PIN_PIR, INPUT);   // chan OUT cua HC-SR501 ra muc 3.3 V, noi thang ESP32
    analogReadResolution(12);  // ADC1 ESP32 12 bit (0..4095)
}

void sensors_update(SystemContext* ctx) {
    unsigned long now = millis();

    // PIR doc moi vong lap de phat hien chuyen dong tuc thi.
    int pir_val = digitalRead(PIN_PIR);
    ctx->sensor.motion = (pir_val == HIGH) ? 1 : 0;
    if (ctx->sensor.motion == 1) {
        ctx->sensor.last_motion_ms = now;  // moc tinh timeout tat den (Luat 1)
    }

    // DHT22 + LDR doc moi SENSOR_READ_INTERVAL_MS (2 s): DHT22 khong doc nhanh
    // hon ~0.5 Hz duoc, nhiet do/anh sang phong lai thay doi cham.
    if (now - g_last_read_ms < SENSOR_READ_INTERVAL_MS) {
        return;
    }
    g_last_read_ms = now;

    float t = g_dht.readTemperature();
    float h = g_dht.readHumidity();
    // Loai NaN (doc loi) va gia tri ngoai dai datasheet DHT22 de du lieu rac
    // khong lot vao cac luat tu dong va telemetry.
    if (!isnan(t) && !isnan(h) && t > -40.0f && t < 80.0f && h >= 0.0f && h <= 100.0f) {
        ctx->sensor.temp = t;
        ctx->sensor.hum = h;
        ctx->sensor.dht_valid = true;
    } else {
        ctx->sensor.dht_valid = false;
        Serial.println("[TV1][WARN] Doc DHT22 that bai (NaN/ngoai dai)");
    }

    // LDR tren ADC1 (GPIO34): ADC2 khong dung duoc khi bat Wi-Fi. Trung binh 5 mau.
    long sum = 0;
    for (int i = 0; i < LDR_SAMPLES; i++) {
        sum += analogRead(PIN_LDR_AO);
    }
    int raw = (int)(sum / LDR_SAMPLES);
    // Quy doi 0..4095 -> 0..100 % (100 % = sang nhat).
    int pct = LDR_BRIGHT_IS_LOW_VOLTAGE ? map(raw, ADC_MAX, 0, 0, 100)
                                        : map(raw, 0, ADC_MAX, 0, 100);
    ctx->sensor.light_pct = constrain(pct, 0, 100);

    // Log Serial moi 2 s de theo doi/chup anh minh chung.
    Serial.printf("[TV1][SENS] T=%.1fC H=%.0f%% L=%d%% (raw %d) M=%d\n",
                  ctx->sensor.temp, ctx->sensor.hum, ctx->sensor.light_pct, raw,
                  ctx->sensor.motion);
}
