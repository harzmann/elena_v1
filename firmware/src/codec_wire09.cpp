#ifdef LAB_DUPLEX_V09
#include <Wire.h>
#include <esp_err.h>
// Caller holds board08::Lock. Use the same IDF5 I2C driver as Arduino Wire.
extern "C" esp_err_t es8311_bus_write(uint16_t a,uint8_t r,uint8_t v){
    Wire.beginTransmission(a);Wire.write(r);Wire.write(v);
    return Wire.endTransmission()==0?ESP_OK:ESP_FAIL;
}
extern "C" esp_err_t es8311_bus_read(uint16_t a,uint8_t r,uint8_t* v){
    Wire.beginTransmission(a);Wire.write(r);
    if(Wire.endTransmission(false)||Wire.requestFrom(a,uint8_t(1))!=1)return ESP_FAIL;
    *v=Wire.read();return ESP_OK;
}
#endif
