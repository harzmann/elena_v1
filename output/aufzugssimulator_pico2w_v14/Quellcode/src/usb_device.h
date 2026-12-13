#pragma once
#include <stdint.h>
void usb_device_init();
void usb_device_poll();
bool usb_pc_connected(); // Latched until reboot, including suspend, reset and eject.
uint32_t usb_cdc_session();
