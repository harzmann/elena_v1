#!/usr/bin/env bash
# Run once through an existing root/sudo session. Argument is a PUBLIC key file.
set -euo pipefail
[[ "$EUID" == 0 ]] || { echo 'Als root oder mit sudo ausführen.'; exit 2; }
key_file="${1:?Pfad zu einer öffentlichen Ed25519-Schlüsseldatei angeben}"
[[ -f "$key_file" ]] || exit 2
ssh-keygen -lf "$key_file" >/dev/null
[[ "$(wc -l < "$key_file")" -le 1 ]] || { echo 'Genau einen öffentlichen Schlüssel angeben.'; exit 2; }
grep -Eq '^ssh-ed25519 [A-Za-z0-9+/=]+( .*)?$' "$key_file" || exit 2
account=elena
if ! id "$account" >/dev/null 2>&1; then
    useradd --create-home --shell /bin/bash --comment 'ELENA pilot deployment' "$account"
fi
account_home="$(getent passwd "$account" | cut -d: -f6)"
[[ "$account_home" == /home/elena ]] || { echo 'Unerwartetes Homeverzeichnis; manuell prüfen.'; exit 2; }
install -d -m 0700 -o "$account" -g "$account" "$account_home/.ssh"
authorized="$account_home/.ssh/authorized_keys"
touch "$authorized"
if ! grep -Fxq "$(cat "$key_file")" "$authorized"; then
    cat "$key_file" >> "$authorized"
    printf '\n' >> "$authorized"
fi
chown "$account:$account" "$authorized"
chmod 0600 "$authorized"
if getent group docker >/dev/null; then
    usermod -aG docker "$account"
else
    echo 'Docker-Gruppe fehlt; nach der Docker-Installation rootseitig zuordnen.'
fi
if [[ ! -e /opt/elena ]]; then
    install -d -m 0750 -o "$account" -g "$account" /opt/elena
fi
echo 'Benutzer elena mit Schlüsselanmeldung eingerichtet. Keine SSH-Servereinstellungen geändert.'
echo 'Docker-Gruppenmitgliedschaft erlaubt administrative Containerverwaltung.'
