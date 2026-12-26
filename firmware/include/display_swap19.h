#pragma once
#include <stdint.h>
namespace display19 {
// ELENA: framebuffer ownership stays with the RGB driver until its release
// callback has advanced beyond the event observed AFTER publishing a frame.
struct Swap {
    uint8_t drawIndex=1;bool pending=false;uint32_t after=0;
    bool submit(uint32_t completed){if(pending)return false;after=completed;pending=true;return true;}
    bool acquire(uint32_t completed){
        if(pending){if(completed==after)return false;drawIndex^=1;pending=false;}
        return true;
    }
};
}
