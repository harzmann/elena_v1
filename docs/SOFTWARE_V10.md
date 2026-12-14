# ELENA Labor V0.10.0

Stand: 14.12.2026. Ergänzt den vorhandenen Touch-/Vollduplexstand V0.9. Hardware: Zentrale Waveshare ESP32-S3-Touch-LCD-4.3B (16 MB Flash / 8 MB PSRAM), Fahrkorb und Maschinenraum je Touch-AMOLED-1.32 (8 MB / 8 MB). Die V0.9-Verdrahtung gilt weiter. Keine Änderungen an produktiven Servern, Netzwerken oder Geräten werden durch die Erstellung dieses Pakets vorgenommen.

## Netzwerk

Alle drei Rollen verwenden wahlweise `ip_mode="dhcp"` oder `"static"`. DHCP bleibt bei Neugeräten und Migration die Vorgabe. Die festen Vorgaben sind Zentrale `192.168.77.1`, Fahrkorb `.11`, Maschinenraum `.12`; `netmask="255.255.255.0"`, `gateway="0.0.0.0"`, `dns="0.0.0.0"`. Beide Stationen erhalten weiterhin `central_ip`. Die feste eigene Adresse und die Zieladresse sind verschiedene Felder.

Im statischen Modus wird vor der Verbindung der DHCP-Client durch `WiFi.STA.config(local,gateway,mask,dns)` ausgeschaltet. DHCP verwendet ausdrücklich eine Nullkonfiguration, auch nach zuvor statischem Betrieb. Die neuere STA-API vermeidet die Parameter-Heuristik der alten WiFi.config-API bei breiteren Netzmasken. Bei Konfigurationsfehler wird nicht auf DHCP zurückgefallen. Erst eine zugewiesene/gesetzte IPv4 ungleich null gilt als `networkUp`.

Validierung: vier Dezimaloktette, zusammenhängende Maske /1 bis /30, gültige Unicast-Hostadresse, keine Netz-/Broadcastadresse, kein Loopback/Multicast/Link-local. Gateway null oder anderer Host im selben Netz. DNS null oder Unicast. Eine feste Sprechstellen-IP darf nicht der Zentralen-IP entsprechen. Änderungen sind atomar: ein ungültiges Feld verhindert die gesamte Speicherung.

Der Status enthält `network.mode`, `config_applied`, `static_ip` und die tatsächlichen Laufzeitwerte `netmask`, `gateway`, `dns`; `status.ip` ist die tatsächliche eigene IP. Die aktuelle Schnittstelle bleibt WLAN-STA am vorhandenen Accesspoint. Ein Accesspoint ist auch ohne DHCP nötig. Native Ethernet-/SPE-Treiber sind noch nicht Bestandteil dieser Firmware. Die neuen IP-Felder ersetzen keine Ethernet-Hardware.

Eine leere `pc_ip` sperrt nicht länger die lokale Stationsanmeldung und den Technikerservice. Externe SIP-Anwahl/OPTIONS werden ohne gültiges Gegenstellenziel nicht versucht. Ohne Gateway/DNS/Internet funktioniert die externe ELENA-Webzentrale nicht; lokale Dienste und Simulation bleiben unabhängig.

## Konfiguration und Migration

Neue Einstellungen werden unter NVS-Namensraum `notruf-v10` als CRC-geschützter Blob gespeichert. Vorhandene gültige V09-Blobs mit Magic `0x4E391001`, ältere V09-Blobs `0x4E390900` und V08 `0x4E380801` werden bei fehlender V10-Konfiguration übernommen. Neue Magic `0x4E3A1001`. Alte Namensräume werden dabei nicht gelöscht. Beim Speichern werden die neuen Felder mitgeschrieben; ein Downgrade übernimmt diese Änderungen nicht.

Geheimnisse bleiben aus `config_get` ausgespart; stattdessen `wifi_password_set`, `link_key_set`, zentral zusätzlich `elena_token_set`. Das PC-Tool sendet leere Geheimnisfelder nicht. WLAN-/Verbundschlüssel und Token sind im Labor unverschlüsselt in NVS gespeichert. Flash-Verschlüsselung und Secure Boot sind nicht Teil dieser Lieferung.

