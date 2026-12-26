# Mini105: Vergleichsversuch mit Pi101

Copyright (c) 2026 Joerg Harzmann.

Stand: 22.12.2026. **Auf Wunsch bei instabiler Mini-WLAN-Verbindung gestoppt. Kein zweistündiger Mini-Sprachlauf begonnen.** Der ursprüngliche Geräte- und Konfigurationsstand ist wiederhergestellt und geprüft; der abschließende normale P100-Kontrollruf war im ersten Versuch erfolgreich.

| Merkmal | Pi101, abgeschlossener Referenzlauf | Mini105, aktueller Versuch |
|---|---|---|
| Weg | Waveshare → Büro-WLAN → Pi als Sprachzentrale → LAN/Internet → Hetzner | Mini → Büro-WLAN → derselbe Pi als Sprachzentrale → LAN/Internet → Hetzner vorgesehen |
| Sprache lokal / extern | PCMA64 / PCMA64 | PCMA64 / PCMA64 vorbereitet |
| Pi-WLAN / Service-AP | aus / aus | aus / aus |
| Reserven Pi-RTP / Fahrkorb / Pi-Mikrofon | 21 / 17 / 22 Frames | 21 / 17 / 22 Frames vorbereitet und geprüft |
| Zweistündige Sprachmessung | 24 × 300 s abgeschlossen | nicht begonnen |
| Lokal fehlende AUDIO-Frames | 5 | nicht gemessen |
| Pi-Mikrofonpuffer leer | 2 Takte à 20 ms | nicht gemessen |
| Fahrkorb-Wiedergabepuffer leer | 0 | nicht gemessen; Mini hätte nur Software-Wiedergabe |
| Externe RTP-Verluste / zu spät / Überlauf | 0 / 0 / 0 im vollständigen Referenzlauf | nicht gemessen |
| Vergleichbare Sprach-Wiederanlauftests | abgeschlossen | nicht begonnen |

Die Nullwerte des abgeschlossenen Pi101-Laufs sind kein Nachweis genereller Fehlerfreiheit. Dessen getrennt erhaltene vorherige Rufabbrüche bleiben relevant: [Pi101-Bericht](PI101_PCMA64_BETA1.md).

## Beobachteter Abbruch

Der Mini meldete im letzten Start zwei kurzzeitige Anmeldungen mit IP-Adresse. Rund 788 ms nach der ersten Verbindung folgte WLAN-Grund **34 (`WIFI_REASON_MISSING_ACKS`)**. Rund 868 ms nach der zweiten Verbindung folgte Grund **6 (`WIFI_REASON_CLASS2_FRAME_FROM_NONAUTH_STA`)**. Der anschließende Status bestätigte: WLAN nicht verbunden, lokale Stationssitzung beendet.

Die vorgeschaltete 60-Sekunden-Stabilitätsprüfung wurde deshalb unmittelbar abgebrochen. Es wurden weder ein neuer Sprachruf noch der Dauerlauf gestartet. Der abschließende Mini-Status enthielt **0 angeforderte AUDIO-Pakete**, **0 verpasste synthetische Quell-Zeitschlitze**, **0 lokale Authentifizierungsfehler**, **0 ungültige Stationspakete** und **218948 Byte freies internes SRAM**. Das sind Vorprüfwerte, keine Sprachmesswerte. Während fehlender Verbindung verworfene synthetische Quellframes sind keine gemessenen Sprachverluste eines aktiven Gesprächs.

Die Störung liegt damit bereits beim WLAN-Verbindungsbetrieb des Mini. Die Abgrenzung zwischen dessen Treiber/Hardware, Funkbedingungen und Büro-AP bleibt offen. Daraus folgt keine neue Fehlerzuordnung an Pi oder Hetzner und keine Aussage über akustische Qualität. Ein fehlerärmster Aufbau lässt sich aus dieser unvollständigen Mini-Messung nicht neu bestimmen.

Ein P100-Kontrollruf war in einer vorangegangenen Vorprüfung im ersten Versuch erfolgreich. Dabei war der Mini bereits wieder offline; dies bestätigt den Pi-/Hetzner-Kontrollweg, nicht die Mini-Sprachstrecke.

## Vorbereitetes Testprofil

Separates Profil `fahrkorb_s3_synthetic105` für den tatsächlich identifizierten ESP32-S3FH4R2 mit 4 MB Flash und 2 MB Quad-PSRAM. Buildkennung der letzten geprüften und auf dem Gerät rückgelesenen Variante: `de987d768935b710ea23352989fef5ad77958a380d18da93dbc78ab0b6d917d7`.

