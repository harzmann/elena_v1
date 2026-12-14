#include "elena_storage.h"
#include "pico/util/queue.h"
#include "ff.h"
#include <atomic>
#include <new>
#include <stdio.h>

namespace {
using namespace lift::net;
struct Command {unsigned kind;Message message;};
queue_t incoming,outgoing;
std::atomic<unsigned> config_state{0},error_state{1};
std::atomic<uint32_t> pending_count{0},lost_count{0};
Config settings;
bool mounted=false,published=false,file_open=false;
struct FileIO {
 FIL file{};
 bool read(uint32_t offset,void*data,size_t size){UINT got=0;return f_lseek(&file,offset)==FR_OK&&f_read(&file,data,UINT(size),&got)==FR_OK&&got==size;}
 bool write(uint32_t offset,const void*data,size_t size){UINT got=0;return f_lseek(&file,offset)==FR_OK&&f_write(&file,data,UINT(size),&got)==FR_OK&&got==size;}
 bool sync(){return f_sync(&file)==FR_OK;}
 uint32_t size(){return uint32_t(f_size(&file));}
} file;
using Queue=Journal<FileIO>;
alignas(Queue) uint8_t queue_memory[sizeof(Queue)];Queue*journal=nullptr;
bool config_file(const char*path){
 FIL f;if(f_open(&f,path,FA_READ)!=FR_OK)return false;char input[769];UINT got=0;
 bool ok=f_size(&f)<=768&&f_read(&f,input,768,&got)==FR_OK;ok=(f_close(&f)==FR_OK)&&ok;
 return ok&&parse_config(input,got,settings);
}
bool text_file(const char*path,const char*text){
 FIL f;if(f_open(&f,path,FA_WRITE|FA_CREATE_ALWAYS)!=FR_OK)return false;UINT n=0;size_t len=strlen(text);
 bool ok=f_write(&f,text,UINT(len),&n)==FR_OK&&n==len;ok=(f_sync(&f)==FR_OK)&&ok;return (f_close(&f)==FR_OK)&&ok;
}
}
void elena_storage_prepare(){queue_init(&incoming,sizeof(Command),4);queue_init(&outgoing,sizeof(lift::net::Message),1);}
unsigned elena_storage_config(lift::net::Config&out){unsigned state=config_state.load(std::memory_order_acquire);if(state==2)out=settings;return state;}
bool elena_storage_enqueue(const lift::net::Message&m){static Command c{};c.kind=1;c.message=m;return queue_try_add(&incoming,&c);}
bool elena_storage_ack(const char*id){static Command c{};c.kind=2;if(strlen(id)!=36)return false;strcpy(c.message.event,id);return queue_try_add(&incoming,&c);}
bool elena_storage_note(const char*text){static Command c{};c.kind=3;if(strlen(text)>=sizeof(c.message.json))return false;strcpy(c.message.json,text);return queue_try_add(&incoming,&c);}
bool elena_storage_head(lift::net::Message&m){return queue_try_remove(&outgoing,&m);}
uint32_t elena_storage_count(){return pending_count.load();}
uint32_t elena_storage_lost(){return lost_count.load();}
unsigned elena_storage_error(){return error_state.load();}
void elena_storage_mount(bool available){
 if(!available){config_state.store(1,std::memory_order_release);return;}
 mounted=true;
 text_file("0:/ELENADEV.TXT","ELENA-PICO/1\r\nboard=pico2_w\r\nfirmware=1.5.2\r\n");
 FILINFO info;bool exists=f_stat("0:/ELENA.CFG",&info)==FR_OK;
 bool valid=config_file("0:/ELENA.CFG");
 if(!valid&&!exists&&config_file("0:/ELENA.BAK"))valid=f_rename("0:/ELENA.BAK","0:/ELENA.CFG")==FR_OK;
 if(valid&&settings.wifi){
  bool fresh=f_stat("0:/NETQUEUE.BIN",&info)==FR_NO_FILE;
  if(f_open(&file.file,"0:/NETQUEUE.BIN",FA_READ|FA_WRITE|FA_OPEN_ALWAYS)==FR_OK){
   file_open=true;journal=new(queue_memory) Queue(file,10000,settings.device);
   if(!journal->open(fresh)){journal=nullptr;error_state.store(3);f_close(&file.file);file_open=false;}
   else {pending_count.store(journal->count());error_state.store(0);}
  }else error_state.store(4);
 }
 config_state.store(valid?2:exists?3:1,std::memory_order_release);
}
void elena_storage_poll(){
 if(!mounted)return;
 static Command c{};
 for(unsigned n=0;n<4&&queue_try_remove(&incoming,&c);n++){
  if(c.kind==3){if(!text_file("0:/ELENAST.TXT",c.message.json))error_state.store(4);continue;}
  if(!journal){if(c.kind==1)lost_count.fetch_add(1);continue;}
  if(c.kind==1){
   if(!journal->append(c.message)){lost_count.fetch_add(1);error_state.store(journal->count()==10000?2:4);}
   else error_state.store(0);
  }else if(c.kind==2){
   if(!journal->acknowledge(c.message.event))error_state.store(4);else error_state.store(0);
   published=false;
  }
  pending_count.store(journal->count());
 }
 if(journal&&!published&&journal->count()){
  static Message first;
  if(journal->peek(first)){if(queue_try_add(&outgoing,&first))published=true;}
  else error_state.store(3);
 }
}
void elena_storage_unmount(){
 elena_storage_poll();
 if(file_open){bool ok=f_sync(&file.file)==FR_OK;ok=(f_close(&file.file)==FR_OK)&&ok;if(!ok)error_state.store(4);file_open=false;}
 journal=nullptr;mounted=false;
}
