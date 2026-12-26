#include "display_swap19.h"
#include <cassert>
#include <cstdio>
int main(){
    display19::Swap ownership;unsigned front=0,events=23;int checks=0;
    auto verify=[&](bool ok){assert(ok);checks++;};
    // Independent driver simulation: rendering must never touch its front.
    for(unsigned frame=1;frame<=1000;frame++){
        verify(ownership.acquire(events));verify(ownership.drawIndex!=front);
        unsigned submitted=ownership.drawIndex;
        // Sometimes the driver has already consumed this frame by the time
        // draw_bitmap returns. Capture that later event as the wait baseline.
        if(frame%7==0){front=submitted;events++;}
        verify(ownership.submit(events));
        for(int stalled=0;stalled<4;stalled++)verify(!ownership.acquire(events));
        verify(!ownership.submit(events)); // do not reuse a pending buffer
        front=submitted;events++;verify(ownership.acquire(events));
        verify(ownership.drawIndex!=front);
    }
    display19::Swap wrap;verify(wrap.submit(UINT32_MAX));verify(!wrap.acquire(UINT32_MAX));verify(wrap.acquire(0));verify(wrap.drawIndex==0);
    printf("{\"success\":true,\"checks\":%d,\"simulated_frames\":1000}\n",checks);
}
