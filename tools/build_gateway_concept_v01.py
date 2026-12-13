"""Creates new gateway concept documents; existing V09 firmware remains untouched."""
from pathlib import Path
import json, hashlib
from html import escape
from pypdf import PdfReader
from doc_graphics import Page, export, wire, BLUE, GREEN, PURPLE
ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'output/gateway_konzept_v01'
OUT.mkdir(parents=True,exist_ok=True)
sections=[]
def add(title,subtitle,rows,note):
    sections.append(dict(title=title,subtitle=subtitle,rows=rows,note=note))
add('01 · Aufgaben und Integration in V09',
'Die bisherige Zentrale bleibt Anlagensteuerung; das vierte ESP32-Gerät übernimmt den externen Rufweg',
[
('Projektbasis','Vom Nutzer benannt: Aufbauanleitung_NotrufLabor_V09.pdf. 4.3B-Zentrale, zwei AMOLED-1.32-Sprechstellen, vorhandener Accesspoint, 12-V-/5-V-Versorgung.'),
('Zentrale 4.3B','Behält Stationsverwaltung, Prioritäten, lokalen Service, Audio-Mix-minus, Konferenzfreigabe, RTC, SD-Logger, Touch und 2 DI / 2 DO.'),
('Sprechstellen','Behalten Audioelektronik, AEC und WLAN-Protokoll V09. Keine Ethernet- oder Mobilfunkmodule an den Stationen.'),
('Gateway ESP32 Nr. 4','Übernimmt Rufaufbau, SIP-Anmeldung, RTP, P100, Leitstellenprofile, Rufziele, Wiederholungen und Modemsteuerung.'),
('Interne Verbindung','Kurze RS485-Punkt-zu-Punkt-Verbindung im Maschinenraum. Paketierte Sprache, Rufaufträge, Freigaben und Status; keine analogen Audioleitungen.'),
('P100-Verantwortung','Im Gateway-Betrieb erzeugt nur das Gateway P100. Die USB-konfigurierte Gateway-Anlagenkennung ist maßgeblich; die bisherige Zentralen-ID gilt nur im PC-Direktmodus.'),
('Laborbetrieb erhalten','Neuer Zentralenparameter external_mode: pc_direct oder gateway_rs485. Der bisherige Simulatorpfad bleibt getrennt auswählbar. Kein gleichzeitiger externer Ruf beider Pfade.'),
('Netze getrennt','Bestehender unabhängiger Accesspoint verbindet Zentrale und Sprechstellen. Gateway benötigt kein WLAN und routet keine Stationspakete ins Firmennetz.')
],
'Konzept mit neuen Firmwareaufgaben: Die vorhandenen Images unterstützen weder Gateway-Protokoll noch Provider-Anmeldung oder Modem-Fallback.')
add('02 · Rufablauf und Sprachfreigabe',
'Ein externer Ruf zur Zeit; P100 wird nicht durch beide ESP32 gleichzeitig ausgeführt',
[
('1 · Rufauftrag','Zentrale erkennt Notruf, verdrängt gegebenenfalls lokalen Service und sendet DIAL mit Ruf-ID, Station, Meldungstyp und Priorität.'),
('2 · Übernahme','Gateway quittiert dieselbe Ruf-ID. Wiederholte identische Aufträge starten keinen zweiten Anruf. Neue Ruf-IDs bei belegtem Gateway erhalten BUSY.'),
('3 · Verbindungsaufbau','Gateway wählt das konfigurierte Ziel. Getrennte Statuswerte: Transport bereit, Rufaufbau und Gegenstelle angenommen.'),
('4 · P100','Nach Annahme folgt das vereinbarte Leitstellenprofil. Gateway erzeugt/erkennt DTMF und behandelt ACK, NACK, Timeout und begrenzte Ersatzversuche.'),
('5 · Sprechfreigabe','Erst nach positiver P100-Quittung meldet Gateway VOICE_READY. Zentrale verbindet die passende Station bzw. freigegebene Konferenz.'),
('6 · Konferenz','Gateway sieht einen Sende- und einen Empfangsstrom. Zentrale mischt Fahrkorb und Maschinenraum; Stations-AEC und Mix-minus bleiben an der bisherigen Stelle.'),
('7 · Test / Störung','P100-Typ 2 und 3 werden nach dem jeweiligen Profil abgeschlossen, ohne automatisch einen Sprachkanal freizuschalten.'),
('8 · Ende / Abbruch','HANGUP, Netzabbruch oder Gateway-Fehler schließen die externe Sitzung. Alte Audioblöcke verwerfen; jeder neue Versuch erhält eine neue Sitzung.')
],
'P100-Datenformat und Handshake getrennt behandeln. Das vorhandene 2N-basierte Laborprofil ist keine vollständige Spezifikation aller Leitstellen.')
add('03 · Hardware und kurze RS485-Verbindung',
'Vorhandene Zentralenklemmen verwenden; Display-, SD-, USB- und I/O-Verdrahtung bleiben erhalten',
[
('Gateway-Kandidat','Waveshare ESP32-S3-ETH: ESP32-S3R8, 8 MB PSRAM, 16 MB Flash, W5500, RJ45 und USB-C. Kamera und PoE sind für diesen Versuch nicht erforderlich. [S1]'),
('Zusätzlich im Basispaket','Ein 3,3-V-kompatibler RS485-Transceiver mit kontrollierter Senderfreigabe, Datenkabel USB-C, RJ45-Kabel, Versorgung und Montage-/Schutzteile. Konkreten Transceiver vor Verdrahtung auswählen.'),
('Zentrale anschließen','Vorhandene RS485-A/B-Klemmen nutzen. Nicht CAN, DI/DO oder I2C anschließen. A/B-Bezeichnungen verschiedener Hersteller können vertauscht sein: Polarität praktisch prüfen.'),
('Bezug / Leitung','Zwei verdrillte Signaladern plus geeigneter Bezug bei nicht isolierter Ausführung. Erstaufbau 0,5 bis 2 m. Keine Versorgung auf diesem Paar; dies ist nicht die SPE-/SPoE-Stationsleitung.'),
('Abschluss','Busabschluss an beiden Leitungsenden, typischerweise je 120 Ohm. Vorhandenen Schalter der Zentrale berücksichtigen. Biasing einmal definiert auslegen.'),
('Baudrate','Ziel 921600 Baud, 8N1. Automatische Richtungsumschaltung des Zentralenboards unter Last messen. 460800 nur als separat geprüfte Rückfallrate; 115200 reicht für diesen Duplex-Audiopfad nicht.'),
('GPIO-Ressourcen','Gateway: W5500 GPIO9 bis 14; SD GPIO4 bis 7; native USB GPIO19/20. RS485 und Modem bekommen eigene UARTs. GPIO33 bis 37 wegen PSRAM nicht als frei annehmen. [S1]'),
('Pinfreigabe','UART-, DE-, RTS/CTS-, PWRKEY- und Reset-Pins mit gelieferter Boardrevision und Modemträger festlegen. Diese Unterlage ist kein freigegebener Löt-/Pinplan.')
],
'Der vorhandene RS485-Port der 4.3B-Zentrale wird neu für den Gatewaytransport genutzt. UART- und Richtungssteuerung sind Entwicklungs- und Prüfumfang. [S2, S3]')
add('04 · Datenprotokoll und Audiobudget',
'Physisch Halbduplex auf RS485; beidseitige Sprachströme durch festen zeitlichen Wechsel',
[
('Audioprofil','G.711 A-law (PCMA), mono, 8 kHz, 20 ms: 160 Byte je Richtung und Audioblock. Zentrale übernimmt die bereits benötigte 16/8-kHz-Wandlung. [P2]'),
('Zeitplan','Zentrale ist Busmaster: je 20 ms ein Request mit Audio/Steuerung, danach genau eine Gatewayantwort mit Gegenaudio/Status. Gateway sendet nie unaufgefordert.'),
('Rahmen','Binär, COBS-begrenzt, maximal 256 Byte auf der Leitung: 40-Byte-Header, maximal 192-Byte-Payload, HMAC-SHA256/128-Bit-Tag, CRC32 und Framing. Audio: 160 Byte plus bis zu 32 Byte Status.'),
('Headerfelder','Magic, Version, Typ, Flags, Länge, reserviert, 64-Bit-Bootnonce, 64-Bit-Sitzung, Sequenz, ACK und Samplezeit. Integer im vereinbarten Netzwerkformat.'),
('Leitungsbudget','2 × 256 Byte × 10 Bit / 921600 = 5,56 ms je 20-ms-Zyklus: 27,8 % reine Sendezeit. Guard-/Schedulerzeiten kommen hinzu. Bei 460800: 11,11 ms / 55,6 %.'),
('Latenz / Puffer','Planungsstart: je Richtung 40 bis 80 ms begrenzter Jitterpuffer. Ziel zusätzlicher Gateway-Abschnitt unter 100 ms im lokalen Ethernettest, separat messen. Kein unbegrenztes Puffern.'),
('Steuerung','HELLO/CAPS, DIAL, CANCEL/HANGUP, MEDIA_MODE, STATUS, P100_OK/FAILED. Request-ID und ACK; nach 200 ms höchstens drei Wiederholungen. Audio nie nachsenden.'),
('Neustart / Ausfall','Gegenseitige Bootnonce-Aushandlung, sitzungsgebundene HMAC und Replayfenster. Leerlaufpoll alle 100 ms; 1 s ohne gültige Antwort meldet Linkfehler. Sitzungswechsel verwirft alte Frames.')
],
'Die Bandbreitenrechnung zeigt Machbarkeit, keinen Hardware-Nachweis. HMAC authentifiziert, verschlüsselt den lokalen Bus aber nicht; Pairing-Schlüssel unabhängig vom WLAN-Verbund verwalten.')
add('05 · Ethernet-SIP und P100',
'RJ45 stellt IP bereit; SIP-Anbieter oder geeignete Telefonanlage vermittelt zur Rufnummer',
[
('Ethernet','W5500 über ESP-IDF-Ethernettreiber als esp_netif/lwIP-Schnittstelle. DHCP als Startprofil; optional statische IPv4, Gateway und DNS.'),
('SIP-Stack','Espressif ESP Media Protocols als Kandidat, Version und Lizenz festschreiben. REGISTER, Digest 401/407, Proxy/Route-Sets, DNS, Ablauf der Registrierung, CANCEL/BYE am gewählten Anbieter verifizieren. [S4]'),
('NAT / Medien','Anbieter mit dokumentiertem SBC/Medienrelay bevorzugen. Symmetrisches RTP und Keepalive nur gemäß Anbieterprofil. STUN allein garantiert keine Funktion hinter CGNAT oder symmetrischem NAT.'),
('Codec / Audio','PCMA 8 kHz / 20 ms als Basis. PCMU nur nach Aushandlung. P100-Töne umgehen AEC, AGC und VAD im Gateway-Rufpfad.'),
('DTMF','Inband-DTMF als erstes Laborprofil. RFC4733/2833 nur separat abgestimmt und bidirektional geprüft; Bibliothek nennt RFC2833. Keine doppelte Aussendung desselben Zeichens. [S4, S5]'),
('Leitstellenprofil','ID, Alarmtypen, A-D/*/#, Ton-/Pausenzeiten, Start-/ACK-/NACK-Regeln und Zeitüberwachung innerhalb geprüfter Grenzen konfigurierbar. Vollständigen Rufweg testen. [S5]'),
('TLS / SRTP','Für WAN vorgesehen, sofern Gegenstelle unterstützt. Bibliotheks-/Speicher-/Providerkompatibilität nachweisen. Zertifikatsprüfung benötigt vertrauenswürdige Zeit; USB-Zeitsetzen bleibt offline möglich.'),
('Duplex','Externer Normalbetrieb zunächst nur mit real geprüftem Vollduplex/AEC. Die bisherigen proprietären PC-PTT-INFO-Nachrichten sind keine Funktion eines normalen SIP-Telefons.')
],
'Halbduplex bleibt explizites Laborprofil. Ein automatischer Halbduplex-Rückfall zur echten Leitstelle braucht eine eigene geprüfte VOX-/Prioritätslogik; diese wird nicht als vorhanden vorausgesetzt.')
add('06 · Mobilfunk: Daten-SIP oder VoLTE',
'4G-Datenverbindung und direkter Mobilfunk-Sprachanruf haben unterschiedliche Voraussetzungen',
[
('A · LTE-Daten + SIP','ESP32 führt SIP/RTP/P100 aus; Modem liefert PPP/IP. Gleiche SIP-Zugangsdaten wie über Ethernet. Daten-SIM/APN und zuverlässiger Medienpfad erforderlich. [S6]'),
('UART-Anbindung','Erster direkter Modemversuch über UART mit RTS/CTS, vorzugsweise 921600 Baud. PPP, Baudrate und Flow-Control belegen. AT parallel zu PPP nur über nachgewiesenes CMUX oder separaten AT-Kanal.'),
('Modemkandidat','SIM7600-Familie als Evaluierungskandidat; ESP-Modem nennt Unterstützung. Regionaler Bestellcode, Firmware, Carrierboard, Pegel und Netzbetreiber bleiben Auswahlpunkte. Ein SIM7600 ist kein 5G-Modem. [S6, S7]'),
('B · VoLTE direkt','ESP32 wählt per AT-Kommandos; Modem führt den Sprachanruf aus. Sprach-SIM, freigegebenes VoLTE-Profil und passender Netzbetreiber erforderlich. Externer SIP-Anbieter entfällt für diesen Weg. [S7]'),
('VoLTE-Audio','Zusätzlicher bidirektionaler PCM- oder abgestimmter Codec-/Analogpfad. PCM-Takt, Rollen, Pegel und Abtastrate sind modemspezifisch; nicht direkt als beliebiges I2S-Modul behandeln.'),
('P100 über VoLTE','DTMF-Erzeugung und Empfang auch A-D sowie Timings über den vollständigen Sprachweg testen. AT-DTMF-Sendefunktion allein beweist weder Empfang noch P100-Kompatibilität.'),
('Zusatzhardware','Modemträger mit SIM, Antenne, passender Burst-Versorgung, Reset/PWRKEY und Pegelanpassung. Für Variante B zusätzlich Audiopfad; Gateway-USB-C bleibt PC-Serviceport.'),
('Empfehlung','Mit Ethernet-SIP beginnen. Danach LTE-Daten-SIP als alternative IP-Anbindung. VoLTE als eigener Backend-Ausbau, falls unabhängiger Rufweg ohne SIP-Anbieter verlangt wird.')
],
'Mobilfunk überbrückt keinen Ausfall des internen WLANs zwischen Sprechstellen und Zentrale. Diese Einschränkung bleibt bis zur Zweidraht-Stationshardware bestehen.')
add('07 · 5G und USB-C-Ressourcen',
'USB-C-Konfiguration bleibt auch bei aktivem Mobilfunk erreichbar',
[
('5G im ersten Versuch','Externes 4G/5G-Router-/Modemgerät mit Ethernet-LAN verwenden. Gateway bleibt SIP-Client am RJ45-Port; Modem-/USB-Treiber werden vom Router übernommen.'),
('Grenze des RJ45-Ports','Ein Gateway mit einem RJ45-Port wird alternativ ans Firmennetz oder an den 5G-Router angeschlossen. Automatische Umschaltung beider Ethernet-Uplinks benötigt geeigneten Dual-WAN-Router oder weitere Schnittstelle.'),
('5G direkt am ESP32','Eigener Entwicklungspfad: konkretes Modul, USB-Komposition, IP-Treiber, Stromspitzen und Firmware prüfen. USB/PCIe bei 5G-Modulen bedeutet nicht automatisch nutzbares UART-PPP. [S8]'),
('Sprache bei 5G-Modulen','Bei RM520N ist VoLTE beispielsweise optional/variantenabhängig. Datenfähigkeit und 5G-Unterstützung sind keine Zusage eines nutzbaren Audio-/Sprachpfads. [S8]'),
('USB-C Basisgateway','Native ESP32-S3-USB-Verbindung als CDC/Serial-JTAG für PC-Konfiguration und Flashen. PC ist Host, Gateway Device. Modem über UART: kein USB-Rollenkonflikt.'),
('USB-Modem später','USB-OTG und USB-Serial-JTAG teilen im ESP32-S3 den internen PHY. Gleichzeitiger USB-Host zum Modem und native PC-USB-Konfiguration funktioniert nicht allein durch eine zweite Buchse. [S9]'),
('Mögliche Erweiterung','Externe USB-UART-Bridge mit eigenem USB-C-Serviceport oder externe PHY-/Hosthardware mit vollständigem Hardwarekonzept. Separate Anschlüsse und VBUS-Schalter; nicht Basisstückliste.'),
('Routerkonfiguration','Gateway-SIP/Rufregeln über Gateway-USB-C. SIM/APN/Router-Firmware am externen Router verwalten. Zentrale USB-Konfiguration des Routers erst mit gesondert implementierter Management-API.')
],
'5G über Ethernet vermeidet im ersten Versuch spezielle ESP32-Modemtreiber. Es ist eine alternative Anbindung, kein fertig spezifiziertes automatisches Dual-WAN.')
add('08 · USB-C-Konfiguration und Diagnose',
'Neue PC-Rolle GATEWAY; Lesen, Prüfen, Speichern und Aktivieren mit eindeutiger Geräteauswahl',
[
('Verbindung','Datenfähiges USB-C-Kabel, Geräte-ID und Rolle GATEWAY. USB-Baudanzeige 115200 ist die CDC-App-Konvention, nicht die RS485-Audiorate.'),
('Netzwerk / SIP','DHCP oder statisch; DNS, Registrar, Domain, Outbound-Proxy, Benutzer/Auth-ID, Passwort, Transport, Zertifikatsprofil, RTP-Ports und Registration/Keepalive.'),
('Rufprofile','Primär-/Ersatzziel, P100-ID, Leitstellenprofil, Ton-/Pausenzeiten, Rufdauer, Testintervall, Retrybudget und erlaubte Rufwege.'),
('Mobilfunk','ethernet_sip / lte_data_sip / lte_volte; optional Ethernet mit LTE-Fallback. APN, SIM-PIN, Authentifizierung und Modemtyp nur bei eingebautem Backend.'),
('Interner Link','RS485-Baudrate, Pairing-Schlüssel und Gegenstellen-ID. Baudänderung nur im Leerlauf, beidseitig bestätigt, mit Rückfall auf vorherigen Wert bei Fehler.'),
('Transaktion','hello, config_get, config_stage, config_validate, config_commit, config_activate. Stage prüft ohne Ruf; Commit speichert versioniert mit CRC/Revision atomar, Aktivierung explizit im Leerlauf.'),
('Geheimnisse','Nur setzen oder ausdrücklich löschen; config_get gibt *_set zurück. Maskierter Export, keine Roh-Authorization in Logs. Lab-NVS allein ist kein Geheimnisschutz gegen physischen Zugriff.'),
('Diagnose','status, link_test, network_test, sip_register_test und log_read. test_call ist ein eigener expliziter Bedienvorgang mit Zielanzeige; niemals automatisch beim Speichern.')
],
'Während aktivem Ruf sind Konfigurationsänderung, Neustart und Update gesperrt. Begrenzte Statusabfragen bleiben möglich. Flashen ist ein eigener Wartungsvorgang.')
add('09 · Versorgung und Fehlerverhalten',
'Rufwegwechsel als neuer Versuch; keine Zusage einer unterbrechungsfreien Gesprächsübergabe',
[
('Gatewayversorgung','Eigener geregelter 5-V-Zweig gemäß Carrierboard. Für Erstversuch geeignetes USB-C-Netzteil oder geprüfte interne Speisung. Kein ungeregeltes 12 V auf Gateway-GPIO/5-V-Eingang.'),
('Modemversorgung','Eigener Burst-Zweig nach Herstelleranforderung. Nicht aus dem 3,3-V-Pin des ESP32 speisen. Strombedarf/Einbrüche am konkreten Träger messen; keine pauschale Versorgung aus PC-USB.'),
('USB / externe Speisung','Für den Tischversuch Versorgung wechseln, bevor ein anderer speisender Anschluss verbunden wird. Gleichzeitiger PC-Service und externer Betrieb erst mit geprüfter Entkopplung, VBUS-Erkennung und Rückspeiseschutz.'),
('Bereitschaft','Interner Link, Ethernet-IP, DNS, SIP-Registrierung, Mobilfunknetz und letzter P100-Test getrennt anzeigen. Ethernet-Link oder SIP-200 allein sind kein vollständiger Rufnachweis.'),
('Fallback','Vor Rufbeginn gesunden erlaubten Weg wählen. Bei Fehler alten Ruf beenden, neue Sitzung und P100 erneut übertragen. Retrybudget und Gesamtzeit im Gateway begrenzen.'),
('Laufendes Gespräch','Keine blinde Umschaltung nur wegen fehlendem OPTIONS. Bei bestätigtem Ruf-/Medienausfall Abbruch und Wiederanwahl gemäß Profil. Neue Sprachfreigabe erst nach P100; verlorene Quittung kann Doppelmeldung verursachen.'),
('Gatewayausfall','Zentrale zeigt Fehler und sperrt externen Rufweg. Lokaler Service bleibt bei intaktem unabhängigem WLAN möglich. Gateway-Status/Heartbeat im vorhandenen SD-Logger erfassen.'),
('Neustart / Zeit','Alte Sitzungen/Audioblöcke nicht wiederverwenden. Neuen Rufbedarf mit Zentrale abstimmen. Uhrzeit per USB oder validierter Synchronisation; monotone Timer unabhängig von RTC.')
],
'Spätere Notstromversorgung muss Gateway, Modem und alle benötigten Router/APs einschließen. Der bestehende V09-Versuch hat dafür noch keinen Nachweis.')
add('10 · Umsetzung und Abnahmekriterien',
'Firmware-Portierung, echte Peripherie und Leitstellenkompatibilität getrennt prüfen',
[
('A · RS485-Prototyp','Neue Transportbibliothek in Zentrale/Gateway. 60 min bidirektionale 20-ms-Frames unter Display-/SD-/WLAN-Last; keine Kollision, begrenzte Puffer, keine doppelte Ausführung bestätigter Befehle. Turnaround messen.'),
('B · PC-Simulator','Gateway über RJ45 zur PC-Testleitstelle. P100 1/2/3, A-D, ACK/NACK, Timeout, Besetzt und Abbruch. Zentrale erzeugt im Gateway-Modus keine eigenen P100-Töne.'),
('C · USB / Speicher','Neue PC-Rolle; Validierung, maskierte Geheimnisse, abgebrochene Speicherung, Schema-Migration und Stromausfall. Statusabfragen während Sprache ohne Aussetzer.'),
('D · SIP-Anbieter','Realen Registrar, DNS, Auth, Record-Route, NAT-/Medienrelay, Anrufende und Zertifikatsfälle prüfen. Anbieter/Testziel zuerst festlegen; Featureliste ersetzt keinen Laufzeittest.'),
('E · Akustik','Full-Duplex/Doppelsprechen mit beiden V09-Stationen und ausdrücklicher Konferenz. Software-AEC-Flags sind kein Echoqualitätsnachweis. Halbduplex extern separat entwickeln.'),
('F · Mobilfunk','Zuerst LTE-Daten-SIP: PPP, UART-Flow-Control, Netzabbruch, LAN-Ausfall. VoLTE-Audio/P100 separat; 5G-Router als eigener Ethernetfall. Keine Übertragung auf andere Modulfirmware ohne Test.'),
('G · Fehler / Wiederanlauf','RS485 abziehen, Modem/Bordnetz neu starten, Registrierung verlieren, SD fehlen lassen, Ziel nicht quittieren lassen. Sprachweg bleibt in jeder P100-Fehlerphase stumm.'),
('Messdaten','Paket-/CRC-/Authfehler, verlorene Audioframes, p95/p99-Latenz, CPU, interner Heap/PSRAM, maximale Queuefüllung, Versorgung und Neustartgründe. Grenzwerte vor Hardwarefreigabe festlegen.')
],
'Geliefert: Architektur- und Integrationskonzept. Noch offen: Gateway-Firmware, PC-GUI-Erweiterung, freigegebener Schaltplan und Messergebnisse. V09-Bestandsdateien bleiben erhalten.')
add('11 · Beschaffung und offene Festlegungen',
'Basispaket überschaubar halten; Optionen anhand der konkreten Schnittstelle auswählen',
[
('Basis Ethernet','1 × ESP32-S3-ETH ohne Kamera/PoE ausreichend; 1 × RS485-Baugruppe, 1 × USB-C-Datenkabel, RJ45-Kabel, geeignete 5-V-Versorgung und kurze RS485-Leitung mit Bezug.'),
('Optional LTE-Daten','Regionaler Modemträger mit SIM-Slot, LTE-Antenne, UART/RTS/CTS, Versorgung und Pegelanpassung. Daten-SIM/APN. Kein Audio-Codec für Daten-SIP erforderlich.'),
('Optional LTE-VoLTE','Sprachfähiger Modem-/Firmware-/Tarifverbund und zugänglicher bidirektionaler Audiopfad. Zusätzlich PCM-Anpassung oder Codec/Analogkopplung; erst nach Modemauswahl dimensionieren.'),
('Optional 5G','Externes 4G/5G-Gerät mit Ethernet-LAN. Dual-WAN nur bei entsprechendem Gerät. Keine direkte RM520N-USB-Anbindung in der Basisstückliste.'),
('Vor Umsetzung klären','Ziel-Leitstelle/P100-Profil; SIP-Anbieter/PBX und Medienrelay; Modem/Carrierboard; Firmen-Firewall und DNS; erforderliche Rückrufannahme; gewünschte Redundanz.'),
('Rückrufannahme','V0.1 startet ausgehende Rufe und nimmt keinen ungeprüften externen Sprachanruf an. Falls Leitstelle Rückrufe verlangt, authentisierte Annahme, Zuordnung und Sprachfreigabe gesondert spezifizieren.'),
('Erste Bauentscheidung','Empfohlen: Ethernet-Gateway plus RS485, dann USB-Tool und Simulatorprüfung, anschließend LTE-Daten als Option. Direkter VoLTE-Pfad und direkte 5G-Integration gesondert.'),
('Kosten / Reife','Keine unbelegten Tagespreise/Lieferzusagen. Bestellcodes und Trägerrevision vor Warenkorb prüfen. Versuchsaufbau, keine freigegebene Serien-/Notrufanlage.')
],
'Die geplanten 10BASE-T1L/SPoE-Stationsstrecken bleiben eigener Ausbau. Die RS485-Verbindung zum Gateway ersetzt diese Stationshardware nicht.')
sources=[
('P1 · Projektbasis','output/aufbau_touch_v09/Aufbauanleitung_NotrufLabor_V09.pdf, 6 Seiten, vom Nutzer ausdrücklich benannt.'),
('P2 · Softwarestand','docs/SOFTWARE_V09.md; firmware/src/main.cpp; firmware/include/device_config.h und sip_lite.h. Direkt-IP-SIP ohne Provideranmeldung.'),
('S1 · Gatewayboard','https://docs.waveshare.com/ESP32-S3-ETH und https://www.waveshare.com/wiki/ESP32-S3-ETH'),
('S2 · Touchboard','https://docs.waveshare.com/ESP32-S3-Touch-LCD-4.3B und vorhandener central_schematic.pdf'),
('S3 · UART / RS485','https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/uart.html'),
('S4 · SIP-Kandidat','https://github.com/espressif/esp-adf-libs/blob/master/esp_media_protocols/docs/en/SIP_README.md'),
('S5 · P100','https://www.2n.com/en-GB/faqs/Functionality-of-the-P100-Protocol-in-2N-Lift-Products-kA05x000000XjzICAS'),
('S6 · PPP / Modem','https://github.com/espressif/esp-protocols/blob/master/docs/esp_modem/en/README.rst'),
('S7 · LTE / VoLTE','https://www.simcom.com/product/SIM7600.html'),
('S8 · 5G','https://www.quectel.com/product/5g-rm520n-series/ und RM520N Series Specification V1.5'),
('S9 · USB-PHY','https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/usb_host.html')]
pages=[]
p=Page('VoIP-Gateway V0.1 · Ergänzung zum Aufbau V09','ESP32 Nr. 4 | RJ45 oder Mobilfunk | USB-C-Konfiguration | Architekturkonzept vom 12.12.2026')
pages.append(p)
p.box(45,170,380,215,'SPRECHSTELLEN','Fahrkorb + Maschinenraum<br/>AMOLED 1.32, Mikrofon, AEC<br/>Bestehender WLAN-Verbund',BLUE,'speaker')
p.box(590,170,420,215,'ZENTRALE 4.3B','Touch, RTC, SD, I/O<br/>Lokaler Service / Konferenz<br/>Bestehende Anlagensteuerung',BLUE,'cpu')
p.box(1175,170,380,215,'GATEWAY Nr. 4','ESP32-S3-ETH<br/>SIP / RTP / P100<br/>USB-C zum Service-PC',GREEN,'cpu')
wire(p,425,280,590,280,'WLAN',BLUE)
wire(p,1010,280,1175,280,'RS485',BLUE)
p.box(45,500,450,240,'A · ETHERNET-SIP','RJ45 ins Firmennetz<br/>SIP-Anbieter / Telefonanlage<br/>Externe Notrufleitstelle',GREEN)
p.box(575,500,450,240,'B · LTE-DATEN-SIP','UART-PPP zum 4G-Modem<br/>SIP bleibt im ESP32<br/>Alternativer IP-Rufweg',PURPLE)
p.box(1105,500,450,240,'C · VoLTE DIREKT','AT-Steuerung + Audiopfad<br/>Modem führt Sprachanruf aus<br/>Kein externer SIP-Anbieter nötig',PURPLE)
p.line([(1365,385),(1365,445),(270,445),(270,500)],GREEN,3,arrow=True)
p.line([(800,445),(800,500)],PURPLE,3,arrow=True)
p.line([(1330,445),(1330,500)],PURPLE,3,arrow=True)
p.para(60,790,1460,'<b>5G-Option:</b> Für den ersten Versuch externer 5G-Router am RJ45-Port. Direkte 5G-USB-Anbindung ist eine eigene Entwicklungsstufe. USB-C des Gateways bleibt die PC-Serviceverbindung.',23)
p.note(940,'Empfehlung: Ethernet-SIP und RS485 zuerst. Die Zentrale bleibt für beide Sprechstellen verantwortlich. Gateway-Firmware, RS485-Medienprotokoll und USB-GUI müssen neu entwickelt werden.')
for sec in sections:
    p=Page(sec['title'],sec['subtitle']);pages.append(p)
    end=p.table(45,150,[355,1155],['Bereich','Festlegung / Entwicklungsaufgabe'],[(a,escape(b)) for a,b in sec['rows']],19)
    p.note(max(940,end+15),escape(sec['note']))
