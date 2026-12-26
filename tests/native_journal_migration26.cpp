// Copyright (c) 2026 Joerg Harzmann. Interrupted migration and paged durability checks.
#include "journal_migration26.h"
#include <filesystem>
#include <fstream>
#include <map>
#include <vector>
#include <chrono>
#include <iostream>
#define CHECK(x) do{if(!(x)){std::cerr<<"CHECK failed line "<<__LINE__<<": " #x "\n";return 1;}}while(0)
namespace fs=std::filesystem;
const char* owner="12345678-1234-4234-8234-123456789abc";
struct Disk:migration26::Legacy {
    bool write(uint32_t off,const void* p,size_t n){return file&&!fseek(file,off,SEEK_SET)&&fwrite(p,1,n,file)==n;}
    bool sync(){return paged26::durable(file);}
};
lift::net::Message message(unsigned n){lift::net::Message m;snprintf(m.event,sizeof(m.event),"12345678-1234-4234-8234-%012u",n);snprintf(m.json,sizeof(m.json),"{\"event_id\":\"%s\",\"n\":%u}",m.event,n);m.length=strlen(m.json);m.seal();return m;}
std::string bytes(const fs::path& p){std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
bool legacy(const fs::path& dir,unsigned cap,bool full=true){fs::create_directories(dir);Disk d;d.file=fopen((dir/"queue.bin").string().c_str(),"w+b");lift::net::Journal<Disk> q(d,cap,owner);if(!d.file||!q.open(true))return false;for(unsigned i=0;full&&i<cap;i++)if(!q.append(message(i)))return false;return true;}
int main(){
    const auto root=fs::temp_directory_path()/("elena-paged26-"+std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));fs::create_directories(root);
    std::vector<uint8_t> work(8192);auto idle=[](){return true;};
    for(unsigned stop:{1u,11u,21u,45u}){
        auto d=root/('s'+std::to_string(stop));CHECK(legacy(d,32));auto original=bytes(d/"queue.bin");unsigned calls=0;
        CHECK(migration26::initialize(d.string().c_str(),32,owner,[&](){return ++calls!=stop;},work.data(),4096)==migration26::Result::Interrupted);
        CHECK(!fs::exists(d/"journal26"));CHECK(bytes(d/"queue.bin")==original);
        CHECK(migration26::initialize(d.string().c_str(),32,owner,idle,work.data(),4096)==migration26::Result::Migrated);
        CHECK(bytes(d/"queue.bin")==original);
        paged26::IO io((d/"journal26").string().c_str(),32);CHECK(io.open());lift::net::Journal<paged26::IO> q(io,32,owner);CHECK(q.open(false));CHECK(q.count()==32);
        std::map<std::string,std::string> pages;for(auto& f:fs::directory_iterator(d/"journal26"))if(f.path().filename().string().find("page")==0)pages[f.path().filename().string()]=bytes(f.path());
        for(unsigned i=0;i<3;i++)CHECK(q.acknowledge(message(i).event));CHECK(io.sync());
        for(auto& p:pages)CHECK(bytes(d/"journal26"/p.first)==p.second); // acknowledgements never rewrite data pages
        CHECK(io.close());CHECK(io.open());CHECK(q.open(false));CHECK(q.count()==29);
        for(unsigned n=32;n<232;n++){
            lift::net::Message m;CHECK(q.peek(m));CHECK(q.acknowledge(m.event));CHECK(q.append(message(n)));
        }
        CHECK(io.close());CHECK(io.open());CHECK(q.open(false));CHECK(q.count()==29);
        for(auto& f:fs::directory_iterator(d/"journal26"))CHECK(fs::file_size(f.path())<=paged26::PageBytes);
        CHECK(bytes(d/"queue.bin")==original);
    }
    // Cover both 64-bit page masks and the final record of the real capacity.
    auto full=root/"full512";CHECK(legacy(full,512));const auto fullOriginal=bytes(full/"queue.bin");auto original=fullOriginal;
    CHECK(migration26::initialize(full.string().c_str(),512,owner,idle,work.data(),4096)==migration26::Result::Migrated);
    {paged26::IO io((full/"journal26").string().c_str(),512);CHECK(io.open());lift::net::Journal<paged26::IO> q(io,512,owner);CHECK(q.open(false));lift::net::Message m;CHECK(q.peekAt(511,m));CHECK(!strcmp(m.event,message(511).event));}
    CHECK(bytes(full/"queue.bin")==fullOriginal);
    auto wrapped=root/"wrapped";CHECK(legacy(wrapped,32));
    {Disk d;d.file=fopen((wrapped/"queue.bin").string().c_str(),"r+b");lift::net::Journal<Disk> q(d,32,owner);CHECK(q.open(false));for(unsigned i=0;i<14;i++){CHECK(q.acknowledge(message(i).event));CHECK(q.append(message(i+32)));}}
    original=bytes(wrapped/"queue.bin");
    CHECK(migration26::initialize(wrapped.string().c_str(),32,owner,idle,work.data(),4096)==migration26::Result::Migrated);
    {paged26::IO io((wrapped/"journal26").string().c_str(),32);CHECK(io.open());lift::net::Journal<paged26::IO> q(io,32,owner);CHECK(q.open(false));for(unsigned i=0;i<32;i++){lift::net::Message m;CHECK(q.peekAt(i,m));CHECK(!strcmp(m.event,message(i+14).event));}}
    CHECK(bytes(wrapped/"queue.bin")==original);
    auto badslot=root/"badslot";CHECK(legacy(badslot,32));
    {FILE* f=fopen((badslot/"queue.bin").string().c_str(),"r+b");CHECK(f);CHECK(!fseek(f,1024+5*1024+10,SEEK_SET));uint8_t bad=0;CHECK(fwrite(&bad,1,1,f)==1);CHECK(paged26::durable(f));fclose(f);}
    original=bytes(badslot/"queue.bin");CHECK(migration26::initialize(badslot.string().c_str(),32,owner,idle,work.data(),4096)==migration26::Result::Invalid);CHECK(!fs::exists(badslot/"journal26"));CHECK(bytes(badslot/"queue.bin")==original);
    auto empty=root/"empty-owner";CHECK(legacy(empty,32,false));original=bytes(empty/"queue.bin");const char* nextOwner="87654321-1234-4234-8234-123456789abc";
    CHECK(migration26::initialize(empty.string().c_str(),32,nextOwner,idle,work.data(),4096)==migration26::Result::Fresh);CHECK(bytes(empty/"queue.bin")==original);
    {paged26::IO io((empty/"journal26").string().c_str(),32);CHECK(io.open());lift::net::Journal<paged26::IO> q(io,32,nextOwner);CHECK(q.open(false));CHECK(q.count()==0);}
    // A corrupt active journal must fail closed instead of silently restoring
    // the stale legacy backup or initialising an empty queue.
    {FILE* f=fopen((full/"journal26/meta.bin").string().c_str(),"r+b");CHECK(f);uint8_t bad=0;CHECK(fwrite(&bad,1,1,f)==1);CHECK(!fseek(f,512,SEEK_SET));CHECK(fwrite(&bad,1,1,f)==1);CHECK(paged26::durable(f));fclose(f);}
    CHECK(migration26::initialize(full.string().c_str(),512,owner,idle,work.data(),4096)==migration26::Result::Existing);
    {paged26::IO io((full/"journal26").string().c_str(),512);CHECK(io.open());lift::net::Journal<paged26::IO> q(io,512,owner);CHECK(!q.open(false));}
    CHECK(bytes(full/"queue.bin")==fullOriginal);
    auto fresh=root/"fresh";fs::create_directory(fresh);
    CHECK(migration26::initialize(fresh.string().c_str(),32,owner,idle,work.data(),4096)==migration26::Result::Fresh);
    {paged26::IO io((fresh/"journal26").string().c_str(),32);CHECK(io.open());lift::net::Journal<paged26::IO> q(io,32,owner);CHECK(q.open(false));CHECK(q.count()==0);CHECK(q.append(message(7)));CHECK(q.acknowledge(message(7).event));}
    CHECK(migration26::initialize(fresh.string().c_str(),32,owner,[](){return false;},nullptr,0)==migration26::Result::Existing);
    auto wrong=root/"wrong";CHECK(legacy(wrong,32));original=bytes(wrong/"queue.bin");
    CHECK(migration26::initialize(wrong.string().c_str(),32,"other-device",idle,work.data(),4096)==migration26::Result::Invalid);CHECK(bytes(wrong/"queue.bin")==original);
    auto unknown=root/"unknown";fs::create_directory(unknown);
    CHECK(migration26::initialize(unknown.string().c_str(),32,owner,[](){return false;},work.data(),4096)==migration26::Result::Interrupted);
    original=bytes(unknown/"journal26.pending/meta.bin");
    CHECK(migration26::initialize(unknown.string().c_str(),32,owner,idle,work.data(),4096)==migration26::Result::Invalid);
    CHECK(bytes(unknown/"journal26.pending/meta.bin")==original);
    std::cout<<"Paged journal: interrupted copies/verification, restart, wrap, immutable legacy, 512 slots, bounded pages and corruption checks passed\n";
}
