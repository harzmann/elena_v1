#pragma once
// Copyright (c) 2026 Joerg Harzmann. Temporary cloud-only bench selection, reset on boot.
#include <atomic>
#include <cstdint>

namespace priority36 {
inline constexpr bool valid(int value){return value==0||value==160||value==192;}
class Selection {
    std::atomic<int> desired_{160}; // CS5/AC_VI: repeated CS6 controls stalled the measured cloud path.
    std::atomic<uint32_t> generation_{0};
public:
    int value() const{return desired_.load();}
    uint32_t generation() const{return generation_.load();}
    // Publish the value before the generation. The TLS owner reconnects rather
    // than allowing another task to touch its descriptor or TLS context.
    bool select(int value){
        if(!valid(value))return false;
        if(desired_.exchange(value)!=value)generation_.fetch_add(1);
        return true;
    }
};
}
