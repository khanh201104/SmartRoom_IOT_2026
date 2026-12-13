#include <math.h>
#include <ArduinoJson.h>
#include <Preferences.h>
#include "config.h"
#include "hw_edge.h"
#include "net_internal.h"

// Toan bo file nay chi chay tren Core 1 (goi tu net_loop) -> duoc phep doc/ghi g_ctx

static const char NVS_NAMESPACE[] = "smartroom";

// Lam tron 1 chu so thap phan bang double de JSON ra "29.4" thay vi "29.39999962"
static double round1(float v) {
    return round((double)v * 10.0) / 10.0;
}

// =========================================================================
// 1. UPLINK: Telemetry & Client Attributes (hop dong JSON v1)
// =========================================================================

String codec_build_telemetry_json(const SystemContext* ctx, uint64_t utc_ms) {
    JsonDocument doc;
    JsonObject values;
    if (utc_ms > 0) {
        doc["ts"] = utc_ms;                       // gio UTC luc DO (giu nguyen khi gui bu)
        values = doc["values"].to<JsonObject>();
    } else {
        values = doc.to<JsonObject>();            // chua co NTP -> server tu gan gio nhan
    }

    values["v"] = SCHEMA_VERSION;
    if (ctx->sensor.dht_valid) {                  // DHT loi thi KHONG gui so rac
        values["temp"] = round1(ctx->sensor.temp);
        values["hum"]  = round1(ctx->sensor.hum);
    }
    values["light_pct"] = ctx->sensor.light_pct;
    values["motion"]    = ctx->sensor.motion;

    String out;
    serializeJson(doc, out);
    return out;
}

String codec_build_attributes_json(const SystemContext* ctx) {
    JsonDocument doc;
    doc["v"]                = SCHEMA_VERSION;
    doc["fw_ver"]           = FW_VERSION;
    doc["light_on"]         = ctx->device.light_on;
    doc["fan_on"]           = ctx->device.fan_on;
    doc["buzzer_on"]        = ctx->device.buzzer_on;
    doc["away_mode"]        = ctx->device.away_mode;
    doc["auto_mode"]        = ctx->device.auto_mode;
    doc["source"]           = ctx->device.last_source;
    doc["offline_buffered"] = ctx->device.offline_buffered_count;

    String out;
    serializeJson(doc, out);
    return out;
}

// =========================================================================
// 2. DOWNLINK: Lenh RPC 2 chieu
// =========================================================================

// Chap nhan nhieu kieu params ma widget ThingsBoard co the gui:
// true/false, 1/0, "true"/"on"/"1", {"value":true}, {"enabled":true}
static bool parse_onoff(JsonVariantConst v, bool& out) {
    if (v.is<bool>()) { out = v.as<bool>(); return true; }
    if (v.is<long>()) { out = v.as<long>() != 0; return true; }
    if (v.is<const char*>()) {
        String s = v.as<const char*>();
        s.trim();
        s.toLowerCase();
        if (s == "true" || s == "on" || s == "1")   { out = true;  return true; }
        if (s == "false" || s == "off" || s == "0") { out = false; return true; }
        return false;
    }
    if (v.is<JsonObjectConst>()) {
        if (!v["value"].isNull())   return parse_onoff(v["value"], out);
        if (!v["enabled"].isNull()) return parse_onoff(v["enabled"], out);
    }
    return false;
}

static void build_rpc_ok(const char* method, const SystemContext* ctx, String& out) {
    JsonDocument resp;
    resp["ok"]        = true;
    resp["method"]    = method;
    resp["light_on"]  = ctx->device.light_on;
    resp["fan_on"]    = ctx->device.fan_on;
    resp["buzzer_on"] = ctx->device.buzzer_on;
    resp["away_mode"] = ctx->device.away_mode;
    resp["auto_mode"] = ctx->device.auto_mode;
    serializeJson(resp, out);
}

