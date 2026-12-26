/* Copyright (c) 2026 Joerg Harzmann. Shared ES8311 hardware-reference AEC source. */
#pragma once
#include "esp_capture_audio_src_if.h"
#ifdef __cplusplus
extern "C" {
#endif
esp_capture_audio_src_if_t *elena_aec103_create(void *codec);
void elena_aec103_destroy(esp_capture_audio_src_if_t *source);
int elena_aec103_ready(void);
void elena_aec103_report(void);
#ifdef __cplusplus
}
#endif
