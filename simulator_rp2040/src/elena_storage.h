#pragma once
#include "elena_config.h"
#include "elena_journal.h"
// Core 0 only: bounded queues. Core 1 alone owns FatFs until USB handover.
void elena_storage_prepare();
unsigned elena_storage_config(lift::net::Config&out); // 0 pending, 1 absent, 2 valid, 3 invalid
bool elena_storage_enqueue(const lift::net::Message&message);
bool elena_storage_head(lift::net::Message&message);
bool elena_storage_ack(const char*event);
bool elena_storage_note(const char*text);
uint32_t elena_storage_count();
uint32_t elena_storage_lost();
unsigned elena_storage_error(); // 1 unavailable, 2 full, 3 damaged/wrong device, 4 I/O
// Core 1 only:
void elena_storage_mount(bool available=true);
void elena_storage_poll();
void elena_storage_unmount();
