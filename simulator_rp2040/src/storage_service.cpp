#include "storage_service.h"
#include "storage_record.h"
#include "rtcsync_payload.h"
#include "config_payload.h"
#include "elena_storage.h"
#include "elena_runtime.h"
#include "pico/stdlib.h"
#include "pico/util/queue.h"
#include "ff.h"
#include "diskio.h"
#include "sd_card.h"
#include "hw_config.h"
#include <atomic>
#include <stdio.h>
#include <string.h>
extern queue_t logqueue;
extern std::atomic<uint32_t> sd_health,storage_lost;
extern std::atomic<bool> stop_sd;
namespace {
std::atomic<bool> request{false},ready{false},space_ok{false},tool_ok{false};
std::atomic<uint32_t> sectors{0},free_mib{0},total_mib{0};
std::atomic<lift::StorageOwner> owner{lift::StorageOwner::Initializing};
FATFS fs;FIL log_file,people_file;bool mounted=false,file_open=false,people_open=false,active=false,closed_clean=true,handed=false;
unsigned index=0;uint64_t sync_at=0,space_at=0;
uint8_t sector_buffer[512]; // Only Core 0 uses this after the ownership handover.
bool matches(const char*path,const uint8_t*data,unsigned size){
 FIL f;if(f_open(&f,path,FA_READ)!=FR_OK)return false;bool ok=f_size(&f)==size;uint8_t b[512];
 for(unsigned at=0;ok&&at<size;){UINT n=0,want=size-at;if(want>sizeof b)want=sizeof b;
  ok=f_read(&f,b,want,&n)==FR_OK&&n==want&&!memcmp(b,data+at,n);at+=n;
 }return f_close(&f)==FR_OK&&ok;
}
bool install_tool(const char*target,const char*pending,const char*backup,const uint8_t*data,unsigned size){
 FILINFO info;
 if(f_stat(target,&info)==FR_NO_FILE&&f_stat(backup,&info)==FR_OK)f_rename(backup,target);
 if(matches(target,data,size)){f_unlink(pending);f_unlink(backup);return true;}
 FIL f;if(f_open(&f,pending,FA_WRITE|FA_CREATE_ALWAYS)!=FR_OK)return false;
 bool ok=true;for(unsigned at=0;at<size&&ok;){UINT n=0,want=size-at;if(want>1024)want=1024;
  ok=f_write(&f,data+at,want,&n)==FR_OK&&n==want;at+=n;
 }
 bool synced=f_sync(&f)==FR_OK,closed=f_close(&f)==FR_OK;closed_clean=closed_clean&&synced&&closed;ok=ok&&synced&&closed;if(!ok||!matches(pending,data,size))return false;
 bool had=f_stat(target,&info)==FR_OK;
 if(had){f_unlink(backup);if(f_rename(target,backup)!=FR_OK)return false;}
 if(f_rename(pending,target)!=FR_OK){if(had)f_rename(backup,target);return false;}
 if(!matches(target,data,size))return false;
 f_unlink(backup);return true;
}
void space(){
 DWORD clusters=0;FATFS*volume=nullptr;
 if(mounted&&f_getfree("0:",&clusters,&volume)==FR_OK&&volume&&volume->n_fatent>=2){
  uint64_t unit=uint64_t(volume->csize)*512;
  free_mib.store(uint32_t(uint64_t(clusters)*unit/1048576));total_mib.store(uint32_t(uint64_t(volume->n_fatent-2)*unit/1048576));space_ok.store(true);
 }else space_ok.store(false);
}
bool close_log(){
 bool ok=closed_clean;
 if(file_open){ok=(f_sync(&log_file)==FR_OK)&&ok;ok=(f_close(&log_file)==FR_OK)&&ok;}
 if(people_open){ok=(f_sync(&people_file)==FR_OK)&&ok;ok=(f_close(&people_file)==FR_OK)&&ok;people_open=false;}
 file_open=false;active=false;closed_clean=closed_clean&&ok;return ok;
}
bool write_person(const Record&r){
 UINT n=0;if(!people_open){char path[32];snprintf(path,sizeof path,"0:/P%07u.CSV",index);
  if(f_open(&people_file,path,FA_CREATE_NEW|FA_WRITE)!=FR_OK)return false;people_open=true;
  const char*h="uptime_ms,utc_epoch,run,sequence,sim_ms,event,person,origin,target,floor,direction,weight_kg,onboard,load_kg,wait_ms,ride_ms\r\n";
  if(f_write(&people_file,h,strlen(h),&n)!=FR_OK||n!=strlen(h)||f_sync(&people_file)!=FR_OK)return false;
 }
 const auto&e=r.event;char line[320];int len=snprintf(line,sizeof line,"%llu,%lu,%llu,%lu,%llu,%s,%lu,%d,%d,%d,%d,%u,%u,%u,%lu,%lu\r\n",(unsigned long long)r.uptime_ms,(unsigned long)r.epoch,(unsigned long long)e.run,(unsigned long)e.sequence,(unsigned long long)e.sim_ms,lift::event_name(e.kind),(unsigned long)e.person,e.origin,e.target,e.floor,e.direction,e.weight,e.onboard,e.kg,(unsigned long)e.wait_ms,(unsigned long)e.ride_ms);
 return len>0&&len<int(sizeof line)&&f_write(&people_file,line,len,&n)==FR_OK&&n==unsigned(len);
}
bool create_log(){
 char path[32];FRESULT r;do{FILINFO existing;snprintf(path,sizeof path,"0:/P%07u.CSV",++index);if(f_stat(path,&existing)==FR_OK){r=FR_EXIST;continue;}snprintf(path,sizeof path,"0:/L%07u.CSV",index);r=f_open(&log_file,path,FA_WRITE|FA_CREATE_NEW);}while(r==FR_EXIST&&index<9999999);
 if(r!=FR_OK)return false;file_open=true;
 const char*h="uptime_ms,utc_epoch,sim_ms,seq,state,floor,target,position_mm,speed_mm_s,door_pct,load_pct,calls,flags,fault,mode,trips,health,log_dropped,timing_overruns\r\n";UINT n;
 if(f_write(&log_file,h,strlen(h),&n)!=FR_OK||n!=strlen(h)||f_sync(&log_file)!=FR_OK){close_log();return false;}return true;
}
void handover(bool usb){
 if(usb)handed=true;
 owner.store(usb?lift::StorageOwner::UsbPending:lift::StorageOwner::Released);
 elena_runtime_stop(true);elena_storage_unmount();
 bool ok=close_log();if(mounted){space();ok=(f_mount(nullptr,"0:",0)==FR_OK)&&ok;mounted=false;}
 sd_health.store(0);
 if(usb&&ok){
  DSTATUS status=disk_initialize(0);auto*card=sd_get_by_num(0);uint64_t count=card?card->sectors:0;
  if(!(status&(STA_NOINIT|STA_NODISK))&&count&&count<=0xffffffffu){sectors.store(uint32_t(count));owner.store(lift::StorageOwner::Usb);ready.store(true);return;}
 }
 if(usb||!ok){owner.store(lift::StorageOwner::Error);ready.store(false);}else{owner.store(lift::StorageOwner::Released);sd_health.store(32);}
}
}
void storage_worker_init(){
 if(sd_init_driver()&&f_mount(&fs,"0:",1)==FR_OK){
  mounted=true;
  bool time=install_tool("0:/Aufzug-RTCSync.exe","0:/Aufzug-RTCSync.exe.new","0:/Aufzug-RTCSync.exe.bak",rtc_tool_data,rtc_tool_size);
  bool config=install_tool("0:/Aufzug-Konfiguration.exe","0:/Aufzug-Konfiguration.exe.new","0:/Aufzug-Konfiguration.exe.bak",config_tool_data,config_tool_size);
  tool_ok.store(time&&config);elena_storage_mount();active=create_log();space();
 }else elena_storage_mount(false);
 owner.store(active?lift::StorageOwner::Firmware:lift::StorageOwner::Error);sd_health.store(active?2:0);
}
void storage_worker_poll(){
 elena_runtime_worker();elena_storage_poll();
 auto state=owner.load();if(handed||state==lift::StorageOwner::Usb||state==lift::StorageOwner::Ejected)return;
 Record r;if(queue_try_remove(&logqueue,&r)){
  if(active&&r.person_event){if(!write_person(r)){storage_lost.fetch_add(1);close_log();owner.store(lift::StorageOwner::Error);sd_health.store(0);}}
  else if(active){char line[384];int len=snprintf(line,sizeof line,"%llu,%lu,%llu,%lu,%s,%d,%d,%d,%d,%d,%u,%u,%u,%u,%u,%lu,%u,%lu,%lu\r\n",(unsigned long long)r.uptime_ms,(unsigned long)r.epoch,(unsigned long long)r.s.sim_ms,(unsigned long)r.s.seq,lift::name(r.s.state),r.s.floor,r.s.target,int(lroundf(r.s.pos*1000)),int(lroundf(r.s.vel*1000)),int(r.s.door),r.s.load,r.s.calls,lift::flags(r.s),unsigned(r.s.fault),unsigned(r.s.mode),(unsigned long)r.s.trips,r.health,(unsigned long)r.dropped,(unsigned long)r.lag);UINT n;
   if(len<0||len>=int(sizeof line)||f_write(&log_file,line,len,&n)!=FR_OK||n!=unsigned(len)){storage_lost.fetch_add(1);close_log();owner.store(lift::StorageOwner::Error);sd_health.store(0);}
  }else if(state!=lift::StorageOwner::Released)storage_lost.fetch_add(1);
 }
 if(request.load()&&queue_is_empty(&logqueue)){if(state!=lift::StorageOwner::Error||!ready.load())handover(true);return;}
 if(stop_sd.load()&&queue_is_empty(&logqueue)&&state!=lift::StorageOwner::Released){handover(false);return;}
 uint64_t now=time_us_64();if(active&&now>=sync_at){sync_at=now+1000000;if(f_sync(&log_file)!=FR_OK||(people_open&&f_sync(&people_file)!=FR_OK)){close_log();owner.store(lift::StorageOwner::Error);sd_health.store(0);}}
 if(active&&(f_size(&log_file)>=16*1024*1024||(people_open&&f_size(&people_file)>=16*1024*1024))){active=close_log()&&create_log();sd_health.store(active?2:0);}
 if(mounted&&now>=space_at){space_at=now+10000000;space();}
}
void storage_task(){storage_worker_init();while(true){storage_worker_poll();sleep_ms(1);}}
void storage_request_usb(){request.store(true);owner.store(lift::StorageOwner::UsbPending);}
bool storage_usb_requested(){return request.load();}
bool storage_usb_ready(){return ready.load()&&owner.load()==lift::StorageOwner::Usb;}
uint32_t storage_sector_count(){return sectors.load();}
lift::StorageView storage_view(){lift::StorageView s;s.owner=owner.load();s.free_mib=free_mib.load();s.total_mib=total_mib.load();s.space_valid=space_ok.load();s.tool_ready=tool_ok.load();s.cached=request.load();return s;}
bool storage_usb_io(uint32_t lba,uint32_t offset,void*data,uint32_t size,bool writing){
 if(!storage_usb_ready()||!lift::block_range(sectors.load(),lba,offset,size))return false;
 auto failed=[](){ready.store(false);owner.store(lift::StorageOwner::Error);return false;};
 uint8_t*p=static_cast<uint8_t*>(data);
 while(size){uint32_t n=512-offset;if(n>size)n=size;
  if(offset==0&&n==512){if((writing?disk_write(0,p,lba,1):disk_read(0,p,lba,1))!=RES_OK)return failed();}
  else{if(disk_read(0,sector_buffer,lba,1)!=RES_OK)return failed();if(writing){memcpy(sector_buffer+offset,p,n);if(disk_write(0,sector_buffer,lba,1)!=RES_OK)return failed();}else memcpy(p,sector_buffer+offset,n);}
  size-=n;p+=n;++lba;offset=0;
 }return true;
}
bool storage_usb_flush(){return storage_usb_ready()&&disk_ioctl(0,CTRL_SYNC,nullptr)==RES_OK;}
bool storage_usb_eject(){if(!storage_usb_flush())return false;ready.store(false);owner.store(lift::StorageOwner::Ejected);return true;}
