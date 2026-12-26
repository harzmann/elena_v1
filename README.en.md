# ELENA – Elevator Network Assistent

## Project description

ELENA is a development project for elevator emergency calls, voice communication, networking and installation analytics. It combines a central unit, intercom stations, optional I/O and cellular modules, a Pico elevator simulator and a web control centre. “Elevator Network Assistent” is the project's product name.

This repository contains KiCad schematics and PCB layouts, A3 documents, enclosure and installation designs, interactive 3D views, firmware, laboratory software and the web control centre. Each component has its own revision. The production hardware design, Waveshare laboratory setup and simulator are separate development stages. Passing CAD or software checks does not approve safety-related elevator operation. Physical fit, acoustics, EMC and system acceptance remain subject to the respective test reports.

[Deutsch](README.md) · [ChangeLog](CHANGELOG.md) · [3D views](https://harzmann.github.io/elena_v1/) · [Web control centre pilot](https://elena.fleeton.info/)

Download offline HTML files and open them locally in a browser; their 3D resources are embedded.

## Firmware status: Pi107f Ethernet Mini beta – development paused

**Pi107f Ethernet is the only approved Mini beta** (`0.13.5-w5500-fix109`, ESP32-S3 Mini with W5500, **4 MHz SPI**). Approval applies to the unchanged tested binary, build `831b5282a90042ccdf6b3b8304cd3b0074b9add1e848490221c73a79df33e4ee`.

[Download Mini beta](output/firmware_beta/Pi107f_Ethernet_Beta.zip) · [Setup and approval scope](output/firmware_beta/README.md) · [Machine-readable status](FIRMWARE_STATUS.json) · [All other firmware: test archive](output/archive/firmware_tests/README.md).

**All other firmware versions are archived test versions and are not approved**, including WLAN, SIP/reference, diagnostic and earlier central/cabin variants. Sources and historical downloads remain traceable; a version number or successful build does not confer approval. Rebuilding the current development tree does not automatically reproduce the approved Pi107f beta.

**Further firmware development is paused until an SPE prototype for both central and cabin units is available.** No firmware optimization or new firmware build is performed for this freeze. Existing evidence covers synthetic voice/network and restart tests; it does not establish acoustic/AEC or production acceptance.

## PCB variants: Standard JLCPCB and Premium

**Standard JLCPCB** is the current four-copper-layer OPT-05 revision for the central unit, COP-E, COP-XE and 4G/LTE. It uses mechanical vias starting at 0.30 mm drill, two-sided soldermask tenting and normal SMT assembly; individual process confirmation is not a design prerequisite. Both COP variants receive power centrally through SPE; the external 55 V converter is documented and included separately in the cost model.

[Current A3 documents and manufacturing data](output/elena_kosten_v05/README.md) · [Complete ZIP package](output/elena_kosten_v05/ELENA_OPT05_Gesamtpaket.zip) · [Standard manufacturing parameters](output/elena_kosten_v05/Standardfertigung.md) · [Cost model for 25 assembled units each](output/elena_kosten_v05/Kalkulation/README.md) · [Native KiCad sources](hardware/elena_kosten_v05/KiCad/). The linked technical dossier is in German.

**Premium** identifies the previous six-layer designs: PROTO-04 for the central unit and COP-XE, and SMT-04 for COP-E. I/O and BoTouch retain their respective existing revisions. Their own revision, power and manufacturing requirements still apply; these variants are not interchangeable fabrication sets. Linked enclosure images and 3D viewers show their stated earlier revisions and do not automatically represent OPT-05 component placement.

| Component | Standard JLCPCB – four layers | Premium – previous six layers |
|---|---|---|
| Central unit | [A3 documents and manufacturing data](output/elena_kosten_v05/Zentrale/) | [PROTO-04: sources and verification](output/elena_prototyp_v04/Zentrale/Fertigungsdaten/Export_Audit.json) |
| COP-E | [A3 documents and manufacturing data](output/elena_kosten_v05/COP-E/) | [SMT-04: KiCad](hardware/elena_smt_v04/KiCad/E/) |
| COP-XE | [A3 documents and manufacturing data](output/elena_kosten_v05/COP-XE/) | [PROTO-04: sources and verification](output/elena_prototyp_v04/COP-XE/Fertigungsdaten/Export_Audit.json) |
| 4G/LTE | [A3 documents and manufacturing data](output/elena_kosten_v05/4G-LTE/) | No six-layer version; [older four-layer design](hardware/elena_prototyp_v04/KiCad/M/) |
| Standard intercom – BoTouch | No OPT-05 variant yet | [Six-layer main PCB and two-layer microphone PCB](hardware/elena_sprechstelle_v01/README.md) |
| 8/8 DI/DO | No OPT-05 variant yet | [Six-layer design](hardware/elena_v02/KiCad/I/) |

“Standard intercom” denotes the BoTouch form factor; “Standard JLCPCB” denotes the manufacturing variant. Native ERC/DRC, unconnected items and schematic parity each report zero findings for all four OPT-05 components. CAD checks do not replace functional and physical prototype qualification. Previous prototype and series revisions remain archived in their respective hardware and output directories.

## ELENA central unit

ESP32-based central unit with RJ45 Ethernet and the intended SIP emergency call connection. The production design connects intercom stations through 10BASE-T1L SPE with central power delivery. USB-C and RJ45 are located along the bottom left edge next to the screw terminals. BOPLA CombiNorm Control enclosures are intended; I/O and LTE use separate DIN-rail modules.

| Document | Link |
|---|---|
| Interactive 3D and exploded view | [Central unit in the browser](https://harzmann.github.io/elena_v1/?model=Z) · [Offline viewer](output/elena_v02/ELENA_Explosionszeichnung_Interaktiv.html?model=Z) |
| Schematic | [Standard JLCPCB – 4 layers, A3](output/elena_kosten_v05/Zentrale/ELENA_Zentrale_Stromlaufplan_A3_OPT05.pdf) · [Premium – 6 layers, A3](output/elena_prototyp_v04/Zentrale/ELENA_Zentrale_Stromlaufplan_A3_PROTO04.pdf) |
| PCB layout | [Standard JLCPCB – 4 layers, A3](output/elena_kosten_v05/Zentrale/ELENA_Zentrale_Layout_A3_OPT05.pdf) · [Premium – 6 layers, A3](output/elena_prototyp_v04/Zentrale/ELENA_Zentrale_Layout_A3_PROTO04.pdf) |
| Product views | [Product image](output/elena_v02/Bilder/Zentrale_Produktbild.png) · [Connector detail](output/elena_v02/Bilder/Zentrale_Anschluesse_Detail.png) · [A3 product views](output/elena_v02/PDF/ELENA_Produktbilder_Ansichten_A3.pdf) |
| Sources and verification | [Standard JLCPCB – KiCad](hardware/elena_kosten_v05/KiCad/Z/) · [Premium – KiCad PROTO-04](hardware/elena_prototyp_v04/KiCad/Z/) · [Premium – verification](output/elena_prototyp_v04/Zentrale/Fertigungsdaten/Export_Audit.json) |

**Premium:** fully routed six-layer PROTO-04 revision with SPE Class 14. Its [fabrication data and verification reports](output/elena_prototyp_v04/Zentrale/Fertigungsdaten/Export_Audit.json) document that revision. Product and enclosure views above still show V02/V03.

## ELENA intercom stations

### COP-E

Intended to replace a 2N 919640E when used with the ELENA central unit. The microphone and yellow/green LEDs are fitted directly to the PCB; using the LEDs requires light pipes. The VISATON K50FL speaker is secured in a two-piece PCB-mounted basket and connected by short permanent soldered wires. The emergency call button and emergency light are positioned separately near the floor and door buttons.

| Document | Link |
|---|---|
| Interactive 3D and exploded view | [COP-E](https://harzmann.github.io/elena_v1/cop/e/) · [Installation view](https://harzmann.github.io/elena_v1/cop/e/?mode=installation) · [Offline file](output/elena_cop_v02/ELENA_COP_E_Interaktiv.html) |
| Schematic | [Standard JLCPCB – 4 layers, A3](output/elena_kosten_v05/COP-E/ELENA_COP-E_Stromlaufplan_A3_OPT05.pdf) · [Premium – 6 layers, A3](output/elena_smt_v04/SMT4_PDF/ELENA_COP-E_Stromlaufplan_A3_SMT04.pdf) |
| PCB layout | [Standard JLCPCB – 4 layers, A3](output/elena_kosten_v05/COP-E/ELENA_COP-E_Layout_A3_OPT05.pdf) · [Premium – 6 layers, A3](output/elena_smt_v04/SMT4_PDF/ELENA_COP-E_Layout_A3_SMT04.pdf) |
| Product views | [Product image](output/elena_cop_v02/Bilder/E/Produktbild.png) · [Mechanical drawings, views and printable explosion – A3](output/elena_cop_v02/PDF/ELENA_COP_E_Mechanik_A3_V02.pdf) |
| Sources and verification | [Standard JLCPCB – KiCad](hardware/elena_kosten_v05/KiCad/E/) · [Premium – KiCad SMT-04](hardware/elena_smt_v04/KiCad/E/) · [Premium – verification](output/elena_smt_v04/SMT4_Release/Pruefuebersicht.json) · [V02 mechanics and limitations](hardware/elena_cop_v02/README.md) |

### COP-XE

Intended to replace a 2N 919640XE. Its previous Premium six-layer PCB uses the same SPE connection and central power delivery as COP-E, with remotely connected speaker, microphone and LEDs. The external acoustic component positions shown are installation examples.

| Document | Link |
|---|---|
| Interactive 3D and exploded view | [COP-XE](https://harzmann.github.io/elena_v1/cop/xe/) · [Installation view](https://harzmann.github.io/elena_v1/cop/xe/?mode=installation) · [Offline file](output/elena_cop_v02/ELENA_COP_XE_Interaktiv.html) |
| Schematic | [Standard JLCPCB – 4 layers, A3](output/elena_kosten_v05/COP-XE/ELENA_COP-XE_Stromlaufplan_A3_OPT05.pdf) · [Premium – 6 layers, A3](output/elena_prototyp_v04/COP-XE/ELENA_COP-XE_Stromlaufplan_A3_PROTO04.pdf) |
| PCB layout | [Standard JLCPCB – 4 layers, A3](output/elena_kosten_v05/COP-XE/ELENA_COP-XE_Layout_A3_OPT05.pdf) · [Premium – 6 layers, A3](output/elena_prototyp_v04/COP-XE/ELENA_COP-XE_Layout_A3_PROTO04.pdf) |
| Product views | [Product image](output/elena_cop_v02/Bilder/XE/Produktbild.png) · [Mechanical drawings, views and printable explosion – A3](output/elena_cop_v02/PDF/ELENA_COP_XE_Mechanik_A3_V02.pdf) |
| Sources and verification | [Standard JLCPCB – KiCad](hardware/elena_kosten_v05/KiCad/XE/) · [Premium – KiCad PROTO-04](hardware/elena_prototyp_v04/KiCad/XE/) · [Premium – verification](output/elena_prototyp_v04/COP-XE/Fertigungsdaten/Export_Audit.json) · [V02 mechanics and limitations](hardware/elena_cop_v02/README.md) |

The Premium revisions are COP-E SMT-04 and COP-XE PROTO-04; their own verification reports apply. The illustrated V02 mechanical design has a nominal CAD module envelope of **65 × 130 × 23.6 mm**, within the 65 × 130 × 24 mm target. Mating connectors, cable bends, front light pipes and external XE acoustics require additional installation space. Confirmed direct replacement requires comparison with original hardware samples. [V01 archive](hardware/elena_cop_v01/).

### Standard – BOPLA BoTouch

Intercom station in the BOPLA 78010505.S2 enclosure, using a physical emergency call button and a small OLED status display. Main and microphone PCBs are separate. No additional five-inch touch display is specified.

| Document | Link |
|---|---|
| Interactive 3D and exploded view | [Standard intercom station](https://harzmann.github.io/elena_v1/sprechstelle/) · [Offline file](output/elena_sprechstelle_v01/ELENA_Sprechstelle_Interaktiv.html) |
| Schematic | [Premium – Standard station – A3 PDF](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Stromlauf_A3_V01.pdf) |
| PCB layouts | [Premium – Main and microphone PCBs – A3 PDF](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Layout_A3_V01.pdf) |
| Product views | [Product image](output/elena_sprechstelle_v01/Bilder/Produktbild.png) · [A3 product views](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Produktbilder_A3_V01.pdf) · [Mechanics](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Mechanik_A3_V01.pdf) · [Printable explosion](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Explosion_A3_V01.pdf) |
| Sources and verification | [KiCad, assembly and test reports](hardware/elena_sprechstelle_v01/) |

S-V01: both boards fully routed, with ERC/DRC reporting no errors, warnings, unconnected items or schematic mismatches. Physical hardware and system acceptance remain required.

## ELENA 4G/LTE gateway

The current Standard JLCPCB OPT-05 expansion uses a Quectel EC200U-EU (LTE Cat 1, intended VoLTE call path) over UART/PCM. The earlier four-layer PROTO-04 revision remains linked as an archive. The production module uses a separate DIN-rail enclosure. The additional ESP32 VoIP/cellular gateway for the laboratory setup is documented as a separate integration concept; its firmware status differs from the routed LTE PCB design.

| Document | Link |
|---|---|
| Interactive 3D and exploded view | [4G/LTE module](https://harzmann.github.io/elena_v1/?model=M) |
| Schematic | [Standard JLCPCB – OPT-05, A3](output/elena_kosten_v05/4G-LTE/ELENA_4G-LTE_Stromlaufplan_A3_OPT05.pdf) · [Archive – previous 4 layers, A3](output/elena_prototyp_v04/4G-LTE/ELENA_4G-LTE_Stromlaufplan_A3_PROTO04.pdf) |
| PCB layout | [Standard JLCPCB – OPT-05, A3](output/elena_kosten_v05/4G-LTE/ELENA_4G-LTE_Layout_A3_OPT05.pdf) · [Archive – previous 4 layers, A3](output/elena_prototyp_v04/4G-LTE/ELENA_4G-LTE_Layout_A3_PROTO04.pdf) |
| Product views | [Product image](output/elena_v02/Bilder/LTE_Produktbild.png) · [Open enclosure](output/elena_v02/Bilder/LTE_Offen.png) · [A3 product views](output/elena_v02/PDF/ELENA_Produktbilder_Ansichten_A3.pdf) |
| Sources and concept | [Standard JLCPCB – KiCad](hardware/elena_kosten_v05/KiCad/M/) · [Archive – KiCad](hardware/elena_prototyp_v04/KiCad/M/) · [Archive – verification](output/elena_prototyp_v04/4G-LTE/Fertigungsdaten/Export_Audit.json) · [Laboratory gateway concept](docs/GATEWAY_KONZEPT_V01.md) |

Native CAD checks document no errors or unconnected items. This alone does not demonstrate a working physical VoLTE/SIP voice connection.

## ELENA 8/8 DI/DO expansion

Eight **5–30 V** inputs, eight protected high-side outputs and channel LEDs. **Each output individually selects 5, 12 or 24 V.** Separate CombiNorm Control DIN-rail module.

| Document | Link |
|---|---|
| Interactive 3D and exploded view | [8/8 DI/DO](https://harzmann.github.io/elena_v1/?model=I) |
| Schematic | [Premium – I/O board – A3 PDF](output/elena_v02/PDF/ELENA_IO_Board_Stromlauf_A3_V02.pdf) |
| PCB layout | [Premium – I/O board – A3 PDF](output/elena_v02/PDF/ELENA_IO_Board_Layout_A3_V02.pdf) |
| Product views | [Product image](output/elena_v02/Bilder/IO_Produktbild.png) · [Open enclosure](output/elena_v02/Bilder/IO_Offen.png) · [A3 product views](output/elena_v02/PDF/ELENA_Produktbilder_Ansichten_A3.pdf) |
| Sources and verification | [KiCad](hardware/elena_v02/KiCad/I/) · [Routing V03 and manufacturing requirements](hardware/elena_v02/STATUS.md) |

Fully routed conventional six-layer design, with native ERC/DRC reporting no errors, warnings, unconnected items or schematic mismatches. Current capability and switching behaviour require physical qualification.

## Pico elevator simulator

Autonomous simulator for five landings, travel, doors, calls, loads and fault profiles. The current wireless target is **Pico 2 W / RP2350 with Waveshare Pico-LCD-1.3**, SD card and DS3231 RTC. V1.5 adds direct HTTPS telemetry to the ELENA web control centre, a Windows configuration tool on the USB SD volume, and ELENA splash screen/application branding. The Pico-H/SH1107 target remains a separate variant without Wi-Fi.

- [Sources, build and operation](simulator_rp2040/README.md) · [Changes](simulator_rp2040/CHANGELOG.md)
- [Pico 2 W wiring](simulator_rp2040/docs/PICO2W_LCD.md) · [Wi-Fi and ELENA setup](simulator_rp2040/docs/ELENA_WLAN.md)
- [Complete V1.5 ZIP package](output/Aufzugssimulator_Pico2W_ELENA_V1_5_komplett.zip) – extract and open `START_ELENA.html`.
- [Pilot integration](webzentrale/docs/PICO_ANBINDUNG.md)

The package contains no private device credentials; configure them separately. Host tests do not replace physical Wi-Fi, TLS, SD, RTC or display acceptance.

## ELENA web control centre

[**Open the ELENA pilot**](https://elena.fleeton.info/) · [Sources and operation](webzentrale/README.md) · [Interfaces](webzentrale/docs/SCHNITTSTELLEN.md) · [Deployment status](webzentrale/docs/DEPLOYMENT_STATUS.md)

Pilot for up to ten customers and 25 devices in total, providing installation management, P100 emergency call handling, browser telephony, roles and service access, telemetry and installation analytics. React/TypeScript frontend and FastAPI/PostgreSQL backend, supplemented by Asterisk, MQTT and OIDC/MFA. Sign-in requires an operator-provisioned account. Credentials are not included in this repository.

This is a pilot deployment. Site connectivity, real audio paths/headsets, extended load/failure operation and external backup/restore remain subject to [acceptance testing](webzentrale/docs/PRUEFUNGEN.md). It is not approved as the sole production emergency call centre.

The web control centre supports full [SIP connection management in the portal](webzentrale/docs/SIP_ANSCHLUESSE.md): credentials, activation and Asterisk registration status for cloud hosting with a cloud PBX, or local hosting with a PBX on the same network. In both cases, ELENA registers with the PBX as a SIP client.

## ELENA laboratory setup using Waveshare development hardware

The laboratory setup uses a **Waveshare ESP32-S3-Touch-LCD-4.3B central unit** and **ESP32-S3-Touch-AMOLED-1.32 intercom stations** for the car and machine room. The firmware provides emergency call initiation and P100 signalling, bidirectional voice with half-duplex PTT or AEC-assisted full duplex, touch operation, USB/Wi-Fi configuration and diagnostics. The ESP32 central-unit variant also provides web configuration, a service AP, an elevator simulator, telemetry and SD logging. Emergency calls and voice take priority over laboratory and service functions.

The latest Waveshare car-station firmware tested in the Pi comparison is **`0.11.30-timeline107`**, target `fahrkorb_132_timeline107`: PCMA at 64 kbit/s in each direction throughout the voice path, audio timestamps and packet loss concealment (PLC). In this setup, the station connects through office Wi-Fi to the Pi central unit, which connects to the Hetzner pilot control centre; this differs from the ESP32 central-unit setup (`0.11.35`). [Latest firmware sources in the test archive](output/archive/firmware_tests/Aktueller_Entwicklungsstand_TEST.zip) · [Firmware sources and variants](firmware/) · [Pi107b endurance and restart tests](docs/PI107_AUDIO_TIMELINE_PLC.md). The source archive contains no directly flashable BIN files. **Waveshare firmware remains an unapproved test version**; the Pi107f Mini beta applies exclusively to the Mini/W5500 setup. Firmware development is paused until an SPE prototype is available.

| Document | Link |
|---|---|
| Central unit, car and machine-room assembly | [V09 assembly guide – PDF](output/elena_v02/Unterlagen/aufbau_touch_v09/Aufbauanleitung_NotrufLabor_V09.pdf) |
| V0.10 installation and functional testing | [Step-by-step guide – PDF](output/inbetriebnahme_waveshare_v10/Installation_Waveshare_ELENA_V010.pdf) – flash firmware, configure USB/Wi-Fi, set up the ELENA portal and check functions |
| V0.10 test record | [22 test items to complete – CSV](output/inbetriebnahme_waveshare_v10/Pruefprotokoll_V010.csv) |
| Software and operating modes | [V09 commissioning](docs/SOFTWARE_V09.md) · [User manual – PDF](output/elena_v02/Unterlagen/software_handbuch_v09/Benutzerhandbuch_NotrufLabor_V09.pdf) |
| Wiring and concept | [A3 wiring diagrams](output/elena_v02/Unterlagen/esp32s3_versuchsaufbau_v01/Verdrahtungsplaene_ESP32S3_A3.pdf) · [V09 customer concept](output/elena_v02/Unterlagen/kundenkonzept_touch_v09/Kundenkonzept_NotrufLabor_V09.pdf) |
| Sources and tests | [Firmware](firmware/) · [PC laboratory software](pc/) · [Tests](tests/) · [V09 test scope](docs/TESTUMFANG_V09.md) |

The assembly guides each describe their historical version. The separate [native SIP/SRTP reference trial](docs/VOIP_REFERENCE102_WAVESHARE.md) is also archived and has no approval. The SPE production PCBs are a separate hardware revision; physical acoustic and system acceptance remain required.

## Licence notice

**Copyright © 2026 Jörg Harzmann. Any commercial use of the project's own ELENA materials is prohibited without prior express written consent from Jörg Harzmann.** This includes commercial manufacturing, sale, distribution, services and integration into commercial systems.

The [licence terms](LICENSE) and [copyright notice](COPYRIGHT.md) apply. This project uses project-specific non-commercial terms, not an OSI-approved open-source licence. Third-party components retain their own rights and licences: [third-party notices](THIRD_PARTY_NOTICES.md), [web control centre](webzentrale/THIRD_PARTY.md) and [Pico](simulator_rp2040/licenses/README.txt). This English README describes the project; the linked licence contains the governing terms.

Licence and consent enquiries: [harzmann on GitHub](https://github.com/harzmann).
