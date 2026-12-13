# Drittanbieter - Touch-Labor V0.8

ES8311-Treiber in firmware/src/es8311.c und firmware/include/es8311.h aus
Espressif esp-bsp/components/es8311 (Apache-2.0). Anpassungen: I²C-Timeout für
Laborbetrieb reduziert, Speicherprüfung ergänzt. Registerdefinitionen aus
Waveshare-Beispielpaket, doppelten Enum entfernt. Lizenztext:
docs/licenses/ES8311_APACHE_2.txt. Copyright-Hinweise bleiben erhalten.

Buildabhängigkeiten: Arduino-ESP32 2.0.17 / ESP-IDF 4.4.7, ArduinoJson 6.21.5,
moononournation/GFX Library for Arduino 1.5.0. Die Bitmap-Schrift der UI-
Vorschauen ist die klassische Adafruit-GFX-5x7-Schrift aus dieser Bibliothek.
Die Quell- und Lizenzhinweise der verwendeten Pakete bleiben maßgeblich.
Windows-Abhängigkeiten: pc/requirements.txt; vorhandene Lizenzdateien bleiben
im ausführbaren Paket erhalten.

UI-Screenshots zeigen die eigene Windows-Anwendung mit Dokumentationswerten.
Board-Ansichten sind lokal gerenderte Vorschauen aus dem eigenen Firmwarecode.
