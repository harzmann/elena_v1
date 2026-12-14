# Schnittstellen V1

## Identitäten und Rechte

REST-Benutzer verwenden einen Keycloak-Access-Token: RS256, konfigurierter Issuer, Audience `elena-api`, Ablaufzeit und Subjekt obligatorisch. Rollen aus frei übermittelten Daten oder JWT-Rollennamen gewähren keinen Zugriff: Maßgeblich sind aktive Backend-Mitgliedschaften und Anlagenfreigaben. OIDC im Browser verwendet Authorization Code mit PKCE S256. MFA wird im Realm für neue Benutzer vorgegeben.

Geräte verwenden für HTTPS ihren individuellen einmalig ausgegebenen Bearer-Token; gespeichert wird nur ein HMAC. MQTT verwendet individuelle Clientzertifikate. Der Zertifikats-CN ist die Geräte-UUID. Eine im Datenpaket behauptete Kundenkennung ist nicht vorgesehen.

## Telemetrie

MQTT: `elena/v1/devices/GERAETE_UUID/telemetry`, QoS 1, nicht retained. HTTPS: `POST /api/v1/ingest/telemetry`.

```json
{
  "schema_version": 1,
  "event_id": "c2aa1012-4155-4fad-9050-e18c5a670017",
  "boot_id": "run-0001",
  "sequence": 123,
  "measured_at": "2026-12-13T10:20:00Z",
  "source": "simulator",
  "quality": "simulated",
  "metrics": {
    "state": "Open",
    "floor": 2,
    "target": 2,
    "position_mm": 6000,
    "speed_mm_s": 0,
    "door_pct": 100,
    "load_pct": 45,
    "trips": 38,
    "counter_bits": 16,
    "fault": 0
  }
}
```

Sequenz: 0 bis 4294967295. `boot_id` muss bei einem Zählerneustart wechseln. `event_id` und `(Gerät, Bootkennung, Sequenz)` identifizieren ein Ereignis. Gleicher Inhalt ist idempotent; Wiederverwendung mit anderem Inhalt ergibt HTTP 409. Unbekannte Felder werden abgewiesen. Fehlende Messzeit wird als `null` übertragen, nicht als fiktive UTC-Zeit.

Quellen: `elena`, `simulator`, `csv`, `modbus`, `digital_io`. Qualitätsangaben: `measured`, `estimated`, `unknown`, `simulated`. Der Server ergänzt `time_unknown`, `time_skew`, `late`, `sequence_gap` und kennzeichnet Pico-/Simulatordaten immer als simuliert. Messungen älter als 30 Tage werden abgewiesen; zukünftige Uhren über fünf Minuten Abweichung werden auf Empfangszeit bezogen und gekennzeichnet.

`trips` zählt **abgeschlossene Fahrten**; 16-/32-Bit-Zähler sind möglich. `floor=-1` bezeichnet beim Pico eine Position zwischen Haltestellen. Keine Personenanzahl aus `load_pct` ableiten. Alle Werte bleiben in ihren angegebenen Einheiten. Nicht verfügbare Messgrößen weglassen.

Der Worker veröffentlicht nach Datenbank-Commit eine Empfangsbestätigung auf `.../receipts`:

```json
{"event_id":"c2aa1012-4155-4fad-9050-e18c5a670017","accepted":true,"duplicate":false,"quality":["simulated"]}
```

Erst diese Bestätigung erlaubt dem Gateway, das Ereignis aus seinem lokalen Puffer zu entfernen. Vorübergehende Transportfehler können erneute Sendungen verursachen.

## Geräteaufträge

`POST /api/v1/devices/UUID/commands` mit `kind=status|configure|test_call`, `parameters` und `ttl_seconds` (30-900). MQTT-Zustellung auf `.../commands`; Gerätebestätigungen auf `.../results` oder `POST /api/v1/ingest/command-result`.

```json
{"command_id":"b9e57f6c-84a8-4578-b0c3-51a0975ee352","status":"applied","detail":"Konfiguration gespeichert; lokaler Neustart erforderlich"}
```

