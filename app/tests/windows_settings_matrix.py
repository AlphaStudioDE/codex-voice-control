"""Measure the Windows settings UI on an isolated desktop, without opening Codex."""

import sys
import uuid
from concurrent.futures import Future
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import win32api
import win32con
import win32service


def test_desktop():
    # Attach only this test thread. Do this before importing Tk. Do not request
    # switch access, display the desktop or fall back to the user's desktop.
    rights = (win32con.DESKTOP_CREATEMENU | win32con.DESKTOP_CREATEWINDOW |
              win32con.DESKTOP_ENUMERATE | win32con.DESKTOP_READOBJECTS | win32con.DESKTOP_WRITEOBJECTS)
    desktop = win32service.CreateDesktop(f"CvcTest_{uuid.uuid4().hex}", 0, rights, None)
    desktop.SetThreadDesktop()
    attached = win32service.GetThreadDesktop(win32api.GetCurrentThreadId())
    if attached.Detach() != int(desktop):
        raise RuntimeError("Cannot isolate the settings window.")
    # Tk owns helper windows until interpreter exit. Windows releases the
    # desktop together with this standalone test process.
    desktop.Detach()


def controls(window):
    for name in ("save_button", "check_button", "brand_name", "layout_choice",
                 "chat_refresh", "replay_check"):
        yield name, getattr(window, name), True
    for group in (window.nav_buttons, window.captions, window.headings):
        for name, widget in group.items():
            yield name, widget, True
    for name, widget in window.groups.items():
        yield name, widget, False
    for name, (choice, preview) in window.choices.items():
        yield name, choice, False
        yield f"{name} preview", preview, True
    for name in ("navigation", "chat_mode", "chat_choice", "interface", "speech"):
        yield name, getattr(window, name), False


def check_bounds(window, case):
    for name, widget, check_label in controls(window):
        if not widget.winfo_ismapped():
            continue
        x, y = widget.winfo_x(), widget.winfo_y()
        width, height = widget.winfo_width(), widget.winfo_height()
        parent = widget.master
        if (min(x, y) < -1 or x + width > parent.winfo_width() + 1
                or y + height > parent.winfo_height() + 1):
            raise AssertionError(f"{case} {name} extends outside its container")
        if check_label and width < widget.winfo_reqwidth() - 3:
            raise AssertionError(f"{case} {name} needs {widget.winfo_reqwidth()} px, got {width}")


def measure(dpi, narrow):
    import tkinter as tk

    import settings_dialog as ui
    from bar_art import WAVE_PALETTES
    from voice_settings import LAYOUTS, default_phrases

    chat = "019a0000-0000-7000-8000-000000000001"
    chats = Future()
    chats.set_result([(chat, "Test")])
    root = tk.Tk()
    root.withdraw()
    root.tk.call("tk", "scaling", dpi / 72)
    errors = []
    root.report_callback_exception = lambda _, error, tb: errors.append(error)
    count = 0
    try:
        for layout in LAYOUTS:
            prefs = replace(default_phrases("pl-PL"), layout=layout, chat_id=chat)
            with patch.object(ui, "load_phrases", return_value=prefs):
                window = ui.SettingsDialog(root, lambda *_: None, lambda: None,
                                           lambda: (0, WAVE_PALETTES["ready"]), lambda: chats)
            root.update()
            if narrow:
                window.geometry(f"{window.px(390)}x{window.winfo_height()}")
                root.update()
            window.after_cancel(window.wave_job)
            window.wave_job = None
            for locale in ui.CATALOG:
                window.interface.current(window.locales.index(locale))
                window.translate(window.speech.current())
                for section in (ui.SECTIONS if layout != "split" else ("sounds",)):
                    window.show_section(section)
                    root.update_idletasks()
                    if errors:
                        raise errors[0]
                    check_bounds(window, (dpi, window.winfo_width(), layout, locale, section))
                    count += 1
            window.destroy()
            root.update()
        if errors:
            raise errors[0]
        print(f"{dpi} dpi, {'minimum' if narrow else 'default'} width: {count} views OK", flush=True)
    finally:
        root.destroy()


if __name__ == "__main__":
    test_desktop()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    for dpi, narrow in ((96, False), (96, True), (144, True)):
        measure(dpi, narrow)
