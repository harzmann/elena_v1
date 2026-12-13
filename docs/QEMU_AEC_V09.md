# AEC-QEMU-Prüfung reproduzieren

Diese Prüfung ist ein zusätzlicher DSP-Testträger, keine Emulation der drei
WLAN-/Touchboards. Das Ergebnis des durchgeführten Laufs ist wegen einer
fehlenden QEMU-Instruktion blockiert; siehe virtual_tests_v09/aec.

1. Eigene Python-3.12-Umgebung mit tools/requirements_build_v09.txt verwenden.
2. `python -m platformio run -d firmware -e aec_selftest` baut das UART-only-
   Binary. Den Selbsttest nicht als Rollenfirmware auf die Touchboards flashen.
3. Factory-Binary auf 8 MB auffüllen (0xFF). Die Datei liegt normalerweise
   unter firmware/.pio/build/aec_selftest/firmware.factory.bin. Alternativ mit
   esptool merge_bin aus bootloader.bin (0), partitions.bin (0x8000) und
   firmware.bin (0x10000) erstellen; `--fill-flash-size 8MB` verwenden.
4. `docker compose -f docker/compose_v09.yaml build simulator`, danach
   `docker build -f docker/Dockerfile.aec -t pico-notruf-aec-qemu:0.9 .`.
5. Espressif QEMU Asset herunterladen:
   https://github.com/espressif/qemu/releases/download/esp-develop-9.2.2-20261109/qemu-xtensa-softmmu-esp_develop_9.2.2_20261109-x86_64-linux-gnu.tar.xz
6. Einen eigenen Container `pico-notruf-v09-aec` aus dem AEC-Image mit
   `--network none --entrypoint sleep ... 14400` starten. Archiv nach
   /tmp/qemu.tar.xz und 8-MB-Image nach /tmp/flash.bin kopieren. Archiv mit
   Python tarfile nach /tmp/qemu entpacken; der Binärpfad ist dann
   /tmp/qemu/qemu/bin/qemu-system-xtensa.
7. `python tools/run_aec_qemu.py` startet diesen vorbereiteten Container-Test
   und beendet nur diesen Container. Log und JSON-Bericht werden neu geschrieben.

Verwendete QEMU-Argumente: `-M esp32s3 -m 8M -global
driver=ssi_psram,property=is_octal,value=true -drive
file=/tmp/flash.bin,if=mtd,format=raw -nographic -no-reboot`.
Die Octal-Einstellung ist notwendig; sonst schlägt bereits PSRAM fehl.

Im durchgeführten Lauf startet aec_process und bricht bei `recip0.s` ab.
Keine Ersatzberechnung oder andere AEC-Betriebsart wurde als bestanden gewertet.
Die S3-AEC-Verarbeitung und Akustik müssen deshalb am Board überprüft werden.
Anleitung zur PSRAM-/CPU-Emulation: https://github.com/espressif/esp-toolchain-docs/blob/main/qemu/esp32s3/README.md
