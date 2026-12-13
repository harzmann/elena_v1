#ifdef AEC_SELFTEST
#include <Arduino.h>
#include <math.h>
#include <mbedtls/md.h>
#include "aec_backend09.h"
static aec09::Backend backend;
void setup(){
    Serial.begin(115200);delay(50);
    Serial.println("AEC_SELFTEST_BEGIN");
    if(!backend.begin()){Serial.println("AEC_SELFTEST_INIT_FAILED");return;}
    uint8_t mac[32];uint8_t key[20];memset(key,0x0b,20);
    const uint8_t expected[32]={0xb0,0x34,0x4c,0x61,0xd8,0xdb,0x38,0x53,0x5c,0xa8,0xaf,0xce,0xaf,0x0b,0xf1,0x2b,0x88,0x1d,0xc2,0x00,0xc9,0x83,0x3d,0xa7,0x26,0xe9,0x37,0x6c,0x2e,0x32,0xcf,0xf7};
    bool hmacOK=mbedtls_md_hmac(mbedtls_md_info_from_type(MBEDTLS_MD_SHA256),key,20,(const uint8_t*)"Hi There",8,mac)==0&&!memcmp(mac,expected,32);
    int16_t delayed[64]={};unsigned at=0;uint32_t random=42;double input=0,output=0,near=0;uint64_t total=0;
    for(unsigned frame=0;frame<500;frame++){
        for(int i=0;i<backend.size;i++){
            random=random*1664525u+1013904223u;
            int16_t far=int16_t(random>>16)/3;
            backend.ref[i]=frame<400?far:0;
            backend.mic[i]=frame<400?delayed[at]/2:int16_t(2000*sin(2*3.141592653589793*733*total/16000));
            delayed[at]=backend.ref[i];at=(at+1)&63;total++;
        }
        backend.process();
        if(frame>=300&&frame<400)for(int i=0;i<backend.size;i++){input+=double(backend.mic[i])*backend.mic[i];output+=double(backend.out[i])*backend.out[i];}
        if(frame>=450)for(int i=0;i<backend.size;i++)near+=double(backend.out[i])*backend.out[i];
        if(frame%50==0){Serial.printf("AEC_PROGRESS %u\n",frame);delay(1);}
    }
    double erle=10*log10((input+1)/(output+1));double rms=sqrt(near/(50*backend.size));
    Serial.printf("AEC_RESULT {\"chunk\":%d,\"frames\":500,\"erle_db\":%.3f,\"near_rms\":%.3f,\"hmac_rfc4231\":%s,\"numeric_pass\":%s}\n",backend.size,erle,rms,hmacOK?"true":"false",hmacOK&&isfinite(erle)&&erle>3&&rms>50?"true":"false");
}
void loop(){delay(1000);}
#endif