Ergebnisse: `applied`, `rejected`, `deferred`. Laufzeitstatus zusätzlich `queued`, `sent`, `expired`. `sent` bedeutet nicht ausgeführt. Eine erfolgreiche Testanwahl ist kein empfangener Kontrollruf. Aufträge sind nicht retained und werden bis zur Bestätigung begrenzt erneut zugestellt. Das Gateway muss die Auftragskennung dauerhaft entdoppeln und aktive Gespräche unabhängig vom Server prüfen.

Erlaubte Konfigurationsfelder: `p100_id` (nur bestehende Identität), `test_interval_min`, `tone_ms`, `gap_ms`, `max_call_s`, `mic_gain`, `speaker_gain`, `duplex_mode`, `aec_enabled`, `aec_ref_lead_ms`, `sip_profile`. Keine Fahr-, Tür- oder digitalen Ausgangsbefehle.

## Liveverbindungen

`POST /api/v1/events/ticket` liefert ein einmalig verwendbares Ticket für 30 Sekunden. Verbindung zu `/api/v1/events?ticket=...` mit passendem Origin. Snapshot alle zwei Sekunden, mit erneuter Prüfung der Mitgliedschaften und Freigaben. Dauerhafte Access-Tokens gehören nicht in die WebSocket-URL. Die Serverprotokollierung maskiert Ticket-/Tokenparameter.

## Telefonie

Interne API `/internal/p100` und `/internal/calls` ist nur über den privaten Dienstzugang mit separatem Geheimnis erreichbar. Caddy veröffentlicht diese Pfade nicht. P100 wird anhand des authentifizierten/privaten Asterisk-Endpunkts **und** der achtstelligen Kennung zugeordnet; Caller-ID allein identifiziert keine Anlage.

Das aktuelle P100-Profil verwendet Inband-DTMF und PCMA mit 8 kHz/20 ms. Asterisk-Geräteendpunkte verwenden `dtmf_mode=none`, damit der separate Decoder die Originaltöne erhält. Kein paralleler RFC-4733-Empfang im selben Profil. Positive Quittung `A` erst nach dauerhaftem Commit; Startton `D`, Wiederholungsanforderung `C`. Dieses geprüfte Laborprofil ist keine universelle Spezifikation aller P100-/Herstellerdialekte.

SIP-Arbeitsplätze werden persönlich provisioniert. `/telephony/profile` liefert ausschließlich die eigenen SIP-Zugangsdaten und zeitlich begrenzte TURN-Zugangsdaten. Gesprächsaktionen werden über die autorisierte API ausgeführt, nicht durch frei wählbare Browserziele.

## Auswertungen und Exporte

`GET /api/v1/analytics?start=ISO_UTC&end=ISO_UTC&customer_id=UUID`; Stundenaggregate, höchstens 24 Monate. Kundenfilter wird mit dem erlaubten Anlagenbereich geschnitten. `GET /analytics/export.csv` oder `.pdf` verwendet dieselben Rechte und enthält keine Einsatznotizen. CSV-Formelanfänge werden entschärft. Berichte enthalten Quellen, Datenqualität und Abdeckung. Berechnungen verwenden genau eine ausgewählte Quelle pro physischer Anlage.
# Pico-Direktanbindung (Ergänzung V1.5)

`GET /api/v1/ingest/identity` verwendet denselben individuellen Bearer-Gerätetoken wie Telemetrie und liefert ausschließlich die eigene `device_id`, den Namen und Gerätetyp. Das Windows-Tool vergleicht Geräte-ID und Typ `pico`. Beim Telemetrie-POST kann zusätzlich `X-ELENA-Device-Id` mitgesendet werden; eine vom Token abweichende ID wird mit HTTP 403 abgewiesen.

Geräte erhalten `check_calls_enabled`. Für neue Pico-/Logger-Geräte ist es standardmäßig `false`, für ELENA `true`. `PATCH /api/v1/devices/{device_id}/check-monitoring` mit `{"enabled":false}` ist Administratoren vorbehalten und nur für Pico/Logger zulässig. Eine explizite Deaktivierung beendet offene Vorgänge wegen überfälliger Kontrollrufe mit dokumentiertem Grund; sie bestätigt keinen Kontrollruf und beendet keine Notruf-/Befreiungsvorgänge.