p=Page('12 · Quellen und nachvollziehbare Grundlage','Projektbezug und Herstellerdokumentation | Stand der Prüfung: 12.12.2026');pages.append(p)
p.table(45,145,[310,1200],['Referenz','Quelle'],[(a,escape(b)) for a,b in sources],17)
p.note(990,'Architekturentscheidungen, Zeitbudgets und Abnahmeziele sind Planungsfestlegungen. Herstellerquellen belegen Bauteil-/SDK-Eigenschaften, nicht die Funktion des noch zu entwickelnden Gesamtgateways.')
config={
'schema':'notruf-gateway-concept-0.1','example_only':True,
'gateway':{'device_name':'Notruf-Gateway','backend':'ethernet_sip','fallback':'disabled'},
'ethernet':{'ipv4_mode':'dhcp'},
'central_link':{'transport':'rs485','baud':921600,'format':'8N1','pair_key_set':False},
'sip':{'registrar':'sip.example.invalid','domain':'example.invalid','auth_id':'LAB-ONLY','password_set':False,'transport':'tls','port':5061,'media_policy':'profile_specific','outbound_proxy':'sbc.example.invalid'},
'p100':{'id':'12345678','profile':'lab_2n_inband','tone_ms':100,'gap_ms':100},
'calls':{'primary':'sip:test@example.invalid','secondary':'','max_duration_s':180,'total_attempts':3,'test_interval_min':0},
'cellular':{'modem':'not_selected','apn':'','sim_pin_set':False},
'usb':{'role':'GATEWAY','secrets_readback':False,'writes_during_call':False}}
fence=chr(96)*3
md=[
'# VoIP-/Mobilfunk-Gateway als Ergänzung zum Notruf-Labor V09','',
'Version 0.1 | 12.12.2026 | Architektur- und Integrationskonzept; noch keine implementierte Gateway-Firmware.','',
'## Entscheidung','',
'Ein viertes ESP32-S3-Gerät übernimmt den externen Rufweg. Die Touch-Zentrale bleibt Anlagensteuerung. Ihre vorhandene RS485-Schnittstelle verbindet sie mit dem Gateway. Für Ethernet ist ESP32-S3-ETH ein Evaluierungskandidat. LTE-Daten-SIP, direkter VoLTE-Ruf und externer 5G-Router sind getrennte Optionen.','',
fence+'mermaid','flowchart LR',
' F["Fahrkorb AMOLED 1.32"] <-->|WLAN| Z["Zentrale 4.3B: Mix-minus, RTC, SD, I/O"]',
' M["Maschinenraum AMOLED 1.32"] <-->|WLAN| Z',
' Z <-->|"RS485: Audio + Steuerung"| G["ESP32 Nr. 4: SIP / RTP / P100"]',
' U["Service-PC"] <-->|"USB-C: Konfiguration"| G',
' G --> E["RJ45 / SIP-Anbieter oder PBX"]',
' G --> D["4G-Datenmodem: UART-PPP / SIP"]',
' G --> V["VoLTE: AT + bidirektionales Audio"]',
' E --> L["Externe Notrufleitstelle"]',' D --> L',' V --> L',fence,'',
'Das Gateway benötigt keinen eigenen Mikrofon-/Lautsprecheranschluss. Ein zusätzlicher Codec wird nur für einen entsprechend ausgewählten Modem-Sprachpfad benötigt. Die bisherige V09-Verdrahtung wird nicht ersetzt.','']
for sec in sections:
    md+=['## '+sec['title'],'',sec['subtitle'],'','| Bereich | Festlegung |','| --- | --- |']
    md+=['| '+a.replace('|','/')+' | '+b.replace('|','/')+' |' for a,b in sec['rows']]
    md+=['',sec['note'],'']
