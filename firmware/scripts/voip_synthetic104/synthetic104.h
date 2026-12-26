// Copyright (c) 2026 Joerg Harzmann. Synthetic network-test profile; never a usable emergency intercom.
#pragma once
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
void elena_synthetic104_init(void);
int elena_synthetic104_ready(void);
void elena_synthetic104_call_begin(void);
int elena_synthetic104_fill(uint8_t *data,int capacity);
void elena_synthetic104_receive(const uint8_t *data,size_t bytes);
void elena_synthetic104_report(void);
void elena_synthetic104_udp_report(void);
void elena_synthetic104_wifi_init(void);
#ifdef __cplusplus
}
#endif
