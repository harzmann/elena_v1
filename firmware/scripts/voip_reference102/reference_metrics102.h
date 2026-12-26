/* Copyright (c) 2026 Joerg Harzmann. Reference media-boundary counters, not RTP loss estimates. */
#pragma once
#ifdef __cplusplus
extern "C" {
#endif
void elena_ref102_new_call(void);
void elena_ref102_tx(unsigned bytes);
void elena_ref102_rx(unsigned bytes, int accepted);
void elena_ref102_register_metrics(void);
#ifdef __cplusplus
}
#endif
