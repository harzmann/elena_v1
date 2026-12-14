# ELENA-Grafiken für die Windows-Konfiguration

- `elena.ico` ist unverändert aus dem vom Auftraggeber gelieferten Paket `elena-icons-v3.zip` übernommen. Es enthält die Größen 16, 32 und 64 Pixel.
- `icons-v3/` enthält die vier Originaldateien dieses Pakets.
- `elena-logo.png` ist das unveränderte Original aus `simulator_rp2040/assets/elena-logo.png` (1109 × 1418 Pixel). Die Oberfläche skaliert es proportional mit Lanczos-Filter und Randabstand passend zur Bildschirmauflösung.
- `elena-ui.png` bleibt als ältere Vorschaugrafik erhalten. Die Windows-Kopfzeile verwendet das Original `elena-logo.png`.

Das App-Icon wird sowohl in die EXE eingebettet als auch als Fenstersymbol verwendet. Die Bildmarke wird nicht aus dem kleinen App-Icon hochskaliert. `tools/build_windows_v11.py` prüft die eingebetteten Icon-Bilddaten und die mitgelieferte Originalgrafik.
