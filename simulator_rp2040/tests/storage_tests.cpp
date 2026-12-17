#include "storage_service.h"
#include "storage_record.h"
#include "rtcsync_payload.h"
#include "config_payload.h"
#include "elena_storage.h"
#include "elena_sample.h"
#include "time_protocol.h"
#include "pico/util/queue.h"
#include "pico/stdlib.h"
#include "sd_card.h"
#include "ff.h"
#include "diskio.h"
#include <atomic>
#include <vector>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
queue_t logqueue;std::atomic<uint32_t>sd_health{0},storage_lost{0},fat_epoch{0};std::atomic<bool>stop_sd{false};
std::vector<uint8_t>media(16*1024*1024);sd_card_t card{media.size()/512};bool missing=false,fail_write=false;
unsigned checks=0;uint8_t sense=0,asc=0;
void check(bool v,const char*what){++checks;if(!v){fprintf(stderr,"FAIL %u: %s\n",checks,what);exit(1);}}
bool sd_init_driver(){return !missing;}
sd_card_t*sd_get_by_num(unsigned n){return n?nullptr:&card;}
extern "C" DSTATUS disk_initialize(BYTE){return missing?STA_NOINIT:0;}
extern "C" DSTATUS disk_status(BYTE){return missing?STA_NOINIT:0;}
extern "C" DRESULT disk_read(BYTE,BYTE*b,LBA_t sector,UINT count){if(missing||uint64_t(sector)+count>card.sectors)return RES_ERROR;memcpy(b,media.data()+uint64_t(sector)*512,count*512);return RES_OK;}
extern "C" DRESULT disk_write(BYTE,const BYTE*b,LBA_t sector,UINT count){if(missing||fail_write||uint64_t(sector)+count>card.sectors)return RES_ERROR;memcpy(media.data()+uint64_t(sector)*512,b,count*512);return RES_OK;}
extern "C" DRESULT disk_ioctl(BYTE,BYTE cmd,void*b){if(missing)return RES_ERROR;switch(cmd){case GET_SECTOR_COUNT:*(LBA_t*)b=card.sectors;break;case GET_SECTOR_SIZE:*(WORD*)b=512;break;case GET_BLOCK_SIZE:*(DWORD*)b=1;break;case CTRL_SYNC:break;default:return RES_PARERR;}return RES_OK;}
extern "C" void tud_msc_set_sense(uint8_t,uint8_t key,uint8_t a,uint8_t){sense=key;asc=a;}
extern "C" bool tud_msc_test_unit_ready_cb(uint8_t);
extern "C" bool tud_msc_start_stop_cb(uint8_t,uint8_t,bool,bool);
extern "C" bool tud_msc_is_writable_cb(uint8_t);
extern "C" void tud_msc_capacity_cb(uint8_t,uint32_t*,uint16_t*);
extern "C" int32_t tud_msc_read10_cb(uint8_t,uint32_t,uint32_t,void*,uint32_t);
extern "C" int32_t tud_msc_write10_cb(uint8_t,uint32_t,uint32_t,uint8_t*,uint32_t);
extern "C" int32_t tud_msc_scsi_cb(uint8_t,const uint8_t[16],void*,uint16_t);
int main(int argc,char**argv){
 check(argc==2,"scenario");bool absent=!strcmp(argv[1],"missing"),blocked=!strcmp(argv[1],"writefail"),full=!strcmp(argv[1],"full"),blank=!strcmp(argv[1],"unformatted"),same=!strcmp(argv[1],"same"),recover=!strcmp(argv[1],"recover"),replace=!strcmp(argv[1],"replace");DWORD original_cluster=0;
 uint8_t work[4096];MKFS_PARM opt={};opt.fmt=FM_FAT|FM_SFD;
 if(!blank)check(f_mkfs("0:",&opt,work,sizeof work)==FR_OK,"format memory card");
 bool network=!strcmp(argv[1],"network");
 if(full||same||recover||replace||network){
  FATFS setup;check(f_mount(&setup,"0:",1)==FR_OK,"prepare existing card");FIL f;UINT n;
  auto put=[&](const char*path,const uint8_t*data,UINT len){check(f_open(&f,path,FA_CREATE_ALWAYS|FA_WRITE)==FR_OK,"create fixture");check(f_write(&f,data,len,&n)==FR_OK&&n==len,"write fixture");original_cluster=f.obj.sclust;check(f_close(&f)==FR_OK,"close fixture");};
  put("0:/USER.TXT",(const uint8_t*)"untouched",9);
  if(network){const char*config="ELENA-PICO/1\r\nwifi=1\r\nssid=Labor\r\npassword=local-test-only\r\ntoken=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx\r\ndevice_id=c2aa1012-4155-4fad-9050-e18c5a670017\r\nmode=2\r\nautostart=1\r\nseed=123\r\n";put("0:/ELENA.CFG",(const uint8_t*)config,strlen(config));}
  if(same||recover)put(recover?"0:/Aufzug-RTCSync.exe.bak":"0:/Aufzug-RTCSync.exe",rtc_tool_data,rtc_tool_size);
  if(recover)put("0:/Aufzug-RTCSync.exe.new",(const uint8_t*)"partial",7);
  if(replace)put("0:/Aufzug-RTCSync.exe",(const uint8_t*)"old-version",11);
  if(full){check(f_open(&f,"0:/FILL.BIN",FA_CREATE_ALWAYS|FA_WRITE)==FR_OK,"fill card");std::vector<uint8_t>chunk(1024*1024);do{check(f_write(&f,chunk.data(),chunk.size(),&n)==FR_OK,"fill until no free space");}while(n==chunk.size());check(f_close(&f)==FR_OK,"close full card");}
  check(f_mount(nullptr,"0:",0)==FR_OK,"close prepared card");
 }
 missing=absent;elena_storage_prepare();queue_init(&logqueue,sizeof(Record),256);storage_worker_init();
 if(blocked){Record r{};check(queue_try_add(&logqueue,&r),"enqueue before simulated write fault");fail_write=true;}
 check(!storage_usb_ready(),"never expose while firmware mounted");
 if(!absent&&!blocked&&!full&&!blank){
  auto v=storage_view();check(v.owner==lift::StorageOwner::Firmware&&v.space_valid&&v.tool_ready,"firmware stats and helper installed");check(v.free_mib<=v.total_mib&&v.total_mib>0,"valid free/total capacity");
  FIL f;UINT n;std::vector<uint8_t>b(rtc_tool_size);check(f_open(&f,"0:/Aufzug-RTCSync.exe",FA_READ)==FR_OK,"helper file exists");check(f_read(&f,b.data(),b.size(),&n)==FR_OK&&n==b.size()&&!memcmp(b.data(),rtc_tool_data,n),"exact embedded EXE copied");check(f_close(&f)==FR_OK,"helper closed");
  b.resize(config_tool_size);check(f_open(&f,"0:/Aufzug-Konfiguration.exe",FA_READ)==FR_OK,"configuration tool installed");check(f_read(&f,b.data(),b.size(),&n)==FR_OK&&n==b.size()&&!memcmp(b.data(),config_tool_data,n),"configuration EXE bytes match flash");check(f_close(&f)==FR_OK,"configuration tool closed");
  if(network){
   lift::net::Config cfg;check(elena_storage_config(cfg)==2&&cfg.mode==2&&cfg.seed==123,"configuration read from actual FatFs");
   lift::net::Message message,head;lift::Snapshot snapshot;
   check(lift::net::sample(message,snapshot,"c2aa1012-4155-4fad-9050-e18c5a670018","c2aa1012-4155-4fad-9050-e18c5a670019",1,1797163200,0),"queue sample");
   check(elena_storage_enqueue(message),"cross-core enqueue");storage_worker_poll();check(elena_storage_count()==1&&elena_storage_head(head)&&!strcmp(head.event,message.event),"persistent head delivered");
   check(elena_storage_ack(head.event),"application receipt posted");storage_worker_poll();check(elena_storage_count()==0,"durable ACK advances queue");
   check(elena_storage_enqueue(message),"requeue for USB persistence");storage_worker_poll();check(elena_storage_count()==1,"unacknowledged sample retained");
   check(elena_storage_note("Firmware test\r\nPuffer: 1\r\n"),"status note queued");storage_worker_poll();
  }
  if(same){check(f_open(&f,"0:/Aufzug-RTCSync.exe",FA_READ)==FR_OK,"inspect unchanged helper");check(f.obj.sclust==original_cluster,"identical helper not rewritten");check(f_close(&f)==FR_OK,"close unchanged helper");}
  if(same||recover||replace){uint8_t user[9];check(f_open(&f,"0:/USER.TXT",FA_READ)==FR_OK&&f_read(&f,user,9,&n)==FR_OK&&n==9&&!memcmp(user,"untouched",9),"unrelated files preserved");check(f_close(&f)==FR_OK,"close user file");FILINFO fi;check(f_stat("0:/Aufzug-RTCSync.exe.new",&fi)==FR_NO_FILE&&f_stat("0:/Aufzug-RTCSync.exe.bak",&fi)==FR_NO_FILE,"installer leaves no pending/backup files");}
  for(int i=0;i<5;i++){Record r{};r.s.seq=i+1;r.s.running=false;
   if(!strcmp(argv[1],"persons")&&i==0){r.person_event=true;r.event.run=7;r.event.person=1;r.event.kind=lift::PersonEventKind::CarPress;r.event.target=4;}
   check(queue_try_add(&logqueue,&r),"enqueue final logs");}
 }
 storage_request_usb();check(!tud_msc_test_unit_ready_cb(0),"MSC unavailable until drained");
 if(!absent&&!blocked&&!full&&!blank){for(int i=0;i<4;i++){storage_worker_poll();check(!storage_usb_ready(),"no early handover while logs queued");}}
 storage_worker_poll();
 if(absent||blocked){check(!storage_usb_ready(),"failed storage never handed over");check(storage_view().owner==lift::StorageOwner::Error,"storage error visible");puts("PASS failed/missing SD remains unavailable to MSC");return 0;}
 check(tud_msc_test_unit_ready_cb(0)&&tud_msc_is_writable_cb(0),"MSC ready/writable after close/unmount");
 if(full||blank){auto v=storage_view();check(!v.tool_ready,"helper installation failure visible");if(full)check(v.space_valid&&v.free_mib==0,"full card accurately reported");else check(!v.space_valid,"unformatted capacity not invented");puts("PASS full/unformatted SD exposed exclusively for PC cleanup/format; no automatic formatting");return 0;}
 FILINFO fi;check(f_stat("0:/L0000001.CSV",&fi)==FR_NOT_ENABLED,"FatFs unmounted before raw host I/O");
 if(!strcmp(argv[1],"persons")){FATFS host;FIL log;UINT n;char contents[1024]{};check(f_mount(&host,"0:",1)==FR_OK,"host mounts exclusively handed-over card");check(f_open(&log,"0:/P0000001.CSV",FA_READ)==FR_OK,"person event companion file exists");check(f_read(&log,contents,sizeof(contents)-1,&n)==FR_OK&&strstr(contents,"run,sequence")&&strstr(contents,"CAR_PRESS")&&strstr(contents,",7,"),"person log header, run and button event persisted before handover");check(f_close(&log)==FR_OK&&f_mount(nullptr,"0:",0)==FR_OK,"host inspection closes volume");}
 auto v=storage_view();check(v.cached&&v.space_valid,"capacity cached while host owns SD");uint32_t count;uint16_t size;tud_msc_capacity_cb(0,&count,&size);check(count==card.sectors&&size==512,"real SD sector capacity");
 uint8_t b[600],copy[600];for(unsigned i=0;i<sizeof b;i++)b[i]=uint8_t(i*17);
 uint32_t last=count-2;std::vector<uint8_t>before(media.end()-1024,media.end());
 if(!strcmp(argv[1],"hosterror")){missing=true;check(tud_msc_read10_cb(0,last,0,b,512)<0,"host I/O failure surfaced");check(!storage_usb_ready()&&storage_view().owner==lift::StorageOwner::Error,"host I/O failure latches unavailable");missing=false;storage_worker_poll();check(!storage_usb_ready(),"no firmware remount after host error");puts("PASS host media errors are latched without unsafe remount");return 0;}
 check(tud_msc_write10_cb(0,last,37,b,sizeof b)==sizeof b,"partial write crosses sector safely");check(tud_msc_read10_cb(0,last,37,copy,sizeof copy)==sizeof copy&&!memcmp(b,copy,sizeof b),"partial read roundtrip");
 check(!memcmp(media.data()+uint64_t(last)*512,before.data(),37)&&!memcmp(media.data()+uint64_t(last)*512+637,before.data()+637,1024-637),"partial writes preserve neighboring bytes");
 check(tud_msc_read10_cb(0,count-1,500,copy,20)<0&&asc==0x21,"reject beyond disk end");check(tud_msc_read10_cb(0,0,512,copy,1)<0,"reject invalid sector offset");check(tud_msc_read10_cb(1,0,0,copy,1)<0,"reject invalid LUN");
 uint8_t scsi[16]{};scsi[0]=0x35;check(tud_msc_scsi_cb(0,scsi,nullptr,0)==0,"cache sync");scsi[0]=0x1e;scsi[4]=1;check(tud_msc_scsi_cb(0,scsi,nullptr,0)==0,"prevent removal");check(!tud_msc_start_stop_cb(0,0,false,true)&&storage_usb_ready(),"prevented eject rejected");
 scsi[4]=0;check(tud_msc_scsi_cb(0,scsi,nullptr,0)==0,"allow removal");check(tud_msc_start_stop_cb(0,0,false,true),"eject after sync");check(!storage_usb_ready()&&storage_view().owner==lift::StorageOwner::Ejected,"eject latch");check(tud_msc_start_stop_cb(0,0,true,true)&&!storage_usb_ready(),"load/start cannot reverse eject latch");
 check(tud_msc_write10_cb(0,0,0,b,512)<0,"no writes after eject");storage_worker_poll();check(storage_view().owner==lift::StorageOwner::Ejected,"worker never remounts host filesystem");
 LiftTimeProtocol t;char answer[96];unsigned calls=0;uint32_t epoch=0;auto setter=[&](uint32_t v){++calls;epoch=v;return true;};
 check(t.process("LIFT-TIME? 1234abcd",100,answer,sizeof answer,setter)&&!strcmp(answer,"LIFT-TIME READY 1234abcd V1"),"time identification");
 t.process("LIFT-TIME 1234abcd 2024-02-29T12:34:56Z",200,answer,sizeof answer,setter);check(calls==1&&epoch==1709210096&&!strcmp(answer,"LIFT-TIME OK 1234abcd 2024-02-29T12:34:56Z"),"UTC calendar handshake");
 t.process("LIFT-TIME 1234abcd 2024-02-29T12:34:56Z",201,answer,sizeof answer,setter);check(calls==1,"replay rejected");
 for(const char*s:{"LIFT-TIME wrong 2024-02-29T12:34:56Z","LIFT-TIME 1234abcd 2026-02-29T12:34:56Z","LIFT-TIME 1234abcd 2026-12-12T25:00:00Z","LIFT-TIME 1234abcd 2026-12-12T12:00:00Z extra"}){t.process("LIFT-TIME? 1234abcd",1000,answer,sizeof answer,setter);t.process(s,1100,answer,sizeof answer,setter);check(calls==1,"invalid time never reaches setter");}
 t.process("LIFT-TIME? 1234abcd",1000,answer,sizeof answer,setter);t.process("LIFT-TIME 1234abcd 2026-12-12T12:00:00Z",7000,answer,sizeof answer,setter);check(calls==1,"expired nonce rejected");
 t.process("LIFT-TIME? 1234abcd",8000,answer,sizeof answer,setter);t.process("LIFT-TIME 1234abcd 2026-12-12T12:00:00Z",8100,answer,sizeof answer,[](uint32_t){return false;});check(!strcmp(answer,"LIFT-TIME ERR 1234abcd"),"RTC failure not acknowledged as success");
 printf("PASS real FatFs: EXE installation, free space, log drain, exclusive handover, MSC read/write/range/eject and RTC nonce protocol (%u checks)\n",checks);
}
