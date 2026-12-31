#!/usr/bin/env sh
# Install dist/oskarr and create OskarrLang.app, which opens .oskrr files in Terminal.
set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BIN="$HOME/.local/bin"
APP="$HOME/Applications/OskarrLang.app"
mkdir -p "$BIN" "$HOME/Applications"
install -m 755 "$ROOT/dist/oskarr" "$BIN/oskarr"

rm -rf "$APP"
osacompile -o "$APP" <<SCRIPT
on open theFiles
    repeat with f in theFiles
        tell application "Terminal"
            activate
            do script quoted form of "$BIN/oskarr" & " run " & quoted form of POSIX path of f
        end tell
    end repeat
end open
SCRIPT

PLIST="$APP/Contents/Info.plist"
plutil -replace CFBundleIdentifier -string "org.oskarrlang.launcher" "$PLIST"
plutil -replace CFBundleDocumentTypes -json '[{"CFBundleTypeName":"OskarrLang script","CFBundleTypeRole":"Editor","CFBundleTypeExtensions":["oskrr"],"LSHandlerRank":"Owner"}]' "$PLIST"
codesign --force --sign - "$APP"
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$APP"
echo "Done. Double-click a .oskrr file (or use Get Info > Open with > OskarrLang)."
