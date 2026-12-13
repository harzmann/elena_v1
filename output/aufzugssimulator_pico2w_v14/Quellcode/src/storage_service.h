#pragma once
#include "storage_status.h"
void storage_worker_init();
void storage_worker_poll();
void storage_task();
void storage_request_usb();
bool storage_usb_requested();
bool storage_usb_ready();
uint32_t storage_sector_count();
lift::StorageView storage_view();
bool storage_usb_io(uint32_t lba,uint32_t offset,void*data,uint32_t size,bool writing);
bool storage_usb_flush();
bool storage_usb_eject();
