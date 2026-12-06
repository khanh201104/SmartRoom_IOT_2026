#ifndef SMARTROOM_CONFIG_H
#define SMARTROOM_CONFIG_H

// =========================================================================
// BANG PHAN CHAN PHAN CUNG ESP32 DEVKIT V1 (30 PIN) - KHOA CUNG TU NGAY 1
// Luu y:
// - TUYET DOI KHONG dung ADC2 cho LDR (vi ADC2 bi khoa khi bat Wi-Fi)
// - Tranh cac chan strapping (GPIO 0, 2, 12, 15) va tranh GPIO 14 cho Buzzer
// - Toan bo tai mo phong dung 5V DC (KHONG dau dien luoi 220V AC)
// =========================================================================

// --- Cam bien & Nut bam dau vao ---
#define PIN_DHT22       4    // Digital I/O - DHT22 DATA
#define PIN_PIR         27   // Digital IN  - PIR HC-SR501 OUT
#define PIN_LDR_AO      34   // Analog ADC1_CH6 (Input-only) - LDR AO
#define PIN_BTN_LIGHT   32   // INPUT_PULLUP - Nut bam 1: Bat/Tat Den cuc bo
#define PIN_BTN_FAN     33   // INPUT_PULLUP - Nut bam 2: Ngan=Quat, Giu 2s=Tat coi

// --- Co cau chap hanh 5V DC & Hien thi ---
#define PIN_LCD_SDA     21   // I2C mac dinh ESP32
#define PIN_LCD_SCL     22   // I2C mac dinh ESP32
#define LCD_I2C_ADDR    0x27 // Doi thanh 0x3F neu LCD khong hien thi

#define PIN_LIGHT_OUT   26   // Digital OUT - Relay 1 / LED Den phong (5V)
#define PIN_FAN_OUT     25   // Digital OUT - Relay 2 / LED Quat lam mat (5V)
#define PIN_BUZZER      18   // Digital OUT - Coi Active Buzzer 5V

// Neu dung module Relay kich muc THAP (Active-LOW), doi thanh LOW / HIGH tuong ung
#define RELAY_ON_LEVEL  HIGH
#define RELAY_OFF_LEVEL LOW

// --- Chu ky & Gioi han he thong ---
#define FW_VERSION              "1.0.0"
#define SCHEMA_VERSION          1
#define SENSOR_READ_INTERVAL_MS 2000UL
#define TELEMETRY_INTERVAL_MS   5000UL
#define LCD_REFRESH_INTERVAL_MS 1000UL
#define DEBOUNCE_DELAY_MS       50UL
#define BTN_LONG_PRESS_MS       2000UL
#define MANUAL_OVERRIDE_MS      120000UL  // 2 phut tam nghi Auto khi nguoi dung bam tay

// --- Bo dem cuc bo LittleFS khi mat mang ---
#define OFFLINE_QUEUE_PATH      "/offline_queue.jsonl"
#define MAX_OFFLINE_BUFFER      100       // Toi da 100 ban tin (~8 phut o chu ky 5s)

#endif // SMARTROOM_CONFIG_H
