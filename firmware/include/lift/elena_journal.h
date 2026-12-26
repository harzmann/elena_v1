#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>

namespace lift::net {
inline uint32_t crc32(const void*data,size_t length){
 uint32_t crc=0xffffffffu;const auto*p=(const uint8_t*)data;
 while(length--){crc^=*p++;for(int b=0;b<8;b++)crc=(crc>>1)^(0xedb88320u&(0u-(crc&1)));}
 return ~crc;
}
#pragma pack(push,1)
struct Message {
 uint32_t magic=0x314d4c45;
 uint16_t length=0,reserved=0;
 char event[37]{};
 char json[975]{};
 uint32_t crc=0;
 void seal(){crc=crc32(this,sizeof(*this)-4);}
 bool valid()const{return magic==0x314d4c45&&length>0&&length<sizeof(json)&&json[length]==0&&event[36]==0&&strlen(event)==36&&crc==crc32(this,sizeof(*this)-4);}
};
struct Header {
 uint32_t magic=0x31514c45,version=1;
 uint64_t generation=0;
 uint32_t head=0,count=0,capacity=0;
 char device[37]{};
 uint8_t padding[443]{};
 uint32_t crc=0;
 void seal(){crc=crc32(this,sizeof(*this)-4);}
 bool valid(uint32_t cap,const char*owner)const{return magic==0x31514c45&&version==1&&capacity==cap&&head<cap&&count<=cap&&device[36]==0&&!strcmp(device,owner)&&crc==crc32(this,sizeof(*this)-4);}
};
#pragma pack(pop)
static_assert(sizeof(Message)==1024&&sizeof(Header)==512,"journal disk format");

// IO implements read(offset,data,size), write(offset,data,size), sync(), size().
// Data is synced before publishing a new header; alternating headers survive a torn update.
template<class IO>class Journal {
 IO&io;Header current{},scratch{};Message first{};uint32_t cap;char owner[37]{};unsigned slot=0;bool opened=false,failed=false;
 bool commit(Header&next){
  next.generation=current.generation+1;next.seal();unsigned other=slot^1;
  if(!io.write(other*512,&next,sizeof next)||!io.sync()){failed=true;return false;}
  current=next;slot=other;return true;
 }
public:
 Journal(IO&file,uint32_t capacity,const char*device=""):io(file),cap(capacity){if(strlen(device)<=36)strcpy(owner,device);}
 bool open(bool fresh){
  opened=false;failed=false;if(!cap)return false;
  if(fresh){
   uint8_t zero=0;current=Header{};current.capacity=cap;strcpy(current.device,owner);current.generation=1;current.seal();scratch=current;scratch.generation=0;scratch.seal();
   if(!io.write(1024+cap*1024-1,&zero,1)||!io.write(0,&current,512)||!io.write(512,&scratch,512)||!io.sync())return false;
   slot=0;
  }else{
   bool av=io.read(0,&current,512)&&current.valid(cap,owner),bv=io.read(512,&scratch,512)&&scratch.valid(cap,owner);
   if((!av&&!bv)||io.size()!=1024+cap*1024)return false;
   slot=(!av||(bv&&scratch.generation>current.generation))?1:0;if(slot)current=scratch;
  }
  opened=true;return true;
 }
 uint32_t count()const{return opened?current.count:0;}
 bool peek(Message&message){return opened&&current.count&&io.read(1024+current.head*1024,&message,sizeof message)&&message.valid();}
 bool peekAt(uint32_t index,Message&message){return opened&&index<current.count&&io.read(1024+((current.head+index)%cap)*1024,&message,sizeof message)&&message.valid();}
 bool append(const Message&message){
  if(!opened||failed||current.count==cap||!message.valid())return false;
  uint32_t at=(current.head+current.count)%cap;
  if(!io.write(1024+at*1024,&message,sizeof message)||!io.sync()){failed=true;return false;}
  scratch=current;++scratch.count;return commit(scratch);
 }
 bool acknowledge(const char*id){
  if(failed||!peek(first)||strcmp(first.event,id))return false;
  scratch=current;scratch.head=(scratch.head+1)%cap;--scratch.count;return commit(scratch);
 }
};
}
