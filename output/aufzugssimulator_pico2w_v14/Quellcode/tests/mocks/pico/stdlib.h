#pragma once
#include <stdint.h>
inline uint64_t fake_us=0;
inline uint64_t time_us_64(){return fake_us;}
inline void sleep_ms(unsigned ms){fake_us+=uint64_t(ms)*1000;}
inline void gpio_set_function(int,int){}
inline void gpio_pull_up(int){}
#define GPIO_FUNC_I2C 3
