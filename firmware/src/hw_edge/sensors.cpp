#include <Arduino.h>
#include <DHT.h>
#include "config.h"
#include "hw_edge.h"

static DHT g_dht(PIN_DHT22, DHT22);
static unsigned long g_last_read_ms = 0;

void sensors_init() {
    g_dht.begin();
    pinMode(PIN_PIR, INPUT);
    analogReadResolution(12); // ESP32 ADC1 12-bit (0..4095)
}

void sensors_update(SystemContext* ctx) {
    // Doc PIR lien tuc de phat hien chuyen dong tuc thi
    int pir_val = digitalRead(PIN_PIR);
    ctx->sensor.motion = (pir_val == HIGH) ? 1 : 0;
    if (ctx->sensor.motion == 1) {
        ctx->sensor.last_motion_ms = millis();
    }

    // Doc DHT22 & LDR theo chu ky non-blocking
    unsigned long now = millis();
    if (now - g_last_read_ms < SENSOR_READ_INTERVAL_MS) {
        return;
    }
    g_last_read_ms = now;

    float t = g_dht.readTemperature();
    float h = g_dht.readHumidity();
    if (!isnan(t) && !isnan(h) && t > -40.0f && t < 85.0f) {
        ctx->sensor.temp = t;
        ctx->sensor.hum = h;
        ctx->sensor.dht_valid = true;
    } else {
        ctx->sensor.dht_valid = false;
        Serial.println("[TV1][WARN] Doc DHT22 that bai (NaN)");
    }

    // Doc LDR tren ADC1 (GPIO 34) - lay trung binh 5 mau chong nhieu
    long sum = 0;
    for (int i = 0; i < 5; i++) {
        sum += analogRead(PIN_LDR_AO);
    }
    int raw = (int)(sum / 5);
    // Module LDR thong dung: sang manh -> dien ap giam; dieu chinh lai neu module nguoc chieu
    int pct = map(raw, 4095, 0, 0, 100);
    ctx->sensor.light_pct = constrain(pct, 0, 100);
}