Neue USB-Konfigurationsfelder für alle Rollen:

| Feld | Werte / Bedeutung |
|---|---|
| `ip_mode` | `dhcp` oder `static` |
| `static_ip` | Eigene feste IPv4 |
| `netmask` | Netzmaske |
| `gateway` | Router, isoliert `0.0.0.0` |
| `dns` | DNS-Server, isoliert `0.0.0.0` |

Nur Zentrale:

| Feld | Werte / Vorgabe |
|---|---|
| `simulator_enabled` | bool, false |
| `simulator_mode` | 0 Normal, 1 Demo, 2 Manuell; 0 |
| `simulator_autostart` | bool, false |
| `elena_enabled` | bool, false |
| `elena_host` | TLS-Hostname ohne Schema/Pfad/Port; `elena.fleeton.info` |
| `elena_device_id` | Eigene Geräte-UUID, lowercase |
| `elena_token` | Individueller Gerätetoken, 32–96 erlaubte ASCII-Zeichen |
| `elena_interval_s` | 1–3600 s; 10 |
| `sip_profile` | Vorhanden: `lab_v09` oder `standard_vpn` |

`config_set` wird während eines Notruf-/Servicegesprächs abgewiesen. Speichern verändert nicht die laufende Konfiguration; ein lokaler Neustart ist erforderlich. USB-Zeilen bis 6144 Bytes einschließlich Abschluss. Keine automatische Geräte-/COM-Portsuche mit Öffnen fremder Ports.

Beispiel für eine Sprechstelle (Verbundschlüssel/WLAN zuvor setzen):

```json
{"id":1,"cmd":"config_set","config":{"ip_mode":"static","static_ip":"192.168.77.11","netmask":"255.255.255.0","gateway":"0.0.0.0","dns":"0.0.0.0","central_ip":"192.168.77.1"}}
```

## Lokaler Fahrstuhlsimulator

Der portable Simulationskern aus `simulator_rp2040/src/sim.h` wird unverändert unter `firmware/include/lift/sim.h` übernommen. Keine zusätzliche Pico-Hardware nötig. Fünf Haltestellen, Tür-/Lastzustände, abgeschlossene Fahrten, Normal-/Demo-/manueller Betrieb und neun Fehlerprofile. Die Simulation startet nur bei aktivierter Konfiguration; Autostart ist separat wählbar. Keine elektrische Verbindung zwischen Modellbefehlen und tatsächlichen I/O-Ausgängen.

Das Modell läuft in der Hauptschleife in 20-ms-Schritten parallel zu Stationskommunikation, USB und normalem Rufbetrieb. Der FreeRTOS-Displaytask zeichnet Schacht und Fahrkorbposition, zwei entsprechend dem Öffnungsgrad getrennte Türflügel, Türbalken sowie einen Lastbalken direkt unter den Türen im Fahrkorbsymbol und eine große Lastanzeige mit 100-%-Marke; Überlast rot. Oben rechts zeigt eine große Etagenanzeige mit grafischem Auf-/Abwärtspfeil die Fahrtrichtung. Während der Fahrt wird die zuletzt passierte Etage angezeigt; im Stillstand zwischen Haltestellen ohne Richtung steht dort --. Die Seitenwahl beeinflusst den Modellfortschritt nicht.

Eine Fahrkorb-Notrufanforderung (auch bei fehlendem SIP-Ziel), ein anstehender oder laufender Notruf (`pending[1]` oder `current==1`, einschließlich Wahlwiederholungen/Rückruf) setzt einen verriegelten Modellhalt. Position, Tür, Last, Ziel, Fahrten, Fehler und interne Geschwindigkeit bleiben im RAM unverändert. Während des Notrufs sind alle Modellbefehle gesperrt. Nach Rufende bleibt `notruf_hold=true`; nur ausdrückliches Fortsetzen oder Stoppen hebt den Halt auf. Kein automatischer Wiederanlauf. Servicekanal und P100-Selbsttest setzen keinen Modellhalt. Ein simulierter Nothalt ist seinerseits kein echter P100-Notruf.

