#pragma once
#include <stdint.h>
#define SCSI_SENSE_NOT_READY 2
#define SCSI_SENSE_MEDIUM_ERROR 3
#define SCSI_SENSE_ILLEGAL_REQUEST 5
#define SCSI_CMD_PREVENT_ALLOW_MEDIUM_REMOVAL 0x1e
extern "C" void tud_msc_set_sense(uint8_t,uint8_t,uint8_t,uint8_t);
