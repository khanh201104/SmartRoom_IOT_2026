#include <Arduino.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include "config.h"
#include "hw_edge.h"

static LiquidCrystal_I2C g_lcd(LCD_I2C_ADDR, 16, 2);
static unsigned long g_last_lcd_ms = 0;

void lcd_init_display() {
    Wire.begin(PIN_LCD_SDA, PIN_LCD_SCL);
    g_lcd.init();
    g_lcd.backlight();
    g_lcd.setCursor(0, 0);
    g_lcd.print("SmartRoom Mini  ");
    g_lcd.setCursor(0, 1);
    g_lcd.print("Initializing... ");
}

void lcd_update_display(const SystemContext* ctx) {
    unsigned long now = millis();
    if (now - g_last_lcd_ms < LCD_REFRESH_INTERVAL_MS) {
        return;
    }
    g_last_lcd_ms = now;

    char line1[17];
    char line2[17];

    if (ctx->sensor.dht_valid) {
        snprintf(line1, sizeof(line1), "T:%4.1f H:%2d L:%2d",
                 ctx->sensor.temp, (int)ctx->sensor.hum, ctx->sensor.light_pct);
    } else {
        snprintf(line1, sizeof(line1), "DHT:--  L:%3d%%  ", ctx->sensor.light_pct);
    }

    snprintf(line2, sizeof(line2), "D:%s Q:%s %s",
             ctx->device.light_on ? "1" : "0",
             ctx->device.fan_on   ? "1" : "0",
             ctx->device.is_online ? "ONLINE " : "OFFLINE");

    g_lcd.setCursor(0, 0);
    g_lcd.print(line1);
    g_lcd.setCursor(0, 1);
    g_lcd.print(line2);
}
