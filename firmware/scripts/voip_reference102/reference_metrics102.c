/* Copyright (c) 2026 Joerg Harzmann. Bounded observation outside the media payload. */
#include <stdint.h>
#include <stdio.h>
#include "esp_console.h"
#include "esp_err.h"
#include "esp_heap_caps.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "reference_metrics102.h"

static uint32_t tx_frames, tx_empty, tx_bytes, rx_callbacks, rx_bytes, rx_rejected;
static uint32_t rx_non160, rx_last_us, rx_max_gap_us, calls, alloc_failures;
#define LOAD(x) __atomic_load_n(&(x), __ATOMIC_RELAXED)
#define ADD(x, n) __atomic_fetch_add(&(x), (n), __ATOMIC_RELAXED)
#define STORE(x, n) __atomic_store_n(&(x), (n), __ATOMIC_RELAXED)

void elena_ref102_new_call(void)
{
    ADD(calls, 1);
    STORE(rx_last_us, 0);
    STORE(rx_max_gap_us, 0);
}

void elena_ref102_tx(unsigned bytes)
{
    if (bytes) {
        ADD(tx_frames, 1);
        ADD(tx_bytes, bytes);
    } else {
        ADD(tx_empty, 1);
    }
}

void elena_ref102_rx(unsigned bytes, int accepted)
{
    ADD(rx_callbacks, 1);
    ADD(rx_bytes, bytes);
    if (!accepted) ADD(rx_rejected, 1);
    if (bytes != 160) ADD(rx_non160, 1);
    uint32_t now = (uint32_t)esp_timer_get_time();
    uint32_t previous = __atomic_exchange_n(&rx_last_us, now, __ATOMIC_RELAXED);
    if (previous) {
        uint32_t delta = now - previous;
        uint32_t maximum = LOAD(rx_max_gap_us);
        while (delta > maximum && !__atomic_compare_exchange_n(&rx_max_gap_us, &maximum, delta,
                0, __ATOMIC_RELAXED, __ATOMIC_RELAXED)) {}
    }
}

static void allocation_failed(size_t size, uint32_t caps, const char *function)
{
    (void)size; (void)caps; (void)function;
    ADD(alloc_failures, 1); /* Never allocate, print or block from this callback. */
}

static int report(int argc, char **argv)
{
    (void)argc; (void)argv;
    wifi_ap_record_t ap = {0};
    int wifi_ok = esp_wifi_sta_get_ap_info(&ap) == ESP_OK;
    wifi_ps_type_t ps = WIFI_PS_NONE;
    int ps_ok = esp_wifi_get_ps(&ps) == ESP_OK;
    printf("REF102 {\"uptime_us\":%lld,\"calls\":%lu,\"tx_frames\":%lu,"
           "\"tx_empty_pulls\":%lu,\"tx_bytes\":%lu,\"rx_callbacks\":%lu,"
           "\"rx_bytes\":%lu,\"rx_rejected\":%lu,\"rx_non160\":%lu,"
           "\"rx_callback_max_gap_us\":%lu,\"allocation_failures\":%lu,"
           "\"internal_free\":%u,\"internal_min\":%u,\"internal_largest\":%u,"
           "\"psram_free\":%u,\"dma_free\":%u,\"tasks\":%u,\"wifi\":%d,"
           "\"rssi\":%d,\"channel\":%u,\"wifi_ps\":%d}\n",
           (long long)esp_timer_get_time(), (unsigned long)LOAD(calls),
           (unsigned long)LOAD(tx_frames), (unsigned long)LOAD(tx_empty), (unsigned long)LOAD(tx_bytes),
           (unsigned long)LOAD(rx_callbacks), (unsigned long)LOAD(rx_bytes),
           (unsigned long)LOAD(rx_rejected), (unsigned long)LOAD(rx_non160),
           (unsigned long)LOAD(rx_max_gap_us), (unsigned long)LOAD(alloc_failures),
           (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT),
           (unsigned)heap_caps_get_minimum_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT),
           (unsigned)heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT),
           (unsigned)heap_caps_get_free_size(MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT),
           (unsigned)heap_caps_get_free_size(MALLOC_CAP_DMA), (unsigned)uxTaskGetNumberOfTasks(),
           wifi_ok, wifi_ok ? ap.rssi : 0, wifi_ok ? ap.primary : 0, ps_ok ? (int)ps : -1);
    return 0;
}

void elena_ref102_register_metrics(void)
{
    ESP_ERROR_CHECK(heap_caps_register_failed_alloc_callback(allocation_failed));
    const esp_console_cmd_t command = {
        .command = "refstats", .help = "ELENA reference counters and memory; no RTP or playout-gap inference",
        .func = report,
    };
    ESP_ERROR_CHECK(esp_console_cmd_register(&command));
}
