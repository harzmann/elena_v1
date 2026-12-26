#pragma once
#include <Arduino_GFX_Library.h>
#include <esp_lcd_panel_rgb.h>
#include <esp_lcd_panel_ops.h>
#include <atomic>
#include "display_swap19.h"

namespace display19 {
// ELENA/Waveshare 4.3B: render directly into the unused driver framebuffer.
// The ISR only signals ownership release. No draw, heap or I/O work in ISR.
struct Completion {volatile uint32_t count=0;SemaphoreHandle_t signal=nullptr;};
inline DRAM_ATTR Completion completion;
inline std::atomic<uint32_t> swaps{0},timeouts{0},errors{0};
inline std::atomic<uint32_t> pixelClock{16000000};
inline bool IRAM_ATTR frameComplete(esp_lcd_panel_handle_t,const esp_lcd_rgb_panel_event_data_t*,void* context){
    auto* c=static_cast<Completion*>(context);c->count=c->count+1;
    BaseType_t woken=pdFALSE;xSemaphoreGiveFromISR(c->signal,&woken);return woken==pdTRUE;
}
class CentralCanvas final:public Arduino_Canvas {
    esp_lcd_panel_handle_t panel=nullptr;uint16_t* buffers[2]={};Swap ownership;bool failed=false;
    bool initialise(){
        completion.count=0;completion.signal=xSemaphoreCreateBinary();if(!completion.signal)return false;
        esp_lcd_rgb_panel_config_t p={};p.clk_src=LCD_CLK_SRC_DEFAULT;
        p.timings.pclk_hz=16000000;p.timings.h_res=800;p.timings.v_res=480;
        p.timings.hsync_front_porch=8;p.timings.hsync_pulse_width=4;p.timings.hsync_back_porch=8;
        p.timings.vsync_front_porch=16;p.timings.vsync_pulse_width=4;p.timings.vsync_back_porch=16;
        p.timings.flags.hsync_idle_low=1;p.timings.flags.vsync_idle_low=1;p.timings.flags.pclk_active_neg=1;
        p.data_width=16;p.bits_per_pixel=16;p.num_fbs=2;p.bounce_buffer_size_px=800*10;
        p.sram_trans_align=8;p.psram_trans_align=64;p.dma_burst_size=64;
        p.hsync_gpio_num=46;p.vsync_gpio_num=3;p.de_gpio_num=5;p.pclk_gpio_num=7;p.disp_gpio_num=-1;
        const int pins[]={14,38,18,17,10,39,0,45,48,47,21,1,2,42,41,40};
        for(unsigned i=0;i<16;i++)p.data_gpio_nums[i]=pins[i];
        p.flags.fb_in_psram=1;p.flags.double_fb=1;p.flags.disp_active_low=1;
        if(esp_lcd_new_rgb_panel(&p,&panel)!=ESP_OK)return false;
        void* first=nullptr;void* second=nullptr;
        if(esp_lcd_rgb_panel_get_frame_buffer(panel,2,&first,&second)!=ESP_OK)return false;
        buffers[0]=static_cast<uint16_t*>(first);buffers[1]=static_cast<uint16_t*>(second);
        esp_lcd_rgb_panel_event_callbacks_t callbacks={};callbacks.on_frame_buf_complete=frameComplete;
        if(esp_lcd_rgb_panel_register_event_callbacks(panel,&callbacks,&completion)!=ESP_OK)return false;
        if(esp_lcd_panel_reset(panel)!=ESP_OK||esp_lcd_panel_init(panel)!=ESP_OK)return false;
        _framebuffer=buffers[ownership.drawIndex];return Arduino_Canvas::begin(GFX_SKIP_OUTPUT_BEGIN);
    }
public:
    CentralCanvas():Arduino_Canvas(800,480,nullptr){}
    ~CentralCanvas(){_framebuffer=nullptr;if(panel)esp_lcd_panel_del(panel);if(completion.signal){vSemaphoreDelete(completion.signal);completion.signal=nullptr;}}
    bool begin(int32_t=GFX_NOT_DEFINED)override{bool ok=initialise();if(!ok){failed=true;errors.fetch_add(1);_framebuffer=nullptr;}return ok;}
    bool prepare(){
        if(failed)return false;
        bool pending=ownership.pending;if(!ownership.acquire(completion.count))return false;
        if(pending)swaps.fetch_add(1);
        _framebuffer=buffers[ownership.drawIndex];return true;
    }
    void flush(bool=false)override{
        if(failed||ownership.pending||!_framebuffer)return;
        if(esp_lcd_panel_draw_bitmap(panel,0,0,800,480,_framebuffer)!=ESP_OK){failed=true;errors.fetch_add(1);_framebuffer=nullptr;return;}
        // A callback which raced before this API returned cannot release the
        // old buffer for us. Wait for a later driver completion, not a timer.
        ownership.submit(completion.count);_framebuffer=nullptr;
        uint32_t started=millis();
        while(!prepare()){
            if(millis()-started>=160){timeouts.fetch_add(1);return;}
            xSemaphoreTake(completion.signal,pdMS_TO_TICKS(40));
        }
    }
    bool healthy()const{return !failed;}
    bool setPixelClock(uint32_t hz){
        if(failed||!panel||hz<8000000||hz>16000000)return false;
        if(esp_lcd_rgb_panel_set_pclk(panel,hz)!=ESP_OK){errors.fetch_add(1);return false;}
        pixelClock.store(hz);return true;
    }
};
}
