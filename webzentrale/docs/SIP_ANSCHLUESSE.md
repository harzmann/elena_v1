# SIP-Anschlüsse im Webportal

Unter **Administration → SIP-Anschlüsse** verwaltet ein Betreiberadministrator die Telefonieanschlüsse der Webzentrale. Für die Telefonie werden zwei Betriebsarten vorgesehen: **Cloud-Hosting mit Cloud-TK** und **lokales Hosting mit einer TK-Anlage im selben Netzwerk**. In beiden Fällen meldet sich ELENA/Asterisk als SIP-Client an der TK an. Die ESP32-Zentrale wird weiterhin separat mit dem Windows-Programm konfiguriert.

## Betriebsart auswählen

| Betriebsart | Standort von Webportal und Asterisk | Telefonanlage | Registrar im Portal |
| --- | --- | --- | --- |
| Cloud-Hosting mit Cloud-TK | Cloud-Server des Betreibers, beispielsweise Hetzner | Cloud-TK mit eigenem SIP-Endgerätekonto für ELENA | Registrar der Cloud-TK aus den Anschlussunterlagen |
| Lokales Hosting mit TK im selben Netzwerk | Lokaler Server im Netzwerk des Betreibers | Lokale TK, beispielsweise be.IP plus | LAN-IP oder lokaler DNS-Name der TK |

Die Auswahl **Betriebsart** beschreibt die vorhandene Installation. Webportal und Asterisk müssen am angegebenen Standort betrieben und entsprechend eingerichtet sein. Ein Browser-PC im Kundennetz macht einen bei Hetzner laufenden Asterisk nicht zu einer lokalen Installation. Gespeicherte Anschlüsse behalten ihre Zugangsdaten und ihre Zuordnung; die internen Werte `cloud` und `inhouse` bleiben unverändert.

### Cloud-Hosting mit Cloud-TK vorbereiten

1. In der Cloud-TK einen eigenen SIP-Teilnehmer für ELENA mit manuellen Zugangsdaten anlegen.
2. Die gewünschte öffentliche Servicerufnummer diesem Teilnehmer zuweisen.
3. Registrar, SIP-Benutzername, Passwort, gegebenenfalls Authentifizierungsname/Domain/Proxy sowie Transport-, Codec- und SRTP-Vorgaben übernehmen.
4. Die eingehenden SIP-Quellnetze vom Anbieter übernehmen. Falls die Cloud-TK die Anmeldung auf bestimmte Kunden-IP-Adressen beschränkt, die öffentliche IPv4-Adresse des ELENA-Servers freigeben lassen.
5. Im ELENA-Portal **Cloud-Hosting mit Cloud-TK** auswählen und die Anbieterwerte eintragen.

### Lokales Hosting mit TK im selben Netzwerk vorbereiten

1. Webportal und Asterisk auf dem lokalen Server des Betreibers bereitstellen. HTTPS und das Browsertelefon gehören zu dieser Serverinstallation.
2. In der lokalen TK einen eigenen SIP-Teilnehmer für ELENA anlegen. Bei einer be.IP plus werden dessen interne Rufnummer und das Passwort für IP-Telefonregistrierung verwendet.
3. Die öffentliche Servicerufnummer in der TK auf diesen Teilnehmer routen.
4. Die Serverinstallation auf die von der TK erreichbaren LAN-Adressen für SIP und Audio auslegen. Der aktuell in Hetzner betriebene Server verwendet öffentliche Adressen; die Auswahl im Formular verlagert diesen Server nicht ins Kundennetz.
5. Im ELENA-Portal **Lokales Hosting mit TK im selben Netzwerk** auswählen. Als Registrar die LAN-IP beziehungsweise den lokalen DNS-Namen der TK und als eingehende Quelle deren tatsächliche LAN-IP mit `/32` oder das erforderliche Quellnetz eintragen.

## Anschluss einrichten

