#!/usr/bin/env sh
# Install dist/oskarr for the current user and register .oskrr files.
set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BIN="$HOME/.local/bin"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
mkdir -p "$BIN" "$DATA/applications" "$DATA/mime/packages"
install -m 755 "$ROOT/dist/oskarr" "$BIN/oskarr"

cat > "$DATA/mime/packages/oskarrlang.xml" <<XML
<?xml version="1.0" encoding="UTF-8"?>
<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">
  <mime-type type="text/x-oskarr">
    <comment>OskarrLang script</comment>
    <sub-class-of type="text/plain"/>
    <glob pattern="*.oskrr"/>
  </mime-type>
</mime-info>
XML

cat > "$DATA/applications/oskarrlang.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=OskarrLang
Exec="$BIN/oskarr" run --pause %f
Terminal=true
MimeType=text/x-oskarr;
NoDisplay=true
DESKTOP

update-mime-database "$DATA/mime"
update-desktop-database "$DATA/applications" 2>/dev/null || true
xdg-mime default oskarrlang.desktop text/x-oskarr
echo "Installed to $BIN/oskarr (make sure $BIN is on your PATH)."
