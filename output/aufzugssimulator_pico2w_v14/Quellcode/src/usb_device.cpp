#include "usb_device.h"
#include "pico/stdlib.h"
#include "pico/stdio/driver.h"
#include "pico/util/queue.h"
#include "pico/unique_id.h"
#include "tusb.h"
#include <string.h>
namespace {
bool pc=false,last_dtr=false;uint32_t session=0;queue_t tx;stdio_driver_t driver{};
void output(const char*b,int n){for(int i=0;i<n;i++)queue_try_add(&tx,b+i);}
int input(char*b,int n){return tud_cdc_available()?int(tud_cdc_read(b,n)):PICO_ERROR_NO_DATA;}
constexpr uint8_t device[]={18,TUSB_DESC_DEVICE,0,2,TUSB_CLASS_MISC,MISC_SUBCLASS_COMMON,MISC_PROTOCOL_IAD,64,0xfe,0xca,3,0x40,0x40,1,1,2,3,1};
constexpr uint8_t config[]={
 TUD_CONFIG_DESCRIPTOR(1,3,0,TUD_CONFIG_DESC_LEN+TUD_CDC_DESC_LEN+TUD_MSC_DESC_LEN,0,500),
 TUD_CDC_DESCRIPTOR(0,4,0x81,8,0x02,0x82,64),
 TUD_MSC_DESCRIPTOR(2,5,0x03,0x83,64)
};
}
extern "C" uint8_t const*tud_descriptor_device_cb(){return device;}
extern "C" uint8_t const*tud_descriptor_configuration_cb(uint8_t){return config;}
extern "C" uint16_t const*tud_descriptor_string_cb(uint8_t index,uint16_t){
 static uint16_t b[64];char serial[2*PICO_UNIQUE_BOARD_ID_SIZE_BYTES+1];
 if(index==0){b[0]=(TUSB_DESC_STRING<<8)|4;b[1]=0x0409;return b;}
 const char*value=nullptr;
 switch(index){case 1:value="EH Systemhaus";break;case 2:value="Aufzugssimulator SD + RTC";break;case 3:pico_get_unique_board_id_string(serial,sizeof serial);value=serial;break;case 4:value="Aufzug CDC / RTCSync";break;case 5:value="Aufzug SD";break;default:return nullptr;}
 unsigned n=strlen(value);if(n>63)n=63;for(unsigned i=0;i<n;i++)b[i+1]=uint8_t(value[i]);b[0]=uint16_t((TUSB_DESC_STRING<<8)|(2*n+2));return b;
}
extern "C" void tud_mount_cb(){pc=true;}
extern "C" void tud_umount_cb(){} // A reset/unmount is not permission to remount FatFs.
extern "C" void tud_suspend_cb(bool){}
extern "C" void tud_resume_cb(){}
extern "C" void tud_cdc_line_state_cb(uint8_t,bool dtr,bool){if(dtr&&!last_dtr){++session;char b;while(queue_try_remove(&tx,&b)){};}last_dtr=dtr;}
void usb_device_init(){queue_init(&tx,1,4096);tusb_init();driver.out_chars=output;driver.in_chars=input;
#if PICO_STDIO_ENABLE_CRLF_SUPPORT
 driver.crlf_enabled=true;
#endif
 stdio_set_driver_enabled(&driver,true);
}
void usb_device_poll(){
 tud_task();
 if(!tud_cdc_connected()){char b;for(unsigned i=0;i<256&&queue_try_remove(&tx,&b);i++){};return;}
 char b[64];unsigned n=0,available=tud_cdc_write_available();if(available>sizeof b)available=sizeof b;
 while(n<available&&queue_try_remove(&tx,b+n))++n;
 if(n){tud_cdc_write(b,n);tud_cdc_write_flush();}
}
bool usb_pc_connected(){return pc;}
uint32_t usb_cdc_session(){return session;}