Im Notrufhalt zeigt die UI die beim Halt vorhandene Geschwindigkeit. USB `snapshot_speed_mm_s` enthält diesen Wert; `speed_mm_s` und die Webgeschwindigkeit sind während des Halts null. Webzustand `NOTRUFHALT` verhindert die Interpretation als fortgesetzte Bewegung. Der Halt wird als `simulator_notruf_hold` in den normalen Ereignislogger gegeben. RAM-Snapshot ist keine Stromausfallsicherung.

USB `{"id":2,"cmd":"lift_simulator","action":0}`. Aktionen:

| Nummer | Aktion |
|---|---|
| 0 / 1 | Start / Stopp, neuer Modelllauf bzw. zurücksetzen |
| 2 / 3 | Pause / Fortsetzen |
| 4 | Fehler löschen; Modell muss stehen |
| 5–9 | Haltestelle 0–4 anfordern |
| 10–18 | Lichtschranke, Überlast, Nothalt, Netz, Brand, Inspektion, Wartung, Tür, Sicherheit |

Der Kern kann Einspeisungen abhängig vom Bewegungszustand ignorieren. `lift_simulator.fault` und `.state` zeigen das Ergebnis. Nach mehr als 100 ms Hauptschleifenverzug wird Nachholzeit begrenzt und `.overruns` erhöht, damit Simulation keinen Audiopfad monopolisiert. Ein neuer Modelllauf erhält einen neuen Telemetrie-Zählkontext (`boot_id`); zurückgesetzte Fahrtzähler werden nicht als 32-Bit-Zählerumlauf ausgegeben.

## Direkte ELENA-Anbindung

Nur Zentrale. Getrennter niedriger priorisierter FreeRTOS-Task verwendet TLS mit ISRG Root X1 aus dem vorhandenen Pico-Projekt. Port 443, Zertifikatskette/Hostname/Gültigkeitszeit geprüft; keine `setInsecure`-Option, keine HTTP-Umleitungen. Gültige RTC erforderlich. Socket/Handshake/HTTP besitzen begrenzte Zeitlimits; DNS bleibt eine SDK-Funktion im separaten Task. Hauptschleife und Audio warten nicht auf diesen Task. Während Notrufanforderung, Ruf und Service werden keine neuen HTTPS-Anfragen gestartet; eine bereits laufende Anfrage wird regulär mit ihrem Zeitlimit beendet.

1. `GET /api/v1/ingest/identity` mit Bearer-Gerätetoken. Geräte-ID und Typ `elena` müssen stimmen.
2. `POST /api/v1/ingest/telemetry`, zusätzlich `X-ELENA-Device-Id`.
3. Entfernung aus Puffer ausschließlich nach HTTP 200 und eindeutigem top-level `accepted:true`.

Gerätezugang im PC-Tool als JSON mit `device_id` und `device_token` importieren (alternativ `device_token_once`). Importdatei bis 16 KiB, doppelte Schlüssel abweisen. PC-Zugangsprüfung nutzt verifiziertes HTTPS ohne Umleitung und prüft denselben Gerätetyp. Diese Aktion prüft nur den PC-Pfad. Keine echten Zugangsdaten sind in Firmware oder Lieferpaket enthalten.

Telemetrie erfüllt den bereits vorhandenen ELENA-V1-Vertrag. Mit aktiviertem Modell `source=simulator`, `quality=simulated`, Zustand/Haltestelle/Ziel/Position/Geschwindigkeit/Tür/Last/Fahrtzähler/Fehler. Ohne Modell `source=elena`, `quality=measured`, tatsächliche Eingänge und Zentralenstatus; nicht verfügbare Fahr-/Lastwerte werden weggelassen. Messintervall ist konfigurierbar, standardmäßig 10 s. Unbekannte Messzeit wird null, niemals eine erfundene UTC. Die Webzentrale wählt pro Anlage genau eine Auswertungsquelle; parallele Pico-Direktübertragung nicht doppelt zählen.

Neuer dedizierter LittleFS-Bereich: Partition `elena`, Offset `0x410000`, Größe `0x200000`; `spiffs`-Partitionssubtyp für die LittleFS-Bibliothek. App bleibt bei `0x10000` mit 4 MiB, NVS unverändert. Nur die Zentrale mountet diesen Bereich. Auf vollständig gelöschtem neuen Bereich einmalige Initialisierung; keine automatische Formatierung eines beschädigten Bereichs.

