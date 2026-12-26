#pragma once
#include <stdint.h>
// Copyright (c) 2026 Joerg Harzmann. A full-duplex receive reserve may drain during a packet pause.
namespace playback94 {
inline bool demanded(bool active,bool talking,bool full,uint32_t controlAge,uint32_t audioAge){
    return active&&talking&&controlAge<2500&&(full||audioAge<300);
}
}
