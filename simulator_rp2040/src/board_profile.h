#pragma once
// GPIO numbers, never physical Pico/HAT pin numbers.
#ifdef SIM_PICO2W_LCD
#define SIM_RTC_I2C i2c0
#define SIM_RTC_SDA 0
#define SIM_RTC_SCL 1
#define SIM_LINK_I2C i2c1
#define SIM_LINK_SDA 26
#define SIM_LINK_SCL 27
#define SIM_SD_MISO 4
#define SIM_SD_SCK 6
#define SIM_SD_MOSI 7
#define SIM_SD_CS 5
#else
#define SIM_RTC_I2C i2c1
#define SIM_RTC_SDA 6
#define SIM_RTC_SCL 7
#define SIM_LINK_I2C i2c0
#define SIM_LINK_SDA 4
#define SIM_LINK_SCL 5
#define SIM_SD_MISO 16
#define SIM_SD_SCK 18
#define SIM_SD_MOSI 19
#define SIM_SD_CS 13
#endif
