/* Copyright (c) 2026 Joerg Harzmann. Low-priority authenticated HTTPS control; never carries voice. */
#include "native_runtime103.h"
#include "esp_http_client.h"
#include "esp_crt_bundle.h"
#include "esp_console.h"
#include "esp_heap_caps.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/idf_additions.h"
#include <stdio.h>
#include <string.h>
#include <strings.h>
#include "cJSON.h"

static TaskHandle_t control_task;
static uint32_t successes, errors, probes, max_request_us, last_status, healthy, initialized;
#define LOAD(x) __atomic_load_n(&(x), __ATOMIC_RELAXED)
#define STORE(x,v) __atomic_store_n(&(x),(v),__ATOMIC_RELAXED)
#define ADD(x) __atomic_fetch_add(&(x),1,__ATOMIC_RELAXED)
typedef struct { char body[256]; size_t used; int overflow, json; } response_t;

static esp_err_t received(esp_http_client_event_t *event)
{
    response_t *r = event->user_data;
    if (event->event_id == HTTP_EVENT_ON_HEADER && event->header_key && event->header_value &&
        !strcasecmp(event->header_key,"Content-Type") && !strncasecmp(event->header_value,"application/json",16) &&
        (event->header_value[16]==0 || event->header_value[16]==';')) r->json=1;
    if (event->event_id == HTTP_EVENT_ON_DATA && event->data_len > 0) {
        if (r->used + event->data_len >= sizeof(r->body)) r->overflow = 1;
        else { memcpy(r->body + r->used, event->data, event->data_len); r->used += event->data_len; r->body[r->used] = 0; }
    }
    return ESP_OK;
}

static void control(void *unused)
{
    (void)unused;
    esp_http_client_handle_t client = NULL;
    char user[32] = {0}, password[48] = {0};
    response_t response;
    uint64_t next_probe = 0;
    for (;;) {
        char nonce[33] = {0};
        int active = elena_native103_control_snapshot(nonce);
        uint64_t now = esp_timer_get_time();
        int probe = !active && elena_native103_control_can_warm() && now >= next_probe;
        if (!active && !probe) { vTaskDelay(pdMS_TO_TICKS(100)); continue; }
        if (!client) {
            if (!elena_native103_control_credentials(user, sizeof(user), password, sizeof(password))) {
                vTaskDelay(pdMS_TO_TICKS(250)); continue;
            }
            esp_http_client_config_t config = {
                .url = "https://elena.fleeton.info/native103/state",
                .username = user, .password = password, .auth_type = HTTP_AUTH_TYPE_BASIC,
                .crt_bundle_attach = esp_crt_bundle_attach,
                .timeout_ms = 1500, .disable_auto_redirect = true,
                .event_handler = received, .user_data = &response,
                .buffer_size = 512, .buffer_size_tx = 512,
                .keep_alive_enable = true,
            };
            client = esp_http_client_init(&config);
            if (!client) { ADD(errors); vTaskDelay(pdMS_TO_TICKS(500)); continue; }
            esp_http_client_set_method(client, HTTP_METHOD_POST);
            esp_http_client_set_header(client, "Content-Type", "application/json");
        }
        char body[80];
        if (active) snprintf(body, sizeof(body), "{\"session\":\"%s\"}", nonce);
        else strcpy(body, "{\"probe\":true}");
        memset(&response, 0, sizeof(response));
        esp_http_client_set_post_field(client, body, strlen(body));
        uint64_t at = esp_timer_get_time();
        esp_err_t ret = esp_http_client_perform(client);
        uint32_t elapsed = (uint32_t)(esp_timer_get_time() - at);
        if (elapsed > LOAD(max_request_us)) STORE(max_request_us, elapsed);
        int status = ret == ESP_OK ? esp_http_client_get_status_code(client) : 0;
        STORE(last_status, status);
        int valid_probe=0;
        if (!active && response.json && !response.overflow) {
            cJSON *j=cJSON_ParseWithLength(response.body,response.used);
            valid_probe=cJSON_IsTrue(cJSON_GetObjectItemCaseSensitive(j,"ready"));cJSON_Delete(j);
        }
        if (ret == ESP_OK && status == 200 && response.json && response.used && !response.overflow && (active || valid_probe)) {
            STORE(healthy, 1);
            if (active) { elena_native103_update(108, 1, response.body, response.used, "application/json", 0); ADD(successes); }
            else ADD(probes);
        } else {
            ADD(errors); STORE(healthy, 0);
            esp_http_client_cleanup(client); client = NULL;
            memset(user, 0, sizeof(user)); memset(password, 0, sizeof(password));
        }
        next_probe = esp_timer_get_time() + 10000000;
        vTaskDelay(pdMS_TO_TICKS(active ? 500 : 100));
    }
}

static int report(int argc, char **argv)
{
    (void)argc; (void)argv;
    /* Stack scanning and USB output stay outside the call-policy mutex. */
    unsigned stack = control_task ? (unsigned)uxTaskGetStackHighWaterMark(control_task) : 0;
    printf("CONTROL103 {\"initialized\":%d,\"healthy\":%lu,\"state_responses\":%lu,\"errors\":%lu,\"probes\":%lu,\"last_http_status\":%lu,\"max_request_us\":%lu,\"stack_watermark\":%u}\n",
        (int)LOAD(initialized), (unsigned long)LOAD(healthy), (unsigned long)LOAD(successes),
        (unsigned long)LOAD(errors), (unsigned long)LOAD(probes), (unsigned long)LOAD(last_status),
        (unsigned long)LOAD(max_request_us), stack);
    return 0;
}

void elena_native103_https_init(void)
{
    const esp_console_cmd_t cmd = {.command="controlstats", .help="Authenticated HTTPS state transport; no media", .func=report};
    ESP_ERROR_CHECK(esp_console_cmd_register(&cmd));
    /* Already-supported IDF external stacks; control has no DMA/ISR or flash-writing path. */
    BaseType_t created=xTaskCreatePinnedToCoreWithCaps(control, "elena_control", 8192, NULL, 3,
        &control_task, 0, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    ESP_ERROR_CHECK(created == pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
    STORE(initialized,1);
}

int elena_native103_control_initialized(void) { return LOAD(initialized)!=0; }

int elena_native103_control_healthy(void) { return LOAD(healthy)!=0; }
