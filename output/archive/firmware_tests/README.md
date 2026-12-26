# Archivierte Firmware-Testversionen

Alle hier abgelegten Stände sind **Testversionen, nicht freigegeben**. Die weitere Firmwareentwicklung pausiert, bis ein SPE-Versuchsträger für Zentrale und Fahrkorb verfügbar ist.

Nur [Pi107f Ethernet](../../firmware_beta/README.md) ist die freigegebene Mini-Beta. Quellen, unveränderte BINs und SHA-256-Prüfsummen erhalten die Vergleichbarkeit. Historische Pakete sind lediglich erhaltene Testartefakte; ihre Archivierung ersetzt keine aktuelle Build- oder Funktionsqualifikation.

| Testarchiv | SHA-256 |
|---|---|
| [Mini105_TEST.zip](Mini105_TEST.zip) | `31d0db3dfc2e4a793ff5d1182478a28428d8b66a70da968a0b66e1858546013b` |
| [Pi107c_WLAN_TEST.zip](Pi107c_WLAN_TEST.zip) | `922da05796ab3a6f9d47f7eb5c4354440aaa85fbe4117c5a5e72ba54aae19238` |
| [Pi107d_SPI1_TEST.zip](Pi107d_SPI1_TEST.zip) | `47c9eebe27d4d40ca94e51f55dc047eb61f791b2f6322222d69dafd4b2bea840` |
| [Pi107d2_SPI4_TEST.zip](Pi107d2_SPI4_TEST.zip) | `8de5d6034680c39829eb55b1c2db507e5b6f668f37042f1cf55912cb99d9eb1c` |
| [Pi107e_Diagnose_TEST.zip](Pi107e_Diagnose_TEST.zip) | `2a6b6d4e03c6ddf82291591726d6b945fd7bbbf7a96b85795caff1d786dfb2de` |
| [Pi107g_WLAN_TEST.zip](Pi107g_WLAN_TEST.zip) | `cd67984a5125b8d3aa68e50974b6ad6ac5967376620e02fa0aa1b8cb89038c75` |
| [Aktueller_Entwicklungsstand_TEST.zip](Aktueller_Entwicklungsstand_TEST.zip) | `53ab72ce4f4c2376524192545f6f5520d87ce2e911660b7c282ea1d6b98a03f7` |
| [Historische_Firmware_TEST_01.zip](Historische_Firmware_TEST_01.zip) | `c81a0d6ca20b5d21422f6c337f77629557500947edb59b42bc231435207f5ad8` |
| [Historische_Firmware_TEST_02.zip](Historische_Firmware_TEST_02.zip) | `acbe4f2af7ebcdfdab4b116e92c18f69b1169f8749796e7ce747108b68ea592b` |
| [Historische_Firmware_TEST_03.zip](Historische_Firmware_TEST_03.zip) | `34a19bf5f62c4743fd15a5cfa324e57d54a13391fd0fd29b5bdc0f24fe5c26ff` |

Die Archive enthalten öffentliche Quellen beziehungsweise historische Firmwaredateien. Zugangsdaten, NVS-/Gerätesicherungen und private Herkunftsbelege gehören nicht dazu. Die exakten Dateiprüfsummen stehen jeweils in MANIFEST.json; der übergreifende Status steht in [FIRMWARE_STATUS.json](../../../FIRMWARE_STATUS.json).

Einige historische Zentralen-BINs enthalten eingebettetes privates Schlüsselmaterial und sind deshalb ausschließlich privat archiviert. Sie fehlen bewusst in den öffentlichen ZIPs; Pfad, Prüfsumme und Auslassungsgrund sind im jeweiligen MANIFEST.json verzeichnet.
