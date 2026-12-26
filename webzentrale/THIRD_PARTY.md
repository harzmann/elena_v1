# Drittbestandteile

Eigener Code unterliegt der Projektlizenz im übergeordneten Verzeichnis. Fremdlizenzen werden dadurch nicht eingeschränkt. Maßgeblich sind die Lizenztexte der festgeschriebenen Pakete und Container. `frontend/package-lock.json` und `backend/requirements.lock` dokumentieren die aufgelösten Paketversionen.

| Bestandteil | Herkunft / Lizenz |
|---|---|
| React, Material UI Core, Emotion, TanStack Query, Vite, TypeScript, SIP.js | jeweilige npm-Pakete; überwiegend MIT, TypeScript Apache-2.0 |
| Material Icons | Apache-2.0 |
| oidc-client-ts | Apache-2.0 |
| FastAPI, SQLAlchemy, Alembic, PyJWT, HTTPX | MIT |
| Uvicorn, Starlette, Pydantic, NumPy, ReportLab | jeweilige BSD-Lizenzen bzw. MIT laut Paketmetadaten |
| cryptography | Apache-2.0 oder BSD-3-Clause |
| psycopg | LGPL-3.0; Binary-Paket mit weiteren enthaltenen Lizenzhinweisen |
| PostgreSQL | PostgreSQL License |
| Eclipse Mosquitto / Paho MQTT | EPL-2.0 / EDL-1.0 gemäß jeweiliger Distribution |
| Asterisk mit gebündeltem PJPROJECT | GPL-2.0 und zugehörige Drittanbieterhinweise; Quellversion und Prüfsumme werden im Docker-Build bezogen |
| Keycloak, Caddy | Apache-2.0 |
| coturn | BSD-3-Clause |
| Python / Debian-Basisimages | PSF-Lizenz bzw. enthaltene Komponentenlizenzen |

Die P100-/DSP-Testgrundlage stammt aus dem eigenen ELENA-Laborprojekt. Der Protokolldienst speichert keine Sprachdaten. Die Referenz 2N dient dem Funktionsvergleich; es wurde kein 2N-Programmcode übernommen.

PDF-Kundenberichte verwenden die mit ReportLab gelieferte Schrift Bitstream Vera. Der vollständige Copyright- und Lizenzhinweis ist in `../LICENSES/Bitstream_Vera.txt`, im globalen Drittanbieterhinweis und in den PDF-Metadaten enthalten. pypdf wird ausschließlich zur PDF-Prüfung in der Testumgebung verwendet.
