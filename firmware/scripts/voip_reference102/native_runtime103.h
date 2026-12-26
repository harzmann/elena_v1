/* Copyright (c) 2026 Joerg Harzmann. Native SIP application boundary; callbacks never perform HTTP or UI work. */
#pragma once
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
void elena_native103_init(void);
void elena_native103_observer_init(void);
void elena_native103_observer_active(int enabled);
int elena_native103_observer_bind(void *player);
void elena_native103_provision_init(void);
void elena_native103_recovery_tick(uint32_t now);
int elena_native103_can_configure(void);
int elena_native103_can_recover(void);
unsigned elena_native103_connection_state(void);
int elena_native103_persist_alarm(int active);
int elena_native103_audio_scheduler(void);
void elena_native103_https_init(void);
int elena_native103_control_initialized(void);
int elena_native103_control_healthy(void);
int elena_native103_control_snapshot(char nonce[33]);
int elena_native103_control_can_warm(void);
int elena_native103_control_credentials(char *user, size_t user_size, char *password, size_t password_size);
void elena_native103_update(unsigned event, int secure, const char *body, size_t bytes, const char *content_type, int truncated);
int elena_native103_call(void *sip, const char *peer, const char *nonce);
int elena_native103_bye(void *sip);
void elena_native103_bind(void *sip);
void elena_native103_event(const void *event);
void elena_native103_tx(uint8_t *data,size_t bytes);
void elena_native103_rx(uint8_t *data,size_t bytes);
int elena_native103_request(unsigned type);
#ifdef __cplusplus
}
#endif
