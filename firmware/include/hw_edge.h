#ifndef SMARTROOM_HW_EDGE_H
#define SMARTROOM_HW_EDGE_H

#include "state.h"

// Giao dien public cua TV 1 (hw_edge) de main.cpp va TV 2 (net_mqtt) goi
void hw_init(SystemContext* ctx);
void hw_loop();

// Cac ham dieu khien an toan (cap nhat GPIO + ghi nhan nguon + danh dau state_dirty)
void hw_set_light(bool on, const char* source, bool is_manual_action);
void hw_set_fan(bool on, const char* source, bool is_manual_action);
void hw_set_away(bool on, const char* source);
void hw_set_auto(bool on, const char* source);
void hw_silence_buzzer(const char* source);

// Cac ham noi bo giua 4 file trong thu muc hw_edge/
void sensors_init();
void sensors_update(SystemContext* ctx);

void actuators_init();
void actuators_apply(const DeviceState& dev);
void actuators_poll_buttons(SystemContext* ctx);

void lcd_init_display();
void lcd_update_display(const SystemContext* ctx);

#endif // SMARTROOM_HW_EDGE_H
