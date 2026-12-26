#pragma once
// Copyright (c) 2026 Joerg Harzmann. Small-copy durable LittleFS journal backend.
// The logical header/record bytes and alternating-header recovery stay unchanged.
#include <cstdio>
#include <cstring>
#include <cstdint>
#include <algorithm>
#include <sys/stat.h>
#ifdef _WIN32
#include <io.h>
#else
#include <unistd.h>
#endif
namespace paged26 {
constexpr uint32_t PageBytes=4096;
inline bool durable(FILE* f){
    if(!f||fflush(f))return false;
#ifdef _WIN32
    return _commit(_fileno(f))==0;
#else
    return fsync(fileno(f))==0;
#endif
}
struct IO {
    char root[256]{};uint32_t slotCapacity=0,logical=0;FILE* meta=nullptr;FILE* page=nullptr;
    int current=-1;bool metaDirty=false,pageDirty=false,failed=false,truncate=false;uint64_t resetPages[2]{};
    IO(const char* directory,uint32_t count):slotCapacity(count){if(count&&count<=512&&strlen(directory)<sizeof(root))strcpy(root,directory);else failed=true;}
    IO(const IO&)=delete;IO& operator=(const IO&)=delete;
    ~IO(){close();}
    void path(char* out,int index)const{if(index<0)snprintf(out,320,"%s/meta.bin",root);else snprintf(out,320,"%s/page%02d.bin",root,index);}
    bool sync(){
        if(failed)return false;
        if(metaDirty){if(!durable(meta)){failed=true;return false;}metaDirty=false;}
        if(pageDirty){if(!durable(page)){failed=true;return false;}pageDirty=false;}
        return true;
    }
    bool close(){bool ok=sync();if(page){ok=fclose(page)==0&&ok;page=nullptr;}if(meta){ok=fclose(meta)==0&&ok;meta=nullptr;}current=-1;return ok;}
    bool open(bool create=false,bool reset=false){
        if(failed||!close())return false;truncate=reset;resetPages[0]=resetPages[1]=0;logical=0;
        char name[320];path(name,-1);meta=fopen(name,reset?"w+b":"r+b");if(!meta&&create)meta=fopen(name,"w+b");if(!meta)return false;
        struct stat st{};if(stat(name,&st)||st.st_size>1024)return false;logical=st.st_size;
        unsigned pages=(slotCapacity*1024+PageBytes-1)/PageBytes;if(pages>128)return false;
        if(!reset)for(unsigned i=0;i<pages;i++){
            path(name,i);if(!stat(name,&st)){if(st.st_size>PageBytes)return false;logical=std::max(logical,uint32_t(1024+i*PageBytes+st.st_size));}
        }
        return true;
    }
    FILE* select(unsigned index,bool create){
        if(current==int(index)&&page)return page;
        if(page){if(pageDirty&&!durable(page)){failed=true;return nullptr;}pageDirty=false;fclose(page);page=nullptr;}
        char name[320];path(name,index);bool reset=truncate&&!(resetPages[index/64]&(uint64_t(1)<<(index%64)));
        page=fopen(name,reset?"w+b":"r+b");if(!page&&create)page=fopen(name,"w+b");
        if(page){resetPages[index/64]|=uint64_t(1)<<(index%64);current=index;}return page;
    }
    bool transfer(uint32_t off,void* data,size_t n,bool writing){
        if(failed||!meta||uint64_t(off)+n>1024+uint64_t(slotCapacity)*1024)return false;
        auto* bytes=static_cast<uint8_t*>(data);
        while(n){
            bool header=off<1024;uint32_t at=header?off:(off-1024)%PageBytes;
            size_t count=std::min(n,size_t((header?1024:PageBytes)-at));
            FILE* f=header?meta:select((off-1024)/PageBytes,writing);if(!f||fseek(f,at,SEEK_SET))return false;
            if(writing){if(fwrite(bytes,1,count,f)!=count){failed=true;return false;}(header?metaDirty:pageDirty)=true;logical=std::max(logical,uint32_t(off+count));}
            else if(fread(bytes,1,count,f)!=count)return false;
            bytes+=count;off+=count;n-=count;
        }return true;
    }
    bool read(uint32_t off,void* p,size_t n){return transfer(off,p,n,false);}
    bool write(uint32_t off,const void* p,size_t n){return transfer(off,const_cast<void*>(p),n,true);}
    uint64_t size(){return logical;}
};
}
