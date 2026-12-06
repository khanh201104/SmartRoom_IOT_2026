#include <Arduino.h>
#include <LittleFS.h>
#include <vector>
#include "config.h"
#include "net_mqtt.h"

static std::vector<String> g_lines;

static void persist_queue() {
    File f = LittleFS.open(OFFLINE_QUEUE_PATH, FILE_WRITE);
    if (!f) return;
    for (const auto& ln : g_lines) {
        f.println(ln);
    }
    f.close();
}

void buffer_init(SystemContext* ctx) {
    if (!LittleFS.begin(true)) {
        Serial.println("[TV2][ERR] Khong mount duoc LittleFS!");
        return;
    }
    g_lines.clear();
    if (LittleFS.exists(OFFLINE_QUEUE_PATH)) {
        File f = LittleFS.open(OFFLINE_QUEUE_PATH, FILE_READ);
        while (f && f.available()) {
            String ln = f.readStringUntil('\n');
            ln.trim();
            if (ln.length() > 0) g_lines.push_back(ln);
        }
        f.close();
    }
    ctx->device.offline_buffered_count = (int)g_lines.size();
    Serial.printf("[TV2][BUF] LittleFS san sang, hien co %d ban tin cho gui bu.\n", ctx->device.offline_buffered_count);
}

bool buffer_push(const String& json_line, SystemContext* ctx) {
    // Chinh sach bo dem vong: giu ban tin moi nhat khi day (khong tran RAM/Flash)
    if ((int)g_lines.size() >= MAX_OFFLINE_BUFFER) {
        g_lines.erase(g_lines.begin());
    }
    g_lines.push_back(json_line);
    persist_queue();
    ctx->device.offline_buffered_count = (int)g_lines.size();
    return true;
}

bool buffer_peek(String& out_line) {
    if (g_lines.empty()) return false;
    out_line = g_lines.front();
    return true;
}

bool buffer_pop(SystemContext* ctx) {
    if (g_lines.empty()) return false;
    g_lines.erase(g_lines.begin());
    persist_queue();
    ctx->device.offline_buffered_count = (int)g_lines.size();
    return true;
}

int buffer_count() {
    return (int)g_lines.size();
}