Transport, Codec, Sequenzprüfung, begrenzte Sendewiederholung und Pufferbibliotheken sind bytegleich zum Pi101-Stand. Lokal wird das authentifizierte Protokoll 3 mit 160 PCMA-Bytes je 20 ms verwendet. Der Mini erzeugt und verbraucht Samples synthetisch; Audiocontroller, I2S, Mikrofon, Lautsprecher, Display und physischer Notruftaster werden nicht initialisiert. Die Pi-Software wurde nicht ersetzt.

Die alte Protokollschnittstelle überträgt für den reinen, rückkopplungsfreien Testgenerator die Vollduplex-Fähigkeit über ihre vorhandenen Kompatibilitätsbits. Die Mini-Diagnose kennzeichnet dies ausdrücklich: `aec_enabled=false`, `aec_ready=false`, `wire_aec_compatibility=true`. Es wurde keine echte AEC geprüft. Dieses Profil darf nicht als physische Notrufsprechstelle eingesetzt werden.

Bei der ersten USB-Konfiguration wurde der im neuen Profil zunächst vorhandene 256-Byte-Standardempfangspuffer als Fehlerquelle erkannt: Die Konfigurationsanfrage umfasst 364 Byte. Er wurde auf die auch in der bisherigen Firmware verwendeten 8192 Byte erhöht; die vollständige Konfiguration und der anschließende Start funktionierten danach. Zusätzlich wurden passive WLAN-Ereignisse ergänzt sowie Wiederanlaufintervall und Sitzungsrücksetzung an Pi101 angeglichen. Die erfolglosen Vorprüfungen und alle Buildstände bleiben erhalten.

## Rückkehr zum bisherigen Betrieb

Original-Mini-Flash vollständig 4 MiB zurückgesichert und rückgelesen; Mini im Download-Modus belassen. Der unveränderte Waveshare-Flash wurde vollständig 8 MiB rückgelesen und gegen den ursprünglichen Stand sowie alle drei identifizierten Pi101-BINs geprüft. Waveshare `0.11.28-pcma101` wieder aktiv, AEC bereit und ohne gemeldeten AEC-Fehler.

Alle 104 geprüften Pi-Anwendungsdateien sind unverändert. Ursprüngliche Konfiguration wieder aktiv, Internet über LAN, Pi-WLAN und Service-AP aus. Abschließender normaler P100-Kontrollruf erfolgreich im ersten Versuch; keine offenen Pilot-Sprachsitzungen. Die zusätzlichen eigenen Testsender und Paketbeobachter sind beendet. Es erfolgt kein weiterer Mini-Test ohne neuen Auftrag.

## Belege

- [Zusammenfassung](../tmp/service_web23/mini105/summary.json)
- [Abschließender normaler P100-Kontrollruf](../tmp/service_web23/mini105/restored-p100-check.json)
- [Letzter Prüfablauf und Stabilitätsprüfung](../tmp/service_web23/mini105/campaign.json)
- [Geräteprüfung und Rückkehr zum Ausgangsstand](../tmp/service_web23/mini105/hardware-result.json)
- [Vorherige Vorprüfung mit WLAN-Abbruch](../tmp/service_web23/mini105/preflight03-office-disconnect/campaign.json)
- [Beendete eigene Testsender und Beobachter](../tmp/service_web23/mini105/cleanup.json)

Die bisherigen Firmware- und Serverstände sowie die eingefrorene Beta1 bleiben erhalten. Keine neue akustische oder produktive Freigabe und kein bestandener Mini-Dauervergleich.


## Nachtrag: bisheriges Mini-Board defekt und ausgetauscht

Benutzerangabe vom 22.12.2026: Das fuer die bisherigen Mini-Versuche verwendete Board war defekt und wurde ausgetauscht. Die archivierten WLAN-Abbrueche und der abgebrochene Mini105-Versuch betreffen dieses alte Exemplar. Sie begruenden keine allgemeine Bewertung der Mini-Boards, des ESP32-S3, der Sprachfirmware oder des Buero-AP.

Das Ersatzboard wurde als neues USB-Geraet erkannt. Seine Chip-/Flashkennung und WLAN-/Sprachstabilitaet sind damit noch nicht geprueft. Fuer den Ersatz liegt noch kein vergleichbarer Mini-Dauerlauf vor. Beim Erfassen dieser Mitteilung lief bereits ein anderer Waveshare-/Pi107-Sprachtest; dessen Geraete, Firmware und Sitzung bleiben unveraendert. Ein spaeterer Vergleich muss auf beiden Seiten denselben Protokollstand verwenden.
