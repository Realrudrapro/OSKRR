"""Convert the JSON TextMate grammar to the XML plist form Sublime Text loads."""
import json
import plistlib
from pathlib import Path

root = Path(__file__).resolve().parents[2]
grammar = json.loads((root / "vscode-extension/syntaxes/oskarr.tmLanguage.json").read_text(encoding="utf-8"))
target = Path(__file__).with_name("OskarrLang.tmLanguage")
with target.open("wb") as handle:
    plistlib.dump(grammar, handle)
print(f"Wrote {target}")
