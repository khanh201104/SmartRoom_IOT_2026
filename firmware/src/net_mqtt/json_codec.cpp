#include <ArduinoJson.h>
#include "config.h"
#include "hw_edge.h"
#include "net_mqtt.h"

String codec_build_telemetry_json(const SystemContext* ctx, uint64_t utc_ms) {
    JsonDocument doc;
    JsonObject values;
    if (utc_ms > 0) {
        doc["ts"] = utc_ms;
        values = doc["values"].to<JsonObject>();
    } else {
        values = doc.to<JsonObject>();
    }

    values["v"] = SCHEMA_VERSION;
    if (ctx->sensor.dht_valid) {
        values["temp"] = roundf(ctx->sensor.temp * 10.0f) / 10.0f;
        values["hum"]  = roundf(ctx->sensor.hum * 10.0f) / 10.0f;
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

bool codec_handle_rpc(const char* payload, SystemContext* ctx, String& out_response) {
    JsonDocument doc;
    DeserializationError err = deserializeJson(doc, payload);
    if (err) {
        out_response = "{\"ok\":false,\"err\":\"invalid_json\"}";
        return false;
    }

    const char* method = doc["method"] | "";
    bool param = doc["params"] | false;

    if (strcmp(method, "setLight") == 0) {
        hw_set_light(param, "remote", true);
    } else if (strcmp(method, "setFan") == 0) {
        hw_set_fan(param, "remote", true);
    } else if (strcmp(method, "setAwayMode") == 0) {
        hw_set_away(param, "remote");
    } else if (strcmp(method, "setAutoMode") == 0) {
        hw_set_auto(param, "remote");
    } else if (strcmp(method, "silenceBuzzer") == 0) {
        hw_silence_buzzer("remote");
    } else {
        out_response = "{\"ok\":false,\"err\":\"unknown_method\"}";
        return false;
    }

    JsonDocument resp;
    resp["ok"]       = true;
    resp["method"]   = method;
    resp["light_on"] = ctx->device.light_on;
    resp["fan_on"]   = ctx->device.fan_on;
    resp["away_mode"] = ctx->device.away_mode;
    resp["auto_mode"] = ctx->device.auto_mode;
    serializeJson(resp, out_response);
    return true;
}

bool codec_handle_shared_attributes(const char* payload, SystemContext* ctx) {
    JsonDocument doc;
    if (deserializeJson(doc, payload)) {
        return false;
    }
    if (doc["temp_fan_on"].is<float>())  ctx->cfg.temp_fan_on  = doc["temp_fan_on"].as<float>();
    if (doc["temp_fan_off"].is<float>()) ctx->cfg.temp_fan_off = doc["temp_fan_off"].as<float>();
    if (doc["temp_alarm"].is<float>())   ctx->cfg.temp_alarm   = doc["temp_alarm"].as<float>();
    if (doc["light_th"].is<int>())       ctx->cfg.light_dark_th = doc["light_th"].as<int>();
    if (doc["timeout_s"].is<unsigned long>()) ctx->cfg.no_motion_timeout_s = doc["timeout_s"].as<unsigned long>();

    Serial.printf("[TV2][CFG] Cap nhat nguong: fanOn=%.1f fanOff=%.1f alarm=%.1f light=%d timeout=%lus\n",
                  ctx->cfg.temp_fan_on, ctx->cfg.temp_fan_off, ctx->cfg.temp_alarm,
                  ctx->cfg.light_dark_th, ctx->cfg.no_motion_timeout_s);
    return true;
}
