#include "lcd_st7789.h"
#include <initializer_list>
#include "pico/stdlib.h"
#include "hardware/spi.h"
#include "hardware/dma.h"
namespace {
int tx_dma=-1;bool active=false;
void command(uint8_t c,const uint8_t*data=nullptr,unsigned n=0){
 gpio_put(9,0);gpio_put(8,0);spi_write_blocking(spi1,&c,1);
 if(n){gpio_put(8,1);spi_write_blocking(spi1,data,n);}gpio_put(9,1);
}
}
void lcd_init(){
 for(int p:{8,9,12,13}){gpio_init(p);gpio_set_dir(p,GPIO_OUT);gpio_put(p,p!=13);}
 spi_init(spi1,32000000);spi_set_format(spi1,8,SPI_CPOL_0,SPI_CPHA_0,SPI_MSB_FIRST);
 gpio_set_function(10,GPIO_FUNC_SPI);gpio_set_function(11,GPIO_FUNC_SPI);
 gpio_put(12,0);sleep_ms(20);gpio_put(12,1);sleep_ms(120);
 command(0x01);sleep_ms(150);command(0x11);sleep_ms(120);
 const uint8_t orientation[]={0x70},format[]={0x05},porch[]={0x0c,0x0c,0,0x33,0x33};
 command(0x36,orientation,1);command(0x3a,format,1);command(0xb2,porch,5);
 const uint8_t gate[]={0x35},vcom[]={0x19},lcm[]={0x2c},vdv[]={1},vrh[]={0x12},vdvset[]={0x20},frame[]={0x0f},power[]={0xa4,0xa1};
 command(0xb7,gate,1);command(0xbb,vcom,1);command(0xc0,lcm,1);command(0xc2,vdv,1);command(0xc3,vrh,1);command(0xc4,vdvset,1);command(0xc6,frame,1);command(0xd0,power,2);
 const uint8_t positive[]={0xd0,4,0x0d,0x11,0x13,0x2b,0x3f,0x54,0x4c,0x18,0x0d,0x0b,0x1f,0x23};
 const uint8_t negative[]={0xd0,4,0x0c,0x11,0x13,0x2c,0x3f,0x44,0x51,0x2f,0x1f,0x1f,0x20,0x23};
 command(0xe0,positive,sizeof positive);command(0xe1,negative,sizeof negative);command(0x21);command(0x29);sleep_ms(20);
 tx_dma=dma_claim_unused_channel(true);gpio_put(13,1);
}
bool lcd_busy(){
 if(active&&!dma_channel_is_busy(tx_dma)&&!spi_is_busy(spi1)){
  gpio_put(9,1);while(spi_is_readable(spi1))(void)spi_get_hw(spi1)->dr;
  spi_get_hw(spi1)->icr=3;spi_set_format(spi1,8,SPI_CPOL_0,SPI_CPHA_0,SPI_MSB_FIRST);active=false;
 }
 return active;
}
void lcd_show(const uint16_t* pixels){
 if(lcd_busy())return;
 const uint8_t window[]={0,0,0,239};command(0x2a,window,4);command(0x2b,window,4);command(0x2c);
 spi_set_format(spi1,16,SPI_CPOL_0,SPI_CPHA_0,SPI_MSB_FIRST);gpio_put(8,1);gpio_put(9,0);
 dma_channel_config cfg=dma_channel_get_default_config(tx_dma);channel_config_set_transfer_data_size(&cfg,DMA_SIZE_16);
 channel_config_set_read_increment(&cfg,true);channel_config_set_write_increment(&cfg,false);channel_config_set_dreq(&cfg,spi_get_dreq(spi1,true));
 active=true;dma_channel_configure(tx_dma,&cfg,&spi_get_hw(spi1)->dr,pixels,240*240,true);
}