md+=['## USB-Protokoll: Beispielablauf','',
'Diese Befehle sind Konzeptentwürfe und werden von V09 noch nicht unterstützt. JSON pro Zeile, maximal 4096 Byte; Antwort mit gleicher Request-ID. Binäre RS485-Audioframes sind ein anderes Protokoll.','',
fence+'json',
'{"id":1,"cmd":"hello"}',
'{"id":2,"cmd":"config_get"}',
'{"id":3,"cmd":"config_stage","expected_revision":0,"config":{"gateway":{"backend":"ethernet_sip"},"ethernet":{"ipv4_mode":"dhcp"},"p100":{"id":"12345678"}}}',
'{"id":4,"cmd":"config_validate"}',
'{"id":5,"cmd":"config_commit","expected_revision":0}',
'{"id":6,"cmd":"config_activate","revision":1}',
'{"id":7,"cmd":"status"}',fence,'',
'Jede Stage beginnt mit einer Kopie der aktiven Konfiguration. Revision schützt vor konkurrierenden Änderungen. Commit bestätigt die neue persistente Revision, Activate übernimmt sie nur ohne aktiven Ruf. Ein Neustart vor erfolgreichem Commit erhält die vorherige gültige Konfiguration. Ein gespeicherter, noch nicht aktivierter Stand wird angezeigt und nicht stillschweigend aktiv geschaltet. A/B-Slots und geprüfte Aktivierungsmarkierung sind zu implementieren.','',
'Geheimnisse separat als Set-/Clear-Operation behandeln; leere Formularfelder ändern sie nicht. Export enthält nur *_set-Flags. Testanrufe, Registrierungstests und Diagnose senden ausschließlich nach explizitem Befehl; Aktivieren oder Lesen erzeugt keinen Anruf. Vor jeder Änderung zeigt die PC-App COM-Port, Geräte-ID und Rolle.','',
'## RS485-Details und überprüfbare Rechnung','',
'- Zielprofil: 50 Buszyklen/s. Request und Antwort jeweils maximal 256 Byte einschließlich Framing. 40 Byte Header + 192 Payload + 16 HMAC + 4 CRC = 252 Byte. COBS benötigt höchstens 2 weitere Byte plus 1 Trennbyte: 255 Byte.',
'- Header in Byte: Magic 4, Version 1, Typ 1, Flags 2, Länge 2, reserviert 2, Bootnonce 8, Sitzung 8, Sequenz 4, ACK 4, Samplezeit 4 = 40.',
'- Audioblock: 8000 Samples/s × 0,020 s × 1 Byte = 160 Byte. Zwei Richtungen ergeben 128 kbit/s reines PCMA-Audio; Start-/Stopbits, Header und Pausen kommen hinzu.',
'- 512 Byte × 10 / 921600 = 5,556 ms; bei 460800 = 11,111 ms; bei 115200 = 44,444 ms. Letzteres überschreitet schon ohne Guardzeiten den 20-ms-Zyklus.',
'- Senderichtung erst nach vollständig gesendetem letzten Stopbit wechseln. Automatische Umschaltung der 4.3B-Zentrale nicht durch konkurrierende DE-Steuerung ersetzen. Gateway-DE und Guardzeit am Transceiver messen.',
'- CRC verwirft beschädigte Frames; HMAC prüft Herkunft. Bootnonces gegenseitig in HELLO/CAPS bestätigen; Sitzungsschlüssel aus langem Pairing-Schlüssel und beiden Nonces ableiten. Alte Sitzungen, doppelte Sequenzen und fremde Gegenstellen verwerfen.',
'- Kontrollnutzlast als definierte binäre TLVs, nicht unbeschränktes JSON auf dem Audiobus. Audioframes bei Verlust durch kurze Stille/vereinbarte PLC ersetzen; nie nachsenden. Keine blockierende Logausgabe im Audio-/UART-Pfad.','',
'## Firmware und Speicher','',
'Gateway als eigenes Projekt, beispielsweise firmware_gateway/, mit ESP-IDF und festgeschriebenen Komponenten. Zentrale bekommt Transportadapter und external_mode; AEC-Bibliothek und Stationsformat V09 nicht ungeprüft verändern. PC-App erhält Rolle GATEWAY.','',
'Module: central_link, call_controller, sip_backend, cellular_ppp_backend, volte_audio_backend, p100_engine, media_bridge, usb_config, config_store und diagnostics. Echtzeitpfade nutzen vorab begrenzte Ringpuffer und geeignete interne Treiber-/DMA-Puffer. SIP-/TLS-Daten gegebenenfalls PSRAM. Priorität für Audio/Rufsteuerung vor Diagnose. Gateway benötigt keine SD-Karte für den Rufpfad. RAM/CPU inklusive TLS nachmessen, Protokollbenchmarks nicht als Gesamtbedarf übernehmen.','',
'Die vorhandene sip_lite.h ist absichtlich auf direkten PC-Peer beschränkt: keine Anmeldung, kein NAT, Max-Forwards 1. Sie wird nicht durch wenige Parameter zum Internet-Providerclient. Vollständigen SIP-Stack separat anbinden. P100-Format-/Codec-Kern nach unabhängigem Test wiederverwenden.','',
'x-notruf-INFO-Erweiterungen dienen dem PC-Labor. Gateway übersetzt lokale Freigabe/Medienstatus und verlangt sie nicht von einer normalen externen SIP-Gegenstelle. Für Full-Duplex bleibt die reale AEC-Abnahme erforderlich. Für externes Halbduplex Sprechumschaltung eigens definieren.','',
'## Konfigurationsbeispiel','',
'Maskiertes, nicht lauffähiges Planungsbeispiel; example.invalid ist kein Rufziel. Es wird nicht automatisch in ein Gerät geschrieben.','',fence+'json',json.dumps(config,ensure_ascii=False,indent=2),fence,'',
'## Quellen und Status','',
'Projektbasis lokal gelesen, Herstellerquellen am 12.12.2026 geprüft. Die Funktionen sind an der konkret gewählten Version und Hardware zu bestätigen.','']
md+=['- **'+key+'**: '+value for key,value in sources]
md+=['','## Ergebnis / nächste technische Entscheidung','',
'Erster Bauumfang: ESP32-S3-ETH + RS485-Transceiver + USB-C-Konfiguration; externe SIP-Verbindung zuerst zum PC-Simulator und dann zum festgelegten Anbieter. Modemauswahl getrennt anhand Backend und SIM-/Netzanforderungen. Erst nach RS485-Lasttest und externer P100-Abnahme Hardware und Grenzwerte freigeben.','',
'Ausschließlich neue Konzeptunterlagen erstellt; vorhandene Firmware, Windows-Anwendung und Kundenkonzepte nicht verändert.','']
(ROOT/'docs/GATEWAY_KONZEPT_V01.md').write_text('\n'.join(md),encoding='utf-8')
(OUT/'Konfigurationsbeispiel_V01.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
pdf=export(OUT,'VoIP_Mobilfunk_Gateway_Konzept_V01.pdf',pages,'Gateway-Konzept V0.1 | Planung / Ergänzung zu Aufbau V09')
r=PdfReader(pdf)
assert len(r.pages)==13
assert all(len(p.extract_text() or '')>200 for p in r.pages)
assert 40+192+16+4+3<=256
assert 2*256*10/921600<.020
assert 2*256*10/115200>.020
report={'version':'0.1','status':'concept_only','pages':len(r.pages),'base':'output/aufbau_touch_v09/Aufbauanleitung_NotrufLabor_V09.pdf','changes_to_existing_firmware':False,'rs485_budget_ms':round(2*256*10/921600*1000,3),'files':{}}
for f in [pdf,ROOT/'docs/GATEWAY_KONZEPT_V01.md',OUT/'Konfigurationsbeispiel_V01.json']:
    report['files'][str(f.relative_to(ROOT))]={'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
(OUT/'Pruefung_V01.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'pdf':str(pdf),'pages':len(r.pages),'markdown':str(ROOT/'docs/GATEWAY_KONZEPT_V01.md'),'rendered_pages':len(list((OUT/'seiten').glob('*.png')))},ensure_ascii=False))