bool codec_handle_rpc(const char* payload, SystemContext* ctx, String& out_response) {
    JsonDocument doc;
    if (deserializeJson(doc, payload)) {
        out_response = "{\"ok\":false,\"err\":\"invalid_json\"}";
        return false;
    }
    const JsonDocument& cdoc = doc;
    const char* method = cdoc["method"] | "";
    JsonVariantConst params = cdoc["params"];

    // --- Nhom GET: widget hoi trang thai hien tai -> tra ve gia tri tran true/false ---
    if (strcmp(method, "getLight") == 0)    { out_response = ctx->device.light_on  ? "true" : "false"; return true; }
    if (strcmp(method, "getFan") == 0)      { out_response = ctx->device.fan_on    ? "true" : "false"; return true; }
    if (strcmp(method, "getAwayMode") == 0) { out_response = ctx->device.away_mode ? "true" : "false"; return true; }
    if (strcmp(method, "getAutoMode") == 0) { out_response = ctx->device.auto_mode ? "true" : "false"; return true; }
    if (strcmp(method, "getState") == 0)    { out_response = codec_build_attributes_json(ctx); return true; }

    // --- Lenh khong can params ---
    if (strcmp(method, "silenceBuzzer") == 0) {
        hw_silence_buzzer("remote");
        build_rpc_ok(method, ctx, out_response);
        return true;
    }

    // --- Nhom SET bat/tat ---
    bool is_set = strcmp(method, "setLight") == 0 || strcmp(method, "setFan") == 0 ||
                  strcmp(method, "setAwayMode") == 0 || strcmp(method, "setAutoMode") == 0;
    if (!is_set) {
        Serial.printf("[TV2][RPC] Method khong ho tro: %s\n", method);
        out_response = "{\"ok\":false,\"err\":\"unknown_method\"}";
        return false;
    }

    bool on = false;
    if (!parse_onoff(params, on)) {
        // KHONG tu hieu params loi thanh "false" (tranh tat den/quat ngoai y muon)
        Serial.printf("[TV2][RPC] params khong hop le cho %s\n", method);
        out_response = "{\"ok\":false,\"err\":\"bad_params\"}";
        return false;
    }

    if (strcmp(method, "setLight") == 0)         hw_set_light(on, "remote", true);
    else if (strcmp(method, "setFan") == 0)      hw_set_fan(on, "remote", true);
    else if (strcmp(method, "setAwayMode") == 0) hw_set_away(on, "remote");
    else                                         hw_set_auto(on, "remote");

    Serial.printf("[TV2][RPC] %s(%s) -> da ap dung xuong phan cung\n", method, on ? "true" : "false");
    build_rpc_ok(method, ctx, out_response);
    return true;
}

// =========================================================================
// 3. DOWNLINK: Nguong tu dong tu xa (Shared Attributes) + luu NVS
// =========================================================================

static bool read_number(JsonVariantConst v, float& out) {
    if (v.is<float>() || v.is<long>()) { out = v.as<float>(); return true; }
    if (v.is<const char*>()) {                       // mot so widget gui so dang chuoi "30"
        const char* s = v.as<const char*>();
        char* end = nullptr;
        float f = strtof(s, &end);
        if (end != s && *end == '\0') { out = f; return true; }
    }
    return false;
}

// Doc 1 khoa, kiem tra mien gia tri vat ly; sai thi bo qua RIENG khoa do (Checklist bao mat muc 7)
static bool take_in_range(JsonVariantConst src, const char* key, float lo, float hi, float& out) {
    JsonVariantConst v = src[key];
    if (v.isNull()) return false;
    float f;
    if (!read_number(v, f) || isnan(f) || f < lo || f > hi) {
        Serial.printf("[TV2][CFG] Tu choi %s (ngoai mien [%.0f, %.0f] hoac sai kieu)\n", key, lo, hi);
        return false;
    }
    out = f;
    return true;
}

