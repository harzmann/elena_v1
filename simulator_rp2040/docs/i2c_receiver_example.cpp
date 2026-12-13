// Pico SDK receiver integration example, for the LATER data logger firmware.
// Dedicated master I2C bus, 3.3 V, 100 kHz. Not part of simulator executable.
#include "hardware/i2c.h"
#include <stdint.h>
#include <string.h>
bool read_simulator(i2c_inst_t* bus,uint8_t out[32]) {
    uint8_t reg=0,b[32];
    if(i2c_write_timeout_us(bus,0x42,&reg,1,true,5000)!=1)return false;
    if(i2c_read_timeout_us(bus,0x42,b,32,false,10000)!=32)return false;
    if(b[0]!=0xa5||b[1]!=1||b[2]!=32)return false;
    uint8_t crc=0;
    for(int k=0;k<31;k++){crc^=b[k];for(int j=0;j<8;j++)crc=(crc&128)?uint8_t((crc<<1)^7):uint8_t(crc<<1);}
    if(crc!=b[31])return false;
    memcpy(out,b,32);return true;
}
// Poll at 10 Hz; on bus/CRC errors keep the old sample marked stale, not current.
// Uptime bytes 6..9 must advance while paused too. Mark offline after 3s unchanged
// uptime or failed reads, and log reconnect/uptime rollback as a new session.
// int16_t velocity = int16_t(uint16_t(out[22]) | uint16_t(out[23])<<8);
// floor == 0xff means between landings; 0=ground floor, 1..4=upper floors.

// Byte 30 bit 6: simulation stopped / awaiting START. Log its transitions as run boundaries.
