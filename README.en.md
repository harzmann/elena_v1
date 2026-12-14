# ELENA – Elevator Network Assistent

[Deutsch](README.md) · [ChangeLog](CHANGELOG.md) · [3D views](https://harzmann.github.io/elena_v1/) · [Web control centre pilot](https://elena.fleeton.info/)

Download offline HTML files and open them locally in a browser; their 3D resources are embedded.

## Project description

ELENA is a development project for elevator emergency calls, voice communication, networking and installation analytics. It combines a central unit, intercom stations, optional I/O and cellular modules, a Pico elevator simulator and a web control centre. “Elevator Network Assistent” is the project's product name.

This repository contains KiCad schematics and PCB layouts, A3 documents, enclosure and installation designs, interactive 3D views, firmware, laboratory software and the web control centre. Each component has its own revision. The production hardware design, Waveshare laboratory setup and simulator are separate development stages. Passing CAD or software checks does not approve safety-related elevator operation. Physical fit, acoustics, EMC and system acceptance remain subject to the respective test reports.

## ELENA central unit

ESP32-based central unit with RJ45 Ethernet and the intended SIP emergency call connection. The production design connects intercom stations through 10BASE-T1L SPE with central power delivery. USB-C and RJ45 are located along the bottom left edge next to the screw terminals. BOPLA CombiNorm Control enclosures are intended; I/O and LTE use separate DIN-rail modules.

| Document | Link |
|---|---|
| Interactive 3D and exploded view | [Central unit in the browser](https://harzmann.github.io/elena_v1/?model=Z) · [Offline viewer](output/elena_v02/ELENA_Explosionszeichnung_Interaktiv.html?model=Z) |
| Schematic | [Central unit – A3 PDF](output/elena_v02/PDF/ELENA_Zentrale_Stromlauf_A3_V02.pdf) |
| PCB layout | [Central unit – A3 PDF](output/elena_v02/PDF/ELENA_Zentrale_Layout_A3_V02.pdf) |
| Product views | [Product image](output/elena_v02/Bilder/Zentrale_Produktbild.png) · [Connector detail](output/elena_v02/Bilder/Zentrale_Anschluesse_Detail.png) · [A3 product views](output/elena_v02/PDF/ELENA_Produktbilder_Ansichten_A3.pdf) |
| Sources and verification | [KiCad](hardware/elena_v02/KiCad/Z/) · [Hardware status and manufacturing requirements](hardware/elena_v02/STATUS.md) |

Routing revision V03 retains the V02 filenames: fully routed six-layer HDI prototype, with native ERC/DRC reporting no errors, warnings, unconnected items or schematic mismatches. Full COP and emergency-light loads still require the separate **Class 14 central-unit modification**; the existing Class 13 design is insufficient for this configuration.

## ELENA intercom stations

### COP-E

Intended to replace a 2N 919640E when used with the ELENA central unit. The microphone and yellow/green LEDs are fitted directly to the PCB; using the LEDs requires light pipes. The VISATON K50FL speaker is secured in a two-piece PCB-mounted basket and connected by short permanent soldered wires. The emergency call button and emergency light are positioned separately near the floor and door buttons.

| Document | Link |
|---|---|
| Interactive 3D and exploded view | [COP-E](https://harzmann.github.io/elena_v1/cop/e/) · [Installation view](https://harzmann.github.io/elena_v1/cop/e/?mode=installation) · [Offline file](output/elena_cop_v02/ELENA_COP_E_Interaktiv.html) |
| Schematic | [COP-E – A3 PDF](output/elena_cop_v02/PDF/ELENA_COP_E_Stromlauf_A3_V02.pdf) |
| PCB layout | [COP-E – A3 PDF](output/elena_cop_v02/PDF/ELENA_COP_E_Layout_A3_V02.pdf) |
| Product views | [Product image](output/elena_cop_v02/Bilder/E/Produktbild.png) · [Mechanical drawings, views and printable explosion – A3](output/elena_cop_v02/PDF/ELENA_COP_E_Mechanik_A3_V02.pdf) |
| Sources and verification | [KiCad V02](hardware/elena_cop_v02/KiCad/E/) · [Verification status](hardware/elena_cop_v02/Pruefberichte/STATUS_E.json) · [Assembly and limitations](hardware/elena_cop_v02/README.md) |

### COP-XE

Intended to replace a 2N 919640XE. Its separate V02 PCB uses the same SPE connection and central power delivery as COP-E, with remotely connected speaker, microphone and LEDs. The external acoustic component positions shown are installation examples.

| Document | Link |
|---|---|
| Interactive 3D and exploded view | [COP-XE](https://harzmann.github.io/elena_v1/cop/xe/) · [Installation view](https://harzmann.github.io/elena_v1/cop/xe/?mode=installation) · [Offline file](output/elena_cop_v02/ELENA_COP_XE_Interaktiv.html) |
| Schematic | [COP-XE – A3 PDF](output/elena_cop_v02/PDF/ELENA_COP_XE_Stromlauf_A3_V02.pdf) |
| PCB layout | [COP-XE – A3 PDF](output/elena_cop_v02/PDF/ELENA_COP_XE_Layout_A3_V02.pdf) |
| Product views | [Product image](output/elena_cop_v02/Bilder/XE/Produktbild.png) · [Mechanical drawings, views and printable explosion – A3](output/elena_cop_v02/PDF/ELENA_COP_XE_Mechanik_A3_V02.pdf) |
| Sources and verification | [KiCad V02](hardware/elena_cop_v02/KiCad/XE/) · [Verification status](hardware/elena_cop_v02/Pruefberichte/STATUS_XE.json) · [Assembly and limitations](hardware/elena_cop_v02/README.md) |

Both COP V02 PCBs are fully routed and pass ERC/DRC with 0 errors, 0 warnings, 0 unconnected items and 0 schematic mismatches. The nominal CAD module envelope is **65 × 130 × 23.6 mm**, within the 65 × 130 × 24 mm target. Mating connectors, cable bends, front light pipes and external XE acoustics require additional installation space. Confirmed direct replacement requires comparison with original hardware samples. [V01 archive](hardware/elena_cop_v01/).

### Standard – BOPLA BoTouch

Intercom station in the BOPLA 78010505.S2 enclosure, using a physical emergency call button and a small OLED status display. Main and microphone PCBs are separate. No additional five-inch touch display is specified.

| Document | Link |
|---|---|
| Interactive 3D and exploded view | [Standard intercom station](https://harzmann.github.io/elena_v1/sprechstelle/) · [Offline file](output/elena_sprechstelle_v01/ELENA_Sprechstelle_Interaktiv.html) |
| Schematic | [Standard station – A3 PDF](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Stromlauf_A3_V01.pdf) |
| PCB layouts | [Main and microphone PCBs – A3 PDF](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Layout_A3_V01.pdf) |
| Product views | [Product image](output/elena_sprechstelle_v01/Bilder/Produktbild.png) · [A3 product views](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Produktbilder_A3_V01.pdf) · [Mechanics](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Mechanik_A3_V01.pdf) · [Printable explosion](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Explosion_A3_V01.pdf) |
| Sources and verification | [KiCad, assembly and test reports](hardware/elena_sprechstelle_v01/) |

S-V01: both boards fully routed, with ERC/DRC reporting no errors, warnings, unconnected items or schematic mismatches. Physical hardware and system acceptance remain required.

## ELENA 4G/LTE gateway

Optional SIM7600 expansion for cellular connectivity and the intended VoLTE call path over UART/PCM. The production module uses a separate DIN-rail enclosure. The additional ESP32 VoIP/cellular gateway for the laboratory setup is documented as a separate integration concept; its firmware status differs from the routed LTE PCB design.

| Document | Link |
|---|---|
| Interactive 3D and exploded view | [4G/LTE module](https://harzmann.github.io/elena_v1/?model=M) |
| Schematic | [4G/LTE – A3 PDF](output/elena_v02/PDF/ELENA_4G_LTE_Board_Stromlauf_A3_V02.pdf) |
| PCB layout | [4G/LTE – A3 PDF](output/elena_v02/PDF/ELENA_4G_LTE_Board_Layout_A3_V02.pdf) |
| Product views | [Product image](output/elena_v02/Bilder/LTE_Produktbild.png) · [Open enclosure](output/elena_v02/Bilder/LTE_Offen.png) · [A3 product views](output/elena_v02/PDF/ELENA_Produktbilder_Ansichten_A3.pdf) |
| Sources and concept | [KiCad](hardware/elena_v02/KiCad/M/) · [Hardware status](hardware/elena_v02/STATUS.md) · [Laboratory gateway concept](docs/GATEWAY_KONZEPT_V01.md) |

Native CAD checks document no errors or unconnected items. This alone does not demonstrate a working physical VoLTE/SIP voice connection.

## ELENA 8/8 DI/DO expansion

Eight **5–30 V** inputs, eight protected high-side outputs and channel LEDs. **Each output individually selects 5, 12 or 24 V.** Separate CombiNorm Control DIN-rail module.

| Document | Link |
|---|---|
| Interactive 3D and exploded view | [8/8 DI/DO](https://harzmann.github.io/elena_v1/?model=I) |
| Schematic | [I/O board – A3 PDF](output/elena_v02/PDF/ELENA_IO_Board_Stromlauf_A3_V02.pdf) |
| PCB layout | [I/O board – A3 PDF](output/elena_v02/PDF/ELENA_IO_Board_Layout_A3_V02.pdf) |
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

## ELENA laboratory setup using Waveshare development hardware

The laboratory comprises a **Waveshare ESP32-S3-Touch-LCD-4.3B central unit** and two **ESP32-S3-Touch-AMOLED-1.32 intercom stations** for the car and machine room. Laboratory station connectivity uses Wi-Fi; the SPE production PCBs are a separate hardware design. Machine-room service calls, car emergency calls, half-duplex PTT and AEC-dependent full-duplex/conference operation are documented in the V09 software release.

| Document | Link |
|---|---|
| Central unit, car and machine-room assembly | [V09 assembly guide – PDF](output/elena_v02/Unterlagen/aufbau_touch_v09/Aufbauanleitung_NotrufLabor_V09.pdf) |
| Software and operating modes | [V09 commissioning](docs/SOFTWARE_V09.md) · [User manual – PDF](output/elena_v02/Unterlagen/software_handbuch_v09/Benutzerhandbuch_NotrufLabor_V09.pdf) |
| Wiring and concept | [A3 wiring diagrams](output/elena_v02/Unterlagen/esp32s3_versuchsaufbau_v01/Verdrahtungsplaene_ESP32S3_A3.pdf) · [V09 customer concept](output/elena_v02/Unterlagen/kundenkonzept_touch_v09/Kundenkonzept_NotrufLabor_V09.pdf) |
| Sources and tests | [Firmware](firmware/) · [PC laboratory software](pc/) · [Tests](tests/) · [V09 test scope](docs/TESTUMFANG_V09.md) |

Newer firmware adds an optional standard SIP profile for site integration; configuration and limitations are covered by the [interface notes](webzentrale/docs/SCHNITTSTELLEN.md). Published V09 binaries must be evaluated against their individual build records. Real control-centre interoperability and acoustic acceptance remain required.

### Current delivery – 15 December 2026

[Verified Windows and firmware package](output/ELENA_Aktuell_20261215.zip) · [Central V0.11.8 and stations V0.11.7](docs/SOFTWARE_V11_8.md) · [Windows V0.11.5 guide](docs/SOFTWARE_V11_5.md) · [SIP connections](webzentrale/docs/SIP_ANSCHLUESSE.md).

The archive contains finished firmware for all three roles and the complete Windows application. Binary identities, complete file hashes and their match to the current source have been verified. This repository includes the current sources, build tools, Pico network updates and versioned documentation. Earlier documents describe their historical development state.

## Licence notice

**Copyright © 2026 Jörg Harzmann. Any commercial use of the project's own ELENA materials is prohibited without prior express written consent from Jörg Harzmann.** This includes commercial manufacturing, sale, distribution, services and integration into commercial systems.

The [licence terms](LICENSE) and [copyright notice](COPYRIGHT.md) apply. This project uses project-specific non-commercial terms, not an OSI-approved open-source licence. Third-party components retain their own rights and licences: [third-party notices](THIRD_PARTY_NOTICES.md), [web control centre](webzentrale/THIRD_PARTY.md) and [Pico](simulator_rp2040/licenses/README.txt). This English README describes the project; the linked licence contains the governing terms.

Licence and consent enquiries: [harzmann on GitHub](https://github.com/harzmann).
