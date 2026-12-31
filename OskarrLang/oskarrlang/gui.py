"""The `gui` module, built on tkinter (imported only when a script uses it)."""
import sys

from .errors import Fail, OskarrError
from .interpreter import Builtin, Function, Module, is_number, to_text


class Widget:
    def __init__(self, kind, tk_widget):
        self.kind = kind
        self.tk = tk_widget
        self.type_name = f"gui {kind}"

    def __str__(self):
        return f"<gui {self.kind}>"


class Gui:
    def __init__(self, interp):
        self.interp = interp
        self.tk = None
        self.root = None
        self.windows = []
        usages = {
            "window(title, width, height)": self.window,
            "row(parent)": self.row,
            "label(parent, text)": self.label,
            "button(parent, text, handler)": self.button,
            "input(parent, initial_text)": self.entry,
            "get(widget)": self.get,
            "set(widget, text)": self.set,
            "style(widget, options)": self.style,
            "on_click(widget, handler)": self.on_click,
            "on_enter(input, handler)": self.on_enter,
            "alert(title, message)": self.alert,
            "close(window)": self.close,
            "run()": self.run,
        }
        members = {}
        for usage, fn in usages.items():
            name = usage.split("(")[0]
            members[name] = Builtin("gui." + name, fn, "gui." + usage)
        self.module = Module("gui", members)

    def start(self):
        if self.root is not None:
            return
        try:
            import tkinter
            from tkinter import messagebox

            self.root = tkinter.Tk()
        except Exception as error:
            raise Fail(f"The GUI could not start: {error}",
                       "You need tkinter and a desktop display. On Debian/Ubuntu: "
                       "sudo apt install python3-tk. With Homebrew: brew install python-tk") from None
        self.tk = tkinter
        self.messagebox = messagebox
        self.root.withdraw()  # hidden owner; every visible window is a Toplevel

    def parent(self, value):
        if not isinstance(value, Widget) or value.kind not in ("window", "row"):
            raise Fail("The first argument must be a window or row.",
                       'Create one with: let win = gui.window("Title", 300, 200)')
        return value.tk

    def expect(self, value, *kinds):
        if not isinstance(value, Widget) or value.kind not in kinds:
            raise Fail(f"Expected a gui {' or '.join(kinds)}.")
        if not value.tk.winfo_exists():
            raise Fail("That widget's window has already been closed.")
        return value.tk

    def place(self, parent, widget):
        side = "left" if parent.kind == "row" else "top"
        widget.pack(side=side, padx=8, pady=6)

    def window(self, title="OskarrLang", width=360, height=240):
        if not (is_number(width) and is_number(height)):
            raise Fail("Width and height must be numbers.")
        self.start()
        top = self.tk.Toplevel(self.root)
        top.title(to_text(title))
        top.geometry(f"{int(width)}x{int(height)}")
        widget = Widget("window", top)
        self.windows.append(top)
        top.protocol("WM_DELETE_WINDOW", lambda: self.close(widget))
        return widget

    def row(self, parent):
        frame = self.tk.Frame(self.parent(parent))
        self.place(parent, frame)
        return Widget("row", frame)

    def label(self, parent, text):
        widget = self.tk.Label(self.parent(parent), text=to_text(text))
        self.place(parent, widget)
        return Widget("label", widget)

    def entry(self, parent, initial=""):
        widget = self.tk.Entry(self.parent(parent))
        widget.insert(0, to_text(initial))
        self.place(parent, widget)
        return Widget("input", widget)

    def button(self, parent, text, handler=None):
        widget = self.tk.Button(self.parent(parent), text=to_text(text))
        result = Widget("button", widget)
        if handler is not None:
            self.on_click(result, handler)
        self.place(parent, widget)
        return result

    def callback(self, handler):
        if not isinstance(handler, (Function, Builtin)):
            raise Fail("The handler must be a function.", "Pass the name without ( ): greet")
        if isinstance(handler, Function) and handler.params:
            raise Fail("A click handler can't have parameters.", f"Use: func {handler.name}()")

        pos = self.interp.call_pos

        def fire(*_):
            try:
                self.interp.call(handler, [], pos)
            except OskarrError as error:
                self.report(error.format())
            except Exception as error:
                self.report(f"OskarrLang Runtime Error in an event handler: {error!r}")

        return fire

    def report(self, text):
        print(text, file=sys.stderr, flush=True)
        self.messagebox.showerror("OskarrLang error", text)

    def on_click(self, widget, handler):
        target = self.expect(widget, "button", "label")
        fire = self.callback(handler)
        if widget.kind == "button":
            target.configure(command=fire)
        else:
            target.bind("<Button-1>", fire)

    def on_enter(self, widget, handler):
        self.expect(widget, "input").bind("<Return>", self.callback(handler))

    def get(self, widget):
        target = self.expect(widget, "input", "label", "button")
        return target.get() if widget.kind == "input" else str(target.cget("text"))

    def set(self, widget, text):
        target = self.expect(widget, "input", "label", "button", "window")
        if widget.kind == "input":
            target.delete(0, "end")
            target.insert(0, to_text(text))
        elif widget.kind == "window":
            target.title(to_text(text))
        else:
            target.configure(text=to_text(text))

    def style(self, widget, options):
        target = self.expect(widget, "window", "row", "label", "button", "input")
        names = {"color": "fg", "background": "bg", "width": "width"}
        if not isinstance(options, dict):
            raise Fail('Options must be a dictionary, e.g. {"color": "blue", "size": 16}')
        for key, value in options.items():
            if key == "size":
                target.configure(font=("TkDefaultFont", int(value)))
            elif key in names:
                target.configure(**{names[key]: value})
            else:
                raise Fail(f"Unknown style '{key}'.", "Use color, background, size or width.")

    def alert(self, title, message=""):
        self.start()
        self.messagebox.showinfo(to_text(title), to_text(message), parent=self.root)

    def close(self, window):
        if not isinstance(window, Widget) or window.kind != "window":
            raise Fail("close() needs a window.")
        if window.tk in self.windows:
            self.windows.remove(window.tk)
            window.tk.destroy()
        if not self.windows:
            self.shutdown()

    def shutdown(self):
        if self.root is not None:
            self.root.quit()
            self.root.destroy()
            self.root = None
            self.windows = []

    def run(self):
        if self.windows:
            self.root.mainloop()


def create_gui(interp):
    return Gui(interp)
