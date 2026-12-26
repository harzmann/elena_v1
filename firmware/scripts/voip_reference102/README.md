# Waveshare ESP32-S3: Espressif SIP reference 102

Copyright (c) 2026 Joerg Harzmann.

This is a **laboratory reference**, not a replacement for the complete ELENA emergency application. The experimental integration includes the preserved in-band P100 state machine, a one-second touch alarm input, USB operation, ESP-SR full-duplex AEC and call-bound operator permission. Pi Web management and native incoming callback integration are not yet accepted. Do not equate SIP registration or a voice call with successful emergency operation.

## Sources and adaptation

The official `adf_examples` SIP CLI 0.2.8~2 is copied from its SHA256-pinned archive, with `esp_board_manager` 0.7.0 and `esp_sip_service` 0.5.0. Original archives, licenses and copyright headers are preserved. `sources.json` fixes the original downloads; `dependency-pins.json` fixes registry component versions and hashes. The protocol core is `esp_media_protocols` 1.0.3. Vendor licenses restrict relevant components to Espressif products.

The custom board profile targets only the Waveshare ESP32-S3-Touch-AMOLED-1.32 with 8 MB flash and 8 MB OPI PSRAM. It uses ES8311, shared duplex I2S0, codec power GPIO16 and amplifier GPIO46. I2C SDA/SCL are 47/48; I2S MCLK/BCLK/WS/DOUT/DIN are 38/39/41/42/40. The codec's 7-bit I2C address is 0x18; Board Manager expects its 8-bit form 0x30. There are no display, camera, SD or RTC initialization devices in this audio-only profile. This does not constitute a complete RTC/SD functional test.

`prepare.py` applies checked, single-match patches to private build copies:

- Initialize the Waveshare codec supply before ADC/DAC initialization; amplifier starts muted.
- Compile audio-only boards without undefined camera/display name macros.
- Require PCMA64/8 kHz, TLS and SRTP_REQUIRED, with no CLI transport/media downgrade.
- Pass the public RTC certificate-bundle callback through the high-level wrapper; synchronize time before establishing TLS.
- Disable station power saving on manual/automatic connection and every SIP registration, matching the prior measured firmware; expose the actual power mode in diagnostics.
- Use 8 MB DIO flash, OPI PSRAM, USB Serial/JTAG console and the previous NVS offset; never automatically erase old NVS on initialization failure.

Physical codec clock/slot behavior, simultaneous ADC/DAC operation and TLS/SRTP interoperability still require the board. The prior application uses 16-kHz/32-bit physical I2S and resamples to PCMA8k; the integrated reference uses 16-kHz/16-bit I2S, microphone plus the ES8311 internal DAC reference (MR), and resamples to/from PCMA8k. That deliberate reference difference must be measured, not assumed equivalent.

## Build

The isolated ESP-IDF environment must provide IDF5.5.5, the matching Xtensa toolchain, CMake, Ninja and IDF Python requirements. Its paths are specified in a local `build-env-paths.json` in the cache (not credentials). Use a new work directory for every independent compilation. The preparation command never flashes hardware or changes the server:

```powershell
python firmware/scripts/voip_reference102/prepare.py --cache <cache> --work <new-directory> --environment <cache>/build-env-paths.json --compile
```

Those ordinary compile-probe binaries are explicitly **NOT_FOR_DEPLOY**. Identified reference test images must be built through the official entry:

```powershell
$env:ELENA_SIP102_CACHE = '<cache>'
python tools/build_firmware_v11.py --target fahrkorb_132_sip102_reference
```

The official entry runs the provenance gate, stages the complete canonical firmware inventory, embeds its deterministic identity, checks the resolved dependency versions/hashes, and verifies all three finished flash BINs. `Build_Verification.json` records all three flash-image SHA256 values and offsets. These checks do not authorize a production release; the image is marked REFERENCE_TEST_ONLY. Deployment additionally requires the deploy guard, current artifact receipt, idle-call check, fresh private full-flash/configuration backup and actual image readback. The measured previous images must be verified against their preserved source snapshot, not against the expanded reference source tree.

No credentials are included. Wi-Fi and the dedicated SIP test account are provided privately at runtime. Do not log CLI input containing credentials. Native SIP/TLS plus SDES-SRTP requires a dedicated compatible PBX transport/account; the existing ELENA WSS datagram gateway is not that transport.

## Measurement boundary

Run the same PCMA64 full-duplex source sequence, 24 × 300 s, 540-s call and idle restart checks used by Pi101. Compare server RTP headers, unique source-frame delivery, playout/I2S errors, memory and latency. Preserve failed attempts. A different architecture changes several factors at once; no single-cause Wi-Fi conclusion follows from an aggregate improvement.

Do not use the example's fixed 32-KB audio cache as a claimed jitter reserve or latency. Its capacity is not measured playout delay. The public audio callback does not expose RTP sequence/timestamps; the high-level wrapper generates 20-ms PTS steps per callback. Public source inspection alone cannot establish the binary core's reordering, adaptive jitter or PLC behavior. Loss/delay injection and acoustic checks are required.

## Experimental application controls

`elena config <P100-id> <peer> <limit-seconds>` configures only while idle. `elena check`, `elena alarm`, `elena hangup` and `elena status` exercise the application policy. Holding the CST816 touch surface for one second latches an alarm; display rendering is disabled in this audio test profile. `native-provision <SSID> <Wi-Fi-password> <SIP-user> <SIP-password>` stores a private single NVS profile for automatic startup; credentials must never be included in public console logs. `native-reboot` refuses an outstanding alarm or active call.

A pending alarm is persisted before dialling and cleared after a successful voice call. Recovery uses the existing call-owner task only while no call is active. The server bridge publishes persisted operator states with the per-call token and increasing sequence; permission remains bound to that SIP session, with explicit end/interruption and media/transport failure handling; delayed control refreshes alone do not mute a healthy established speech path. P100 acknowledgment alone never enables the microphone. Native incoming calls are rejected until callback integration is complete.

AEC uses the public ESP-SR 2.5.5 configuration API with state explicitly in PSRAM, while aligned PCM working buffers remain internal. Pipeline readiness requires a successfully processed input block: waiting for twenty blocks before dialling deadlocked against the SDK's finite pre-call cache. P100 identification provides the subsequent warm-up time before speech. `mediastats` observes unchanged codec write results and public player buffering events; neither these counters nor RTP continuity constitute an acoustic release.

The ADC queue-overflow callback is attached before Board Manager enables I2S. Diagnostics distinguish expected idle overflows while the SDK pre-call cache is full from overflows during an enabled voice path; the ISR only increments bounded counters.

Audio callbacks use a bounded mutex wait of at least one RTOS tick; a 2-ms conversion at a 100-Hz tick rate must not become a nonblocking drop. Diagnostic snapshots release the mutex before UART output or stack scanning. The Waveshare microphone PGA is 6 dB, matching the measured cabin firmware. Touch power/reset follows the known board setup; communication health and one-second alarm activations are observable.
