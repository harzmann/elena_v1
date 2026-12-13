// Exclusive SD handover follows Tiny DLTNG firmware/native/dtco_native.c.
// Added: partial-sector transfers, removal prevention and an eject latch.
#include "tusb.h"
#include "storage_service.h"
#include <string.h>
namespace {bool prevented=false;}
extern "C" void tud_msc_inquiry_cb(uint8_t,uint8_t vendor[8],uint8_t product[16],uint8_t rev[4]){memcpy(vendor,"EH LIFT ",8);memcpy(product,"Aufzug SD       ",16);memcpy(rev,"0140",4);}
extern "C" bool tud_msc_test_unit_ready_cb(uint8_t lun){if(lun||!storage_usb_ready()){tud_msc_set_sense(lun,SCSI_SENSE_NOT_READY,0x3a,0);return false;}return true;}
extern "C" void tud_msc_capacity_cb(uint8_t,uint32_t*count,uint16_t*size){*count=storage_sector_count();*size=512;}
extern "C" bool tud_msc_is_writable_cb(uint8_t lun){return lun==0&&storage_usb_ready();}
extern "C" bool tud_msc_start_stop_cb(uint8_t lun,uint8_t,bool start,bool eject){
 if(lun)return false;
 if(eject&&!start){if(prevented){tud_msc_set_sense(lun,SCSI_SENSE_ILLEGAL_REQUEST,0x53,2);return false;}return storage_usb_eject();}
 return true; // An ejected card stays unavailable until reboot.
}
static int32_t transfer(uint8_t lun,uint32_t lba,uint32_t offset,void*data,uint32_t size,bool writing){
 if(!tud_msc_test_unit_ready_cb(lun))return -1;
 if(!lift::block_range(storage_sector_count(),lba,offset,size)){tud_msc_set_sense(lun,SCSI_SENSE_ILLEGAL_REQUEST,0x21,0);return -1;}
 if(!storage_usb_io(lba,offset,data,size,writing)){tud_msc_set_sense(lun,SCSI_SENSE_MEDIUM_ERROR,writing?0x0c:0x11,0);return -1;}return int32_t(size);
}
extern "C" int32_t tud_msc_read10_cb(uint8_t lun,uint32_t lba,uint32_t offset,void*buffer,uint32_t size){return transfer(lun,lba,offset,buffer,size,false);}
extern "C" int32_t tud_msc_write10_cb(uint8_t lun,uint32_t lba,uint32_t offset,uint8_t*buffer,uint32_t size){return transfer(lun,lba,offset,buffer,size,true);}
extern "C" int32_t tud_msc_scsi_cb(uint8_t lun,uint8_t const cmd[16],void*,uint16_t){
 if(lun)return -1;
 if(cmd[0]==SCSI_CMD_PREVENT_ALLOW_MEDIUM_REMOVAL){prevented=(cmd[4]&1)!=0;return 0;}
 if(cmd[0]==0x35){if(storage_usb_flush())return 0;tud_msc_set_sense(lun,SCSI_SENSE_MEDIUM_ERROR,0x0c,0);return -1;}
 tud_msc_set_sense(lun,SCSI_SENSE_ILLEGAL_REQUEST,0x20,0);return -1;
}
