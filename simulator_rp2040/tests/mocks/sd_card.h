#pragma once
#include <stdint.h>
struct sd_card_t {uint64_t sectors;};
bool sd_init_driver();
sd_card_t* sd_get_by_num(unsigned);
