#ifndef SMARTROOM_NET_MQTT_H
#define SMARTROOM_NET_MQTT_H

#include <Arduino.h>
#include "state.h"

// Giao dien public cua TV 2 (net_mqtt)
void net_init(SystemContext* ctx);
void net_loop();

// Tra ve moc thoi gian UTC (Unix milliseconds) da dong bo NTP; 0 neu chua dong bo
uint64_t net_get_utc_ms();

// Cac ham noi bo giua 4 file trong thu muc net_mqtt/
void wifi_ntp_init();
void wifi_ntp_loop();
bool wifi_is_connected();

String codec_build_telemetry_json(const SystemContext* ctx, uint64_t utc_ms);
String codec_build_attributes_json(const SystemContext* ctx);
bool codec_handle_rpc(const char* payload, SystemContext* ctx, String& out_response);
bool codec_handle_shared_attributes(const char* payload, SystemContext* ctx);

void buffer_init(SystemContext* ctx);
bool buffer_push(const String& json_line, SystemContext* ctx);
bool buffer_peek(String& out_line);
bool buffer_pop(SystemContext* ctx);
int  buffer_count();

#endif // SMARTROOM_NET_MQTT_H
