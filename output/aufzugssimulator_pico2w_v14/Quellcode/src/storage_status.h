#pragma once
#include <stdint.h>
namespace lift {
enum class StorageOwner:uint8_t { Initializing,Firmware,UsbPending,Usb,Ejected,Released,Error };
struct StorageView {
 StorageOwner owner=StorageOwner::Initializing;
 uint32_t free_mib=0,total_mib=0;bool space_valid=false,cached=false,tool_ready=false;
};
inline bool block_range(uint32_t sectors,uint32_t lba,uint32_t offset,uint32_t size){
 return size>0&&offset<512&&lba<sectors&&uint64_t(lba)*512+offset+size<=uint64_t(sectors)*512;
}
}
