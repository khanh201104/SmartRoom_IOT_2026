#include <Arduino.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <cstring>
#include "config.h"
#include "hw_edge.h"

// =========================================================================
// LCD 1602 I2C (TV 1): SDA=GPIO21, SCL=GPIO22, dia chi 0x27 (mot so module la 0x3F).
// Bo cuc, moi dong dung 16 cot:
//   Dong 1: "T:29.4 H:64 L:35"
//   Dong 2: "D:ON  Q:OFF  ONL"   (ONL = MQTT dang online, OFF = mat mang / Edge Mode)
// Khong dung lcd.clear(): ghi de tai cho va dem du 16 ky tu -> man hinh khong
// chop, khong con sot ky tu cu.
// =========================================================================

static const int LCD_COLS = 16;

static LiquidCrystal_I2C g_lcd(LCD_I2C_ADDR, LCD_COLS, 2);
static unsigned long g_last_lcd_ms = 0;
static char g_shown[2][LCD_COLS + 1] = {"", ""}; // noi dung dang hien tren man hinh

// Dem khoang trang / cat cho dung 16 ky tu.
static void pad16(char* buf) {
    size_t n = strlen(buf);
    while (n < (size_t)LCD_COLS) buf[n++] = ' ';
    buf[LCD_COLS] = '\0';
}

// Chi ghi dong khi noi dung thay doi: giam tai I2C trong vong lap dung chung voi MQTT.
static void write_row(int row, char* text) {
    pad16(text);
    if (strcmp(text, g_shown[row]) == 0) return;
    g_lcd.setCursor(0, row);
    g_lcd.print(text);
    strcpy(g_shown[row], text);
}

void lcd_init_display() {
    Wire.begin(PIN_LCD_SDA, PIN_LCD_SCL);
    g_lcd.init();
    g_lcd.backlight();
    char r0[LCD_COLS + 8] = "SmartRoom Mini";
    char r1[LCD_COLS + 8] = "Initializing...";
    write_row(0, r0);
    write_row(1, r1);
}

void lcd_update_display(const SystemContext* ctx) {
    unsigned long now = millis();
    if (now - g_last_lcd_ms < LCD_REFRESH_INTERVAL_MS) {
        return;  // chu ky cap nhat 1 s
    }
    g_last_lcd_ms = now;

    // Du them cho: snprintf co the sinh > 16 ky tu truoc khi pad16() cat bot.
    char line1[LCD_COLS + 8];
    char line2[LCD_COLS + 8];

    // H va L gioi han toi da 99 de dong luon vua 16 cot (100 -> hien 99).
    int light = constrain(ctx->sensor.light_pct, 0, 99);
    if (ctx->sensor.dht_valid) {
        int hum = constrain((int)(ctx->sensor.hum + 0.5f), 0, 99);
        snprintf(line1, sizeof(line1), "T:%4.1f H:%2d L:%2d", ctx->sensor.temp, hum, light);
    } else {
        snprintf(line1, sizeof(line1), "T:--.- H:-- L:%2d", light);  // DHT22 loi
    }

    snprintf(line2, sizeof(line2), "D:%-3s Q:%-3s  %s",
             ctx->device.light_on  ? "ON" : "OFF",
             ctx->device.fan_on    ? "ON" : "OFF",
             ctx->device.is_online ? "ONL" : "OFF");

    write_row(0, line1);
    write_row(1, line2);
}
