# Virtueller Test V0.8.2

**Aktuelles erfolgreiches Ergebnis: run_02/tests/report.json.**

40 Testfälle im Linux-Container bestanden. Zusätzlich P100 Typ 1/2/3 über
echtes UDP zwischen zwei Containern, jeweils SIP-Zustand 0 nach Rufabbau.
Gegenstellenprotokoll: run_02/simulator/simulator.json. Dies ist native
Software-in-the-Loop und keine ESP32-/Waveshare-Boardemulation.

Die älteren Verzeichnisse tests/ und simulator/ dokumentieren den ersten
Fehlversuch des Testrufadapters (driftende Audiotaktung). Nach dessen
Korrektur auf feste 20 ms entstand der erfolgreiche Lauf run_02. Nicht als
Hardware- oder AEC-Nachweis verwenden.

Getestetes Image: pico-notruf-sil:0.8.2,
ID sha256:cc8a49c4d4b626a6ca3b8cefaa42a10342b87cdd48179aab02e805b3ebe96918.
Basispaket beim Build: python:3.12-slim,
Digest sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016.
Docker Engine 27.5.1 / Linux-WSL2. Keine Ports wurden veröffentlicht.
Die eigenen Testcontainer und ihr internes Netzwerk sind nach Export entfernt.

Quellcode/Anleitung: docker/ und docs/VOLLDUPLEX_UND_VIRTUELLE_TESTS.md.
Genaue Abgrenzung: docs/TESTUMFANG_V082.md.
