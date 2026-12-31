"""Command line interface and REPL."""
import os
import sys

from . import __version__
from .errors import OskarrError, Source
from .interpreter import Interpreter, to_text
from .parser import parse

USAGE = """OskarrLang {version}

  oskarr                     start the interactive REPL
  oskarr run FILE.oskrr      run a program (--pause waits before closing)
  oskarr FILE.oskrr          same as 'run'
  oskarr check FILE.oskrr    check syntax without running
  oskarr register            associate .oskrr files with OskarrLang (Windows)
  oskarr unregister          remove that association (Windows)
  oskarr --version | --help"""


def fail(text):
    print(text, file=sys.stderr)
    return 1


def run_file(path, check_only=False):
    try:
        with open(path, encoding="utf-8-sig") as handle:
            text = handle.read()
    except (OSError, UnicodeError) as error:
        return fail(f"oskarr: cannot read '{path}': {error}\n"
                    "Check the file name, and save the file as UTF-8.")
    interp = None
    try:
        program = parse(Source(os.path.basename(path), text))
        if check_only:
            print(f"{path}: syntax OK")
            return 0
        interp = Interpreter()
        interp.run(program)
        interp.gui.run()  # keep windows open if the script didn't call gui.run()
    except OskarrError as error:
        return fail(error.format())
    except KeyboardInterrupt:
        return 130
    finally:
        if interp:
            interp.gui.shutdown()
    return 0


def repl():
    try:
        import readline  # noqa: F401  (arrow keys and history where available)
    except ImportError:
        pass
    print(f"OskarrLang {__version__}. Type 'exit' to quit.")
    interp = Interpreter()
    buffer = []
    count = 0
    while True:
        try:
            line = input("...    " if buffer else "oskrr> ")
        except EOFError:
            print()
            return 0
        except KeyboardInterrupt:
            print()
            buffer = []
            continue
        if not buffer and line.strip() in ("exit", "quit"):
            return 0
        buffer.append(line)
        count += 1
        try:
            program = parse(Source(f"<repl:{count}>", "\n".join(buffer)))
        except OskarrError as error:
            if error.incomplete and line.strip():
                continue
            print(error.format())
            buffer = []
            continue
        buffer = []
        try:
            value = interp.run(program)
            if value is not None:
                print(to_text(value, quote=True))
        except OskarrError as error:
            print(error.format())
        except KeyboardInterrupt:
            print("\nStopped.")


def register(remove=False):
    if sys.platform != "win32":
        return fail("oskarr: 'register' is for Windows. On macOS or Linux use the scripts "
                    "in the packaging/ folder.")
    import ctypes
    import winreg

    base = r"Software\Classes"
    prog = base + r"\OskarrLang.File"
    if remove:
        for key in (prog + r"\shell\open\command", prog + r"\shell\open", prog + r"\shell",
                    prog, base + r"\.oskrr"):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key)
            except OSError:
                pass
    else:
        if getattr(sys, "frozen", False):
            command = f'"{sys.executable}" run --pause "%1"'
        else:
            command = f'"{sys.executable}" -m oskarrlang run --pause "%1"'
        for key, value in ((base + r"\.oskrr", "OskarrLang.File"), (prog, "OskarrLang script"),
                           (prog + r"\shell\open\command", command)):
            winreg.SetValue(winreg.HKEY_CURRENT_USER, key, winreg.REG_SZ, value)
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)
    print("Removed the .oskrr association." if remove else "Registered .oskrr files.")
    return 0


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        return repl()
    command = args[0]
    if command in ("-h", "--help", "help"):
        print(USAGE.format(version=__version__))
        return 0
    if command in ("-v", "--version"):
        print(f"OskarrLang {__version__}")
        return 0
    if command in ("register", "unregister"):
        return register(command == "unregister")
    if command in ("run", "check"):
        args = args[1:]
    elif not command.lower().endswith(".oskrr"):
        return fail(f"oskarr: unknown command '{command}'. Try: oskarr --help")
    pause = "--pause" in args
    args = [a for a in args if a != "--pause"]
    if len(args) != 1:
        return fail("oskarr: give exactly one file, e.g. oskarr run hello.oskrr")
    code = run_file(args[0], command == "check")
    if pause:
        try:
            input("\nPress Enter to close...")
        except (EOFError, KeyboardInterrupt):
            pass
    return code
