# W5500 SDK 5.5.5 completion correction

Original Espressif ESP-IDF 5.5.5 Ethernet W5500 MAC source and register definitions.
Original SPDX/copyright notices and Apache-2.0 license retained in this directory.

ELENA changes, Copyright (c) 2026 Joerg Harzmann:
- Separate constructor selected only by the explicit fix109 build target.
- Read SEND_OK before rejecting an elapsed confirmation deadline.
- Retire a previous uncertain SEND before queuing another frame; retain real PHY/SPI errors.
- Reset pending state when the MAC socket is reopened and clear stale completion bits.
- Bounded policy shared with boot self-tests, explicit test-delay hook and diagnostic outcome hook.
- Original RX path, SPI configuration, PHY driver, packet data and timing budgets retained.
