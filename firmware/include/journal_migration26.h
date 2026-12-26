#pragma once
// Copyright (c) 2026 Joerg Harzmann. Verified, restartable journal migration.
// Activation is one directory rename. The legacy source is never modified.
#include "paged_journal26.h"
#include "lift/elena_journal.h"
#include <cerrno>
#ifdef _WIN32
#include <direct.h>
#endif
namespace migration26 {
enum class Result {Existing,Migrated,Fresh,Interrupted,Invalid,IO};
inline bool directory(const char* p){struct stat s{};return !stat(p,&s)&&(s.st_mode&S_IFDIR);}
inline bool makeDirectory(const char* p){
    if(directory(p))return true;
#ifdef _WIN32
    return _mkdir(p)==0;
#else
    return mkdir(p,0755)==0;
#endif
}
struct Legacy {
    FILE* file=nullptr;~Legacy(){if(file)fclose(file);}
    bool read(uint32_t off,void* p,size_t n){return file&&!fseek(file,off,SEEK_SET)&&fread(p,1,n,file)==n;}
    bool write(uint32_t,const void*,size_t){return false;}bool sync(){return false;}
    uint64_t size(){if(!file||fseek(file,0,SEEK_END))return 0;long n=ftell(file);return n<0?0:uint64_t(n);}
};
template<class Yield>
Result initialize(const char* base,uint32_t capacity,const char* owner,Yield yield,uint8_t* buffers,size_t chunk){
    char source[320],pending[320],active[320];
    if(snprintf(source,sizeof(source),"%s/queue.bin",base)>=int(sizeof(source))||snprintf(pending,sizeof(pending),"%s/journal26.pending",base)>=int(sizeof(pending))||snprintf(active,sizeof(active),"%s/journal26",base)>=int(sizeof(active)))return Result::Invalid;
    if(directory(active))return Result::Existing;
    struct stat s{};if(!stat(active,&s))return Result::Invalid;
    Legacy old;old.file=fopen(source,"rb");bool copy=old.file!=nullptr;
    if(!copy&&errno!=ENOENT)return Result::IO;
    // Unknown staging data without its immutable source is evidence, not an
    // empty queue. Preserve it for review instead of initialising over it.
    if(!copy&&directory(pending))return Result::Invalid;
    lift::net::Journal<Legacy> original(old,capacity,owner);
    if(copy&&!original.open(false)){
        // Preserve the established rule: only a valid empty queue may be
        // reassigned to a different configured device identity.
        lift::net::Header a{},b{};bool av=old.read(0,&a,sizeof(a))&&a.valid(capacity,a.device),bv=old.read(512,&b,sizeof(b))&&b.valid(capacity,b.device);
        const auto& latest=av&&(!bv||a.generation>=b.generation)?a:b;
        if(!(av||bv)||latest.count)return Result::Invalid;copy=false;
    }
    if(!buffers||!chunk||!makeDirectory(pending))return Result::IO;
    {
        paged26::IO target(pending,capacity);if(!target.open(true,true))return Result::IO;
        lift::net::Journal<paged26::IO> check(target,capacity,owner);
        if(copy){
            uint32_t length=1024+capacity*1024;
            for(uint32_t at=0;at<length;){
                if(!yield())return Result::Interrupted;
                size_t n=std::min(chunk,size_t(length-at));if(!old.read(at,buffers,n)||!target.write(at,buffers,n))return Result::IO;at+=n;
            }
            if(!target.sync())return Result::IO;
            // Compare every byte, including both headers and unused slots.
            for(uint32_t at=0;at<length;){
                if(!yield())return Result::Interrupted;
                size_t n=std::min(chunk,size_t(length-at));if(!old.read(at,buffers,n)||!target.read(at,buffers+chunk,n)||memcmp(buffers,buffers+chunk,n))return Result::IO;at+=n;
            }
            if(!check.open(false)||check.count()!=original.count())return Result::Invalid;
            lift::net::Message m;
            for(uint32_t i=0;i<check.count();i++){if(!yield())return Result::Interrupted;if(!check.peekAt(i,m))return Result::Invalid;}
        }else if(!check.open(true))return Result::IO;
        if(!target.sync()||!target.close())return Result::IO;
    }
    if(!yield())return Result::Interrupted;
    if(rename(pending,active))return Result::IO;
    return copy?Result::Migrated:Result::Fresh;
}
}
