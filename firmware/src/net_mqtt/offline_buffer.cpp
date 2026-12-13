#include <Arduino.h>
#include <LittleFS.h>
#include <deque>
#include "config.h"
#include "net_internal.h"

// =========================================================================
// BO DEM VONG LITTLEFS (Store-and-Forward) - file /offline_queue.jsonl
// - Toi da MAX_OFFLINE_BUFFER (100) ban tin ~ 8 phut mat mang o chu ky 5s.
// - Day thi bo ban tin CU nhat, giu ban tin MOI nhat.
// - Moi dong la 1 JSON {"ts":...,"values":{...}} da gan gio UTC luc DO -> mat dien van con.
// - Gui trung 1 ban tin khong sao: ThingsBoard luu theo (khoa, ts) nen ghi de dung ban cu.
// - Luong goi: buffer_init() o setup (Core 1, truoc khi tao task mang);
//   cac ham con lai CHI task mang (Core 0) goi -> khong can khoa.
// - Tham so ctx giu theo net_mqtt.h; task Core 0 truyen nullptr de khong
//   ghi vao g_ctx (net_loop o Core 1 tu cap nhat offline_buffered_count).
// =========================================================================

static std::deque<String> g_q;
static bool g_fs_ok = false;

static void update_count(SystemContext* ctx) {
    if (ctx) ctx->device.offline_buffered_count = (int)g_q.size();
}

static void rewrite_file() {
    if (!g_fs_ok) return;
    if (g_q.empty()) {
        if (LittleFS.exists(OFFLINE_QUEUE_PATH)) LittleFS.remove(OFFLINE_QUEUE_PATH);
        return;
    }
    File f = LittleFS.open(OFFLINE_QUEUE_PATH, FILE_WRITE);
    if (!f) {
        Serial.println("[TV2][BUF] Loi ghi file hang doi LittleFS!");
        return;
    }
    for (const auto& ln : g_q) f.println(ln);
    f.close();
}

void buffer_init(SystemContext* ctx) {
    g_fs_ok = LittleFS.begin(true);   // true = tu format neu phan vung hong
    g_q.clear();
    if (!g_fs_ok) {
        Serial.println("[TV2][ERR] Khong mount duoc LittleFS -> chi dem tam trong RAM");
        update_count(ctx);
        return;
    }
    if (LittleFS.exists(OFFLINE_QUEUE_PATH)) {
        File f = LittleFS.open(OFFLINE_QUEUE_PATH, FILE_READ);
        while (f && f.available()) {
            String ln = f.readStringUntil('\n');
            ln.trim();
            // Bo dong hong (vd mat dien dung luc dang ghi): chi nhan dong JSON day du
            if (ln.startsWith("{") && ln.endsWith("}")) g_q.push_back(ln);
        }
        if (f) f.close();
    }
    while ((int)g_q.size() > MAX_OFFLINE_BUFFER) g_q.pop_front();
    update_count(ctx);
    Serial.printf("[TV2][BUF] LittleFS san sang, dang co %d ban tin cho gui bu\n", (int)g_q.size());
}

bool buffer_push(const String& json_line, SystemContext* ctx) {
    if ((int)g_q.size() >= MAX_OFFLINE_BUFFER) {
        g_q.pop_front();               // day -> ghi de ban tin cu nhat
        g_q.push_back(json_line);
        rewrite_file();
    } else {
        g_q.push_back(json_line);
        if (g_fs_ok) {                 // chua day -> chi ghi noi them 1 dong (nhanh, it hao Flash)
            File f = LittleFS.open(OFFLINE_QUEUE_PATH, FILE_APPEND);
            if (f) {
                f.println(json_line);
                f.close();
            }
        }
    }
    update_count(ctx);
    return true;
}

bool buffer_peek(String& out_line) {
    if (g_q.empty()) return false;
    out_line = g_q.front();
    return true;
}

bool buffer_pop(SystemContext* ctx) {
    if (g_q.empty()) return false;
    g_q.pop_front();
    rewrite_file();                    // het hang doi thi xoa luon file
    update_count(ctx);
    return true;
}

int buffer_count() {
    return (int)g_q.size();
}