static void save_thresholds(const Thresholds& t) {
    Preferences p;
    if (!p.begin(NVS_NAMESPACE, false)) return;
    p.putFloat("fan_on", t.temp_fan_on);
    p.putFloat("fan_off", t.temp_fan_off);
    p.putFloat("alarm", t.temp_alarm);
    p.putInt("light_th", t.light_dark_th);
    p.putULong("timeout_s", t.no_motion_timeout_s);
    p.end();
}

void codec_load_thresholds(SystemContext* ctx) {
    Preferences p;
    if (!p.begin(NVS_NAMESPACE, false)) return;
    Thresholds& t = ctx->cfg;                        // gia tri mac dinh trong state.h neu chua tung luu
    t.temp_fan_on         = p.getFloat("fan_on", t.temp_fan_on);
    t.temp_fan_off        = p.getFloat("fan_off", t.temp_fan_off);
    t.temp_alarm          = p.getFloat("alarm", t.temp_alarm);
    t.light_dark_th       = p.getInt("light_th", t.light_dark_th);
    t.no_motion_timeout_s = p.getULong("timeout_s", t.no_motion_timeout_s);
    p.end();
    Serial.printf("[TV2][CFG] Nguong khoi dong: fanOn=%.1f fanOff=%.1f alarm=%.1f light=%d timeout=%lus\n",
                  t.temp_fan_on, t.temp_fan_off, t.temp_alarm, t.light_dark_th, t.no_motion_timeout_s);
}

bool codec_handle_shared_attributes(const char* payload, SystemContext* ctx) {
    JsonDocument doc;
    if (deserializeJson(doc, payload)) {
        Serial.println("[TV2][CFG] JSON nguong loi, bo qua");
        return false;
    }
    const JsonDocument& cdoc = doc;
    JsonVariantConst src = cdoc.as<JsonVariantConst>();
    // Phan hoi cua attributes/request co dang {"shared":{...}}; ban tin cap nhat thi khong boc
    if (src["shared"].is<JsonObjectConst>()) {
        src = src["shared"];
    }

    Thresholds t = ctx->cfg;     // sua tren ban nhap, hop le moi ap dung
    bool changed = false;
    float f;
    if (take_in_range(src, "temp_fan_on",  20, 50,   f)) { t.temp_fan_on = f;  changed = true; }
    if (take_in_range(src, "temp_fan_off", 15, 48,   f)) { t.temp_fan_off = f; changed = true; }
    if (take_in_range(src, "temp_alarm",   30, 80,   f)) { t.temp_alarm = f;   changed = true; }
    if (take_in_range(src, "light_th",     0,  100,  f)) { t.light_dark_th = (int)lroundf(f); changed = true; }
    if (take_in_range(src, "timeout_s",    5,  3600, f)) { t.no_motion_timeout_s = (unsigned long)lroundf(f); changed = true; }
    if (!changed) return false;

    // Giu Hysteresis hop le: nguong tat quat phai thap hon nguong bat
    if (t.temp_fan_off >= t.temp_fan_on) {
        t.temp_fan_off = t.temp_fan_on - 2.0f;
        Serial.printf("[TV2][CFG] temp_fan_off >= temp_fan_on -> tu chinh temp_fan_off = %.1f\n", t.temp_fan_off);
    }
    if (t.temp_alarm <= t.temp_fan_on) {
        Serial.println("[TV2][CFG] Canh bao: temp_alarm <= temp_fan_on (van ap dung)");
    }

    ctx->cfg = t;
    save_thresholds(t);
    Serial.printf("[TV2][CFG] Ap dung nguong moi: fanOn=%.1f fanOff=%.1f alarm=%.1f light=%d timeout=%lus\n",
                  t.temp_fan_on, t.temp_fan_off, t.temp_alarm, t.light_dark_th, t.no_motion_timeout_s);
    return true;
}
