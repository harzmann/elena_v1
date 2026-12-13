#pragma once
#include <stdint.h>
void lcd_init();
bool lcd_busy();
// Buffer must remain unchanged until lcd_busy() returns false.
void lcd_show(const uint16_t* rgb565);
