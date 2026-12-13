# Drittanbieter - Touch-Labor V0.9

ES8311-Treiber in firmware/src/es8311.c und firmware/include/es8311.h aus
Espressif esp-bsp/components/es8311 (Apache-2.0). Anpassungen: IÂ²C-Timeout fÃ¼r
Laborbetrieb reduziert, SpeicherprÃ¼fung ergÃ¤nzt. Registerdefinitionen aus
Waveshare-Beispielpaket, doppelten Enum entfernt. Lizenztext:
docs/licenses/ES8311_APACHE_2.txt. Copyright-Hinweise bleiben erhalten.

BuildabhÃ¤ngigkeiten: pioarduino 55.03.311 / Arduino-ESP32 3.3.11 / ESP-IDF 5.5.5, ArduinoJson 6.21.5,
moononournation/GFX Library for Arduino 1.6.9. Die Bitmap-Schrift der UI-
Vorschauen ist die klassische Adafruit-GFX-5x7-Schrift aus dieser Bibliothek.
Die Quell- und Lizenzhinweise der verwendeten Pakete bleiben maÃŸgeblich.
Windows-AbhÃ¤ngigkeiten: pc/requirements.txt; vorhandene Lizenzdateien bleiben
im ausfÃ¼hrbaren Paket erhalten.

UI-Screenshots zeigen die eigene Windows-Anwendung mit Dokumentationswerten.
Board-Ansichten sind lokal gerenderte Vorschauen aus dem eigenen Firmwarecode.

ES8311: I²C-Transport auf Arduino Wire (IDF5-Treiber) umgestellt.
AEC: direktes esp_aec.h / libespressif__esp-sr.a aus dem festgeschriebenen
Arduino-SDK; FD_LOW_COST, 16 kHz. Anbieter-Lizenzbedingungen der ESP-SR-
Binärbibliothek für spätere Serienverteilung gesondert prüfen; nicht pauschal
als Apache-Code behandeln. QEMU Release esp-develop-9.2.2-20261109 nur für Tests.
Quellen: https://github.com/espressif/esp-sr und
https://github.com/espressif/esp-toolchain-docs/blob/main/qemu/esp32s3/README.md