1. Einen eigenen SIP-Teilnehmer beziehungsweise einen eigenen Trunk für ELENA anlegen. Die öffentliche Nummer in der TK auf diesen Teilnehmer routen.
2. **Neuen SIP-Anschluss anlegen**: Bezeichnung, Betriebsart, Registrar, Port und Transport eintragen. Anmeldemodus mit Registrierung oder IP-Anschluss ohne Registrierung wählen.
3. SIP-Benutzername, Passwort, gegebenenfalls abweichenden Authentifizierungsnamen und die Anmeldedomain eintragen. Das Webportal-Passwort des Telefonanbieters wird dafür nicht verwendet.
4. Die eingehenden IPv4-Quellnetze der TK beziehungsweise des Providers aus dessen Anschlussunterlagen eintragen. Sie sind von der Adresse des Registrars unabhängig. Für mehrere registrierte Konten desselben Anbieters wird die SIP-Contact/line-Zuordnung verwendet; der Anbieter muss diese zurückliefern. IP-Anschlüsse ohne Registrierung benötigen eindeutig getrennte Quellnetze.
5. Rufnummernübernahme wählen: SIP-Rufziel oder feste Servicerufnummer. Bei Cloud-Endgeräten wird oft die Kontokennung statt der öffentlichen Nummer zugestellt; dafür die feste Servicerufnummer verwenden. Eine Standardnummer kann außerdem die Kontokennung beziehungsweise `s` ersetzen.
6. Unter **Erweiterte Anschlussparameter** stehen Outbound-Proxy/Port, Authentifizierungs-Realm, Contact-/From-Benutzer und From-Domain, Registrierungsintervall, PCMA/PCMU sowie optional SRTP/SDES zur Verfügung. TLS prüft das Serverzertifikat gegen den System-Zertifikatsspeicher oder eine importierte PEM-CA. Optional sind Client-Zertifikat, privater Schlüssel und dessen Passwort importierbar. Ein verschlüsselter privater Schlüssel benötigt das passende Schlüsselpasswort.
7. **Speichern und aktivieren** überträgt den Anschluss nach Asterisk. **Anschluss speichern** übernimmt Änderungen an einem bereits aktiven Anschluss ebenfalls; ein neuer Anschluss bleibt zunächst deaktiviert.
8. Unter **Servicerufnummern** den gespeicherten Anschluss auswählen, die eingehende Nummer und die Operatorplätze in Rufreihenfolge zuweisen. Das persönliche Browsertelefon verbinden und einen echten Testanruf durchführen.

Passwörter und private Schlüssel werden nach dem Speichern nicht zurückgegeben. Ein leeres Passwortfeld erhält das gespeicherte Passwort. Neue Zertifikatsdateien ersetzen die gespeicherten Dateien; die entsprechenden Auswahlfelder entfernen nicht mehr benötigte TLS-Dateien. Der Import zeigt nur den Dateistatus.

## Status und Übernahme

Die Ansicht fragt den Registrierungsstatus regelmäßig von Asterisk ab; **Status prüfen** löst eine aktuelle Abfrage aus. Angezeigt werden registriert, nicht registriert/Anmeldung läuft, abgewiesen, deaktiviert, Übernahme ausstehend und nicht erreichbarer Statusdienst. Ein aktivierter IP-Anschluss ohne REGISTER zeigt ausdrücklich **Aktiv – ohne Registrierung**.

Eine erfolgreiche Registrierung bestätigt die Anmeldung, nicht die Erreichbarkeit der Servicerufnummer oder den Audio-Rückweg. Diese werden mit einem Anruf geprüft. Fehler bei der Übernahme werden separat angezeigt. Änderungen an einem Anschluss mit laufendem Gespräch warten auf dessen Ende. Deaktivierte Anschlüsse nehmen keine neuen Serviceanrufe über das Portal an. Bei einer fehlgeschlagenen Asterisk-Übernahme wird die bisherige Konfiguration wiederhergestellt und der Fehler angezeigt; der Übernahmedienst versucht ausstehende Änderungen erneut.

Beim Cloud-Hosting wird die Cloud-TK verwendet. Eine lokale TK gehört zur Betriebsart mit lokalem Webportal und lokalem Asterisk im selben Netzwerk. Die direkte ELENA-Geräteverbindung über WSS/443 wird weiterhin separat mit den Gerätezugangsdaten eingerichtet.

## Testanruf