Sendepuffer mit übernommenem CRC-Journal: 512 × 1024-Byte-Ereignisse plus zwei wechselnde 512-Byte-Checkpoints. Erst Daten und `fsync`, dann Header und `fsync`. FIFO, Ereignis-ID/Boot-ID/Sequenz für Server-Dublettenerkennung. Im SDK-Dateisystem gelten dessen Flash-/fsync-Garantien; reale Stromausfälle sind separat zu testen. Voller Puffer behält Altbestand, neue Verluste werden gezählt. Wiederholungen mit Wartezeit bis 60 s. Bei Gerätewechsel wird nicht stillschweigend neu zugeordnet; nur ein gültiger leerer Puffer darf neu zugeordnet werden.

`elena_queue_reset` benötigt `confirm:true`, eine laufende aktivierte ELENA-Konfiguration und ein lesbares Dateisystem. Der Befehl fordert die Löschung des unbestätigten Bestands im Worker an; im Status Abschluss/queued kontrollieren. Während Ruf/Service abgewiesen. Das Windows-Tool fragt ausdrücklich nach. Beschädigtes Dateisystem wird damit nicht automatisch formatiert.

Status `elena`: enabled, storage_ready, identity_verified, phase, http_status, queued, accepted, errors, dropped. Zähler außer dem Journalbestand beziehen sich auf den laufenden Boot. `queued=4294967295` kennzeichnet noch unbekannten/fehlerhaften Speicherbestand. SD-Ereignislog und ELENA-Puffer sind unabhängig.

HTTPS ist Telemetrie, keine P100-/Sprachverbindung. Für die vorhandene SIP-Anbindung an die Webzentrale `standard_vpn` und den privaten SIP-Endpunkt konfigurieren. Standort-VPN/Routing ist extern einzurichten; kein ESP32-VPN-Client, keine SIP-Registrierung, kein TLS/SRTP. Die bestehenden P100-/AEC-/Konferenzgrenzen gelten weiter.

## Logo und Build

Zentralen-Touch: vorhandenes ELENA-Logo als RGB565-Asset aus `simulator_rp2040/assets/elena-ui.png`, nur unter NODE_ROLE==0 eingebunden. Keine Logoanzeige auf Fahrkorb/Maschinenraum. Windows-Tool: dieselbe PNG und dieselbe `elena.ico` wie das Pico-Konfigurationsprogramm; Header, Fenstersymbol und PE-Icon der EXE. Keine neue Grafik oder Markenänderung.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r tools/requirements_build_v10.txt
.venv\Scripts\python tools/generate_logo_v10.py
.venv\Scripts\python tools/build_firmware_v10.py
.venv\Scripts\python tools/run_network_elena_tests.py
.venv\Scripts\python tools/test_elena_queue_v10.py
.venv\Scripts\python tools/build_windows_v10.py
```

Builds verwenden einen lokalen Schattenordner unter `%LOCALAPPDATA%/NotrufLaborBuildV10`, damit Windows-Buildwerkzeuge nicht mit UNC-Arbeitsverzeichnissen scheitern. Die fertigen Images liegen unter `output/software_v10/firmware/{zentrale,fahrkorb,maschinenraum}`. Physische Geräte werden dadurch nicht geflasht. Tests verwenden Fake-NVS und tatsächlichen C++-Code am Host. Die zwei separaten API-Tests benötigen die vorhandene ELENA-Backend-Testumgebung, `ELENA_CENTRAL_NATIVE_DLL` mit dem absoluten Pfad zu `tmp/software_v10_tests/core.dll` und `pytest webzentrale/backend/tests/test_central_v10.py`.

Copyright © 2026 Jörg Harzmann. Die projektbezogenen Nutzungsbedingungen und Drittanbieterhinweise bleiben gültig. Reale Funk-/IP-/TLS-/Flash-/Audio-/Akustiktests und unabhängige Notruf-/Leitstellenabnahme stehen aus.
