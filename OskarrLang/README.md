# OskarrLang 1.0

A small scripting language with built-in desktop GUI commands. Files end in `.oskrr`.
The interpreter is pure Python 3.8+ with no third-party packages.

## Language reference

    # comment
    let score = 10              # declare
    score += 5                  # update
    let items = [1, 2, 3]
    let user = {"name": "Ada"}  # user["name"] or user.name

    if score > 10
        print("high")
    elif score > 5
        print("mid")
    else
        print("low")
    end

    while score > 0
        score -= 1
    end

    for item in items           # also: for index, item in items / for key, value in user
        print(item)
    end

    func add(a, b)
        return a + b
    end

    let twice = func(x)         # anonymous function
        return x * 2
    end

- Operators: `+ - * / // % **`, `== != < <= > >=`, `and or not`, `in`.
- Blocks end with `end`. Statements end at a new line or `;`.
- Every block has its own scope. `let` creates a name; plain `=` changes one.
- `false`, `nil`, `0`, `""`, `[]` and `{}` count as false.
- Text and numbers don't mix automatically: use `str(x)` or `num(text)`.

## Standard library

| Area | Functions |
|---|---|
| Console | `print`, `ask` |
| Conversion | `str`, `num`, `int`, `bool`, `type`, `is_number` |
| Math | `abs floor ceil sqrt sin cos round min max sum random randint choice`, `pi` |
| Text | `upper lower trim split join replace starts_with ends_with find slice reverse len` |
| Lists | `len range push pop insert remove find slice sort reverse map filter` |
| Dictionaries | `keys values has remove len` |
| Files and time | `read_file write_file sleep clock` |

`push`, `pop`, `insert` and `remove` change the list. `sort` and `reverse` return a copy.

## GUI

| Command | Purpose |
|---|---|
| `gui.window(title, width, height)` | New window |
| `gui.row(parent)` | Horizontal group |
| `gui.label(parent, text)` | Text label |
| `gui.button(parent, text, handler)` | Button; handler takes no parameters |
| `gui.input(parent, initial)` | Input field |
| `gui.get(widget)` / `gui.set(widget, text)` | Read or change text |
| `gui.style(widget, {"color": "red", "size": 16})` | Also `background`, `width` |
| `gui.on_click(widget, handler)` / `gui.on_enter(input, handler)` | Events |
| `gui.alert(title, message)` / `gui.close(window)` / `gui.run()` | Dialog, close, event loop |

On macOS the system may ignore button background colours.

## Run locally

Requires Python 3.8+ with tkinter (only GUI scripts need it).

- Windows: the python.org installer includes tkinter (keep "tcl/tk" ticked).
- macOS: use the python.org installer, or `brew install python-tk`.
- Debian/Ubuntu: `sudo apt install python3-tk python3-venv`

Inside the project folder:

    python -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -e .
    oskarr run examples/hello.oskrr
    oskarr                             # REPL
    python -m unittest discover -s tests

Without installing anything: `python -m oskarrlang run examples/hello.oskrr`.

## Install the VS Code extension

Quickest: copy the `vscode-extension` folder into your extensions folder and restart VS Code.

- macOS/Linux: `cp -r vscode-extension ~/.vscode/extensions/oskarr.oskarrlang-1.0.0`
- Windows: `xcopy /E /I vscode-extension %USERPROFILE%\.vscode\extensions\oskarr.oskarrlang-1.0.0`

If it doesn't appear, package it instead (needs Node.js):

    cd vscode-extension
    npx @vscode/vsce package
    code --install-extension oskarrlang-1.0.0.vsix

The file icon shows when your icon theme doesn't supply its own for this language.

## Other editors

- Sublime Text reads plist grammars, not JSON. Run `python editors/sublime/convert.py`, then
  copy `OskarrLang.tmLanguage` into Preferences > Browse Packages > User.
- JetBrains IDEs: Settings > Editor > TextMate Bundles > `+`, then pick the `vscode-extension` folder.
- Vim/Neovim can't load TextMate grammars directly. Use the native file provided:
  copy `editors/vim/oskarr.vim` to `~/.vim/syntax/` (Neovim: `~/.config/nvim/syntax/`), and put
  `au BufRead,BufNewFile *.oskrr set filetype=oskarr` in `ftdetect/oskarr.vim` beside it.

## Build standalone downloads

PyInstaller does not cross-compile: build on each operating system you target.

### Windows (.exe and installer)
Install Python and [Inno Setup 6](https://jrsoftware.org/isinfo.php), then:

    powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1

Output: `dist\oskarr.exe` and `dist\OskarrLang-Setup.exe`. The installer adds `oskarr` to PATH
and registers `.oskrr`. With only the exe, run `oskarr.exe register` after putting it in its
final folder (`unregister` undoes it).

### macOS

    sh packaging/build.sh
    sh packaging/macos/register_macos.sh

The binary is for the CPU type of the Mac that built it. To share it without Gatekeeper
warnings you need to sign and notarize it with an Apple Developer ID.

### Linux

    sh packaging/build.sh
    sh packaging/linux/install.sh

### All three at once
Push the project to GitHub and run the "Build OskarrLang" workflow (Actions tab), or push a
tag such as `v1.0.0`. Download the results from the run's artifacts.

## Limits
Function calls can nest 500 deep. There is no module or import system yet.