1. Anschluss speichern und aktivieren; **Status prüfen** muss bei einem Konto mit REGISTER **Registriert** anzeigen.
2. Unter **Servicerufnummern** denselben Anschluss, die eingehende Nummer und die persönlichen Operatorplätze zuordnen. Bei fester Rufnummernübernahme dieselbe Nummer wie im SIP-Anschluss verwenden.
3. Am Operatorplatz **Telefon verbinden** anklicken, Mikrofon freigeben und **Telefon bereit** abwarten.
4. Mit einem separaten Telefon die öffentliche Servicerufnummer anrufen und im Portal **Gespräch annehmen** wählen.
5. Sprache in beide Richtungen prüfen, auflegen und den Abschluss in der Anrufhistorie kontrollieren.

## Betrieb und Sicherung

`deploy/sip_management.py --directory /opt/elena --public-ip SERVER_IPV4` bereitet den Server einmalig mit Administrationsrechten vor. Es erzeugt einen eigenen Verschlüsselungsschlüssel und ein AMI-Passwort in der privaten `.env`, ein eingeschränktes AMI-Konto nur für das API-Relay und die Asterisk-Includes. Bestehende Schlüssel bleiben erhalten. Bei einer eigenen bereits vorhandenen AMI-Konfiguration ist diese gezielt zusammenzuführen.

Die passende Serveradressierung wird bei der Bereitstellung eingerichtet. Beim Cloud-Hosting enthält `ELENA_SIP_PUBLIC_ADDRESS` die öffentliche IPv4-Adresse des Asterisk-Hosts; beim lokalen Hosting enthält diese Variable trotz ihres Namens die von der TK erreichbare LAN-IPv4-Adresse des Hosts. In der Standard-Compose-Datei wird sie aus `PUBLIC_IP` übernommen. Bei lokaler Bereitstellung sind auch die übrigen SIP-/Medien-, TURN-/ICE-, DNS- und HTTPS-Einstellungen auf die lokale Installation abzustimmen. Die Formularauswahl ändert diese Serverwerte nicht automatisch.

Die Compose-Konfiguration setzt ausschließlich beim API-Dienst `ELENA_SIP_MANAGEMENT_ENABLED`, `ELENA_SIP_SECRET_KEY`, `ELENA_SIP_AMI_PASSWORD` und `ELENA_SIP_PUBLIC_ADDRESS`. Der API-Dienst erhält Schreibzugriff nur auf `runtime/asterisk/portal`. AMI/5038 wird nicht veröffentlicht. Der API-Dienst läuft mit einem Worker.

Jeder der bis zu 25 Anschlüsse besitzt einen Serverport aus **15060–15084** für den gewählten Transport. Docker veröffentlicht diesen Bereich über UDP/TCP; Beim Cloud-Hosting müssen die Server-/Cloud-Firewall und die Cloud-TK den SIP- und Medienweg zulassen. Beim lokalen Hosting müssen diese Ports zwischen der lokalen TK und dem Asterisk-Host erreichbar sein; daraus entsteht keine Anforderung an Internet-Portfreigaben beim Kunden. Medien verwenden die vorhandenen RTP-Ports 10000–10039. Einmalig geänderte Docker-Portzuordnungen erfordern einen kontrollierten Asterisk-Containerneustart; spätere Anschlussänderungen erfolgen durch Modul-Reload.

Die Datenbank enthält verschlüsselte Zugangsdaten. Die für Asterisk erzeugten Dateien enthalten technisch notwendige Zugangsdaten und sind auf Dienstbenutzer/-gruppe begrenzt (Dateien 0640, Verzeichnis 0770). Datenbanksicherungen und die private `.env` mit `SIP_SECRET_KEY` gehören zusammen in die geschützte Betriebssicherung. Ein verlorener Schlüssel kann gespeicherte Zugangsdaten nicht entschlüsseln.

Die Anschlussverwaltung erzeugt keine öffentlichen Rufnummern und verschiebt keine bestehenden Providerregistrierungen. Eigene ELENA-Konten verhindern, dass Zugangsdaten eines bestehenden TK-Hauptanschlusses für einen zweiten konkurrierenden Anschluss verwendet werden.
