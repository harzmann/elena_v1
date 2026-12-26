/* Copyright (c) 2026 Joerg Harzmann. C ABI boundary for Espressif service headers using C11 _Atomic. */
#include "esp_sip_service.h"
#include "esp_sip_service_ops.h"
#include "native_runtime103.h"
#include <stdio.h>
#include "esp_wifi.h"
void elena_native103_event(const void *opaque)
{
    const adf_event_t *event = opaque;
    if (!event) return;
    /* Operator permission is exclusively supplied by authenticated HTTPS.
       Do not depend on the protocol library's incomplete MESSAGE body delivery. */
    if (event->event_id == ESP_SIP_SERVICE_EVENT_MESSAGE) return;
    if (event->event_id == ESP_SIP_SERVICE_EVENT_REGISTERED && esp_wifi_set_ps(WIFI_PS_NONE) != ESP_OK) {
        elena_native103_update(ESP_SIP_SERVICE_EVENT_UNREGISTERED, 0, NULL, 0, NULL, 1); return;
    }
    int secure = 0;
    const char *body = NULL, *type = NULL;
    size_t bytes = 0;
    int truncated = 1;
    if (event->event_id == ESP_SIP_SERVICE_EVENT_CALL_ANSWERED && event->payload &&
            event->payload_len >= sizeof(esp_sip_service_call_payload_t)) {
        secure = ((const esp_sip_service_call_payload_t *)event->payload)->srtp_active;
    }
    if (event->event_id == ESP_SIP_SERVICE_EVENT_MESSAGE && event->payload &&
            event->payload_len >= sizeof(esp_sip_service_message_payload_t)) {
        const esp_sip_service_message_payload_t *message = event->payload;
        if (message->body_len > 0 && message->body_len < sizeof(message->body)) {
            body = message->body; bytes = message->body_len; type = message->content_type;
            truncated = message->body_truncated;
        }
    }
    elena_native103_update(event->event_id, secure, body, bytes, type, truncated);
}
int elena_native103_call(void *sip, const char *peer, const char *nonce)
{
    char header[80];
    snprintf(header, sizeof(header), "X-ELENA-Session: %s", nonce);
    esp_err_t ret = esp_sip_service_set_private_header(sip, header);
    return ret == ESP_OK ? esp_sip_service_call(sip, peer) : ret;
}
int elena_native103_bye(void *sip) { return esp_sip_service_bye(sip); }

/* Keep the synchronous AEC worker above UI work, on the audio core, with the
 * same conservative stack reserve as the measured duplex backend. */
#include "esp_service_scheduler.h"
#include "esp_audio_capture_scheduler.h"
#include <string.h>
static esp_err_t scheduler103(const esp_service_thread_request_t *request,
                              esp_service_thread_cfg_t *cfg, void *ctx)
{
    (void)ctx;
    if (ESP_SERVICE_SCHEDULER_SERVICE_NAME_IS(request, "sip_capture") &&
            ESP_SERVICE_SCHEDULER_THREAD_NAME_IS(request, ESP_AUDIO_CAPTURE_TASK_AUD_SRC)) {
        cfg->stack_size = 12288; cfg->priority = 15; cfg->core_id = 1; cfg->is_ext = false;
        return ESP_OK;
    }
    return ESP_ERR_NOT_FOUND;
}
int elena_native103_audio_scheduler(void) { return esp_service_scheduler_set_cb(scheduler103, NULL); }
