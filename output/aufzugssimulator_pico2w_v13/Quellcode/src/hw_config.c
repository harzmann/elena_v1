#include "hw_config.h"
#include "board_profile.h"
static spi_t bus={.hw_inst=spi0,.miso_gpio=SIM_SD_MISO,.mosi_gpio=SIM_SD_MOSI,.sck_gpio=SIM_SD_SCK,.baud_rate=1000000};
static sd_card_t card={.pcName="0:",.spi=&bus,.ss_gpio=SIM_SD_CS,.use_card_detect=false};
size_t sd_get_num(void){return 1;}
sd_card_t* sd_get_by_num(size_t n){return n==0?&card:NULL;}
size_t spi_get_num(void){return 1;}
spi_t* spi_get_by_num(size_t n){return n==0?&bus:NULL;}
