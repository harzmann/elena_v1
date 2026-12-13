#pragma once
#include <stdint.h>
struct i2c_inst_t{};
inline i2c_inst_t fake_bus;
inline i2c_inst_t* i2c1=&fake_bus;
inline uint8_t fake_regs[256]{};
inline unsigned fake_reg=0;
inline bool fake_present=true;
inline void i2c_init(i2c_inst_t*,int){}
inline int i2c_write_timeout_us(i2c_inst_t*,int,const uint8_t*b,int n,bool,unsigned){if(!fake_present)return -1;fake_reg=b[0];for(int i=1;i<n;i++)fake_regs[fake_reg++]=b[i];return n;}
inline int i2c_read_timeout_us(i2c_inst_t*,int,uint8_t*b,int n,bool,unsigned){if(!fake_present)return -1;for(int i=0;i<n;i++)b[i]=fake_regs[fake_reg++];return n;}
