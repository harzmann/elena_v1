// Copyright (c) 2026 Joerg Harzmann. Bounded W5500 completion policy; shared by driver and fault tests.
#pragma once
#include <stdint.h>
typedef struct {
    void *context;
    int (*phy)(void *,uint8_t *);
    int (*irq)(void *,uint8_t *);
    int (*clear)(void *);
    int64_t (*now)(void *);
    void (*pause)(void *);
} elena_tx109_ops;
typedef struct {int result;uint32_t reason,elapsed;uint8_t status;} elena_tx109_result;
enum {ELENA_TX109_ACK=0,ELENA_TX109_TIMEOUT=1,ELENA_TX109_PHY=2,ELENA_TX109_READ=3,ELENA_TX109_CLEAR=4};
static inline elena_tx109_result elena_tx109_wait(const elena_tx109_ops *ops,uint32_t budget) {
    elena_tx109_result out={0,0,0,0};uint8_t phy=0;
    int64_t start=ops->now(ops->context);
    if(ops->pause)ops->pause(ops->context);
    for(;;){
        out.result=ops->phy(ops->context,&phy);
        if(out.result){out.reason=ELENA_TX109_READ;return out;}
        if((phy&0x81)!=0x81){out.result=-1;out.reason=ELENA_TX109_PHY;return out;}
        out.result=ops->irq(ops->context,&out.status);
        if(out.result){out.reason=ELENA_TX109_READ;return out;}
        out.elapsed=(uint32_t)(ops->now(ops->context)-start);
        // A latched completion remains valid after task preemption. Never turn it
        // into a failure solely because the observer ran after the deadline.
        if(out.status&0x10){
            out.result=ops->clear(ops->context);
            out.reason=out.result?ELENA_TX109_CLEAR:ELENA_TX109_ACK;return out;
        }
        if(out.elapsed>budget){out.result=-1;out.reason=ELENA_TX109_TIMEOUT;return out;}
    }
}
