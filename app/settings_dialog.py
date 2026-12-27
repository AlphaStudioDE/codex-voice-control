import ctypes
import time
import tkinter as tk
from math import sin
from tkinter import font as tkfont
from tkinter import ttk

import pywintypes
from PIL import Image, ImageDraw, ImageTk

from bar_art import WAVE_PALETTES, application_icon, wave_frame
from branding import APP_NAME
from chimes import DEFAULT_SOUNDS, NOTES, TONES, play_chime
from localization import AUTO, CATALOG, RTL_LANGUAGES, SPEECH_LOCALES, strings
from settings_art import (
    BG,
    CYAN,
    FONT,
    INK,
    INPUT,
    MUTED,
    RULE,
    SEMIBOLD,
    RoundedFrame,
    SettingsCombobox,
    control_icon,
    preview_art,
    scope_background,
    signature,
    style_settings,
    switch_art,
    tone_levels,
)
from voice_settings import LAYOUTS, default_phrases, load_phrases, save_phrases

WIDTHS = {"split": 1056, "sidebar": 866, "compact": 670}
SECTIONS = ("sounds", "phrases", "chat", "languages")


class LayoutPicker(tk.Frame):
    """Three persistent view controls with localized names and arrow-key navigation."""

    def __init__(self, parent, scale):
        super().__init__(parent, bg=BG)
        self.index = -1
        self.names = ()
        self.caption = tk.Label(self, bg=BG, fg=MUTED, font=("Segoe UI", 9), anchor="e")
        self.caption.grid(row=0, column=0, padx=(0, 10))
        self.buttons = []
        self.icons = {}
        for i, layout in enumerate(LAYOUTS):
            for selected in (False, True):
                self.icons[i, selected] = control_icon(self, layout, round(18 * scale), CYAN if selected else MUTED)
            button = ttk.Button(self, style="Layout.TButton", width=-1, cursor="hand2",
                                command=lambda index=i: self.choose(index))
            button.grid(row=0, column=i + 1, padx=(2, 0))
            for event in ("<Enter>", "<FocusIn>"):
                button.bind(event, lambda _, index=i: self.caption.configure(text=self.names[index]))
            for event in ("<Leave>", "<FocusOut>"):
                button.bind(event, lambda _: self.caption.configure(text=self.hint))
            button.bind("<Left>", lambda _: self.step(-1))
            button.bind("<Right>", lambda _: self.step(1))
            self.buttons.append(button)

    def set_labels(self, labels):
        self.hint = labels["appearance"]
        self.names = [labels[f"style_{layout}"] for layout in LAYOUTS]
        self.caption.configure(text=self.hint)
        for button, name in zip(self.buttons, self.names):
            button.configure(text=name)

    def current(self, index=None):
        if index is not None:
            self.index = index
            for i, button in enumerate(self.buttons):
                selected = i == index
                button.configure(image=self.icons[i, selected], takefocus=selected)
                button.state(["selected" if selected else "!selected"])
        return self.index

    def choose(self, index):
        if index != self.index:
            self.current(index)
            self.event_generate("<<LayoutChanged>>")

    def step(self, offset):
        self.choose((self.index + offset) % len(LAYOUTS))
        self.buttons[self.index].focus_set()
        self.caption.configure(text=self.names[self.index])
        return "break"


class SettingsDialog(tk.Toplevel):
    def __init__(self, parent, on_save, submit_check, wave_state, submit_chats=None):
        super().__init__(parent)
        self.check_job = self.chat_job = self.wave_job = self.size_job = None
        self.requested_width = None
        self.scroll_bounds = None
        self.canvas_width = None
        self.placements = {}
        self.grid_columns = None
        self.narrow = False
        self.withdraw()
        self.configure(bg=BG)
        style_settings(self)
        self.icon_image = ImageTk.PhotoImage(application_icon(), master=self)
        self.iconphoto(False, self.icon_image)
        self.dpi_scale = max(1, self.winfo_fpixels("1i") / 96)
        self.icons = {}
        try:
            self.current = load_phrases()
            self.notice = None
        except (OSError, ValueError):
            self.current = default_phrases()
            self.notice = "invalid"
        self.on_save = on_save
        self.submit_check = submit_check
        self.submit_chats = submit_chats
        self.wave_state = wave_state
        self.layout = self.current.layout
        self.section = "sounds"
        self.chat_id = self.current.chat_id
        self.chats = []
        self.chat_notice = None
        self.chat_controls_visible = False
        self.wave_photo = None
        self.locales = sorted(CATALOG, key=lambda code: CATALOG[code]["name"].casefold())
        self.languages = [AUTO, *sorted(SPEECH_LOCALES, key=lambda code:
                                        CATALOG[SPEECH_LOCALES[code]]["name"].casefold())]
        self.captions = {}
        self.groups = {}
        self.headings = {}
        self.editors = {}
        self.choices = {}

        self.nav_columns = None
        self.nav_font = tkfont.Font(self, font=SEMIBOLD)
        self.preview_images = {}
        self.previewing = None
        self.ready = False
        self.dirty = False
        self.margin = self.px(24)
        self.build_header()

        area = tk.Frame(self, bg=BG)
        area.pack(fill="both", expand=True, padx=(self.margin, self.margin - 13))
        self.canvas = tk.Canvas(area, bg=BG, highlightthickness=0, width=1, height=1)
        scrollbar = ttk.Scrollbar(area, orient="vertical", command=self.canvas.yview,
                                  style="Settings.Vertical.TScrollbar")
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True, padx=(0, 5))
        self.canvas.configure(yscrollcommand=lambda first, last: self.scroll_indicator(scrollbar, first, last))
        self.content = tk.Frame(self.canvas, bg=BG)
        self.content_id = self.canvas.create_window(0, 0, window=self.content, anchor="nw")
        self.content.bind("<Configure>", self.update_scroll)
        self.canvas.bind("<Configure>", self.resize_content)

        self.navigation = tk.Frame(self.content, bg=BG)
        self.nav_buttons = {}
        self.nav_cells = {}
        self.nav_marks = {}
        self.split_rules = [tk.Frame(self.content, bg=RULE, height=1) for _ in range(2)]
        self.vertical_rule = tk.Frame(self.content, bg=RULE, width=1)
        for key in SECTIONS:
            self.groups[key] = tk.Frame(self.content, bg=BG)
            title = self.headings[key] = self.label(self.groups[key], color=INK, font=("Segoe UI Semibold", 13))
            self.decorate(title, key, color=CYAN)
            cell = self.nav_cells[key] = tk.Frame(self.navigation, bg=BG)
            button = self.nav_buttons[key] = self.button(cell, lambda item=key: self.show_section(item),
                                                        style="Tab")
            button.pack(fill="both", expand=True)
            self.nav_marks[key] = tk.Frame(cell, height=2, bg=RULE)
            for direction, delta in (("Left", -1), ("Right", 1), ("Up", -1), ("Down", 1)):
                button.bind(f"<{direction}>", lambda _, n=delta: self.step_section(n))
            button.bind("<Return>", lambda event: event.widget.invoke())
        self.build_languages()
        self.build_phrases()
        self.build_sounds()
        self.build_chat()
        self.build_footer()
        self.translate(self.languages.index(self.current.speech_language))
        self.interface.bind("<<ComboboxSelected>>", lambda _: self.translate(self.speech.current()))
        self.bind("<<ComboboxSelected>>", self.edited, add="+")
        self.bind("<Escape>", lambda _: self.destroy())
        self.bind("<Control-s>", lambda _: self.save())
        self.bind("<Control-Tab>", lambda _: self.step_section(1))
        self.bind("<Control-Shift-Tab>", lambda _: self.step_section(-1))
        self.bind("<MouseWheel>", self.scroll)
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.resize_window()
        self.arrange()
        self.update_idletasks()
        self.set_dark_titlebar()
        self.ready = True
        self.deiconify()
        self.draw_wave()

    def px(self, value):
        return round(value * self.dpi_scale)

    def build_header(self):
        self.chrome = tk.Frame(self, bg=BG)
        self.chrome.pack(fill="x")
        row = tk.Frame(self.chrome, bg=BG)
        row.pack(fill="x", padx=self.margin, pady=(self.px(17), self.px(6)))
        self.brand = signature(self, self.px(27))
        self.label(row, image=self.brand).pack(side="left", padx=(0, 9))
        self.layout_choice = LayoutPicker(row, self.dpi_scale)
        self.layout_choice.pack(side="right")
        self.layout_choice.bind("<<LayoutChanged>>", self.change_layout)
        self.brand_name = self.label(row, APP_NAME, color=INK, font=("Segoe UI Semibold", 15))
        self.brand_name.pack(side="left", fill="x", expand=True)
        self.wave = tk.Canvas(self.chrome, bg=BG, width=1, height=self.px(75), highlightthickness=0)
        self.wave.pack(fill="x", padx=self.margin, pady=(0, self.px(10)))
        self.wave_item = self.wave.create_image(0, 0, anchor="nw")

    def build_footer(self):
        self.bottom = tk.Frame(self, bg=BG)
        self.bottom.pack(fill="x")
        tk.Frame(self.bottom, bg=RULE, height=1).pack(fill="x")
        self.actions = tk.Frame(self.bottom, bg=BG, padx=self.margin, pady=self.px(16))
        self.actions.pack(fill="x")
        self.actions.columnconfigure(1, weight=1)
        self.feedback = tk.StringVar(self)
        self.message = self.label(self.actions, color=CYAN, textvariable=self.feedback, wraplength=250)
        self.message.grid(row=1, column=1, sticky="ew", padx=12)
        self.check_button = self.button(self.actions, self.check)
        self.decorate(self.check_button, "check", color=MUTED)
        self.check_button.grid(row=1, column=0, sticky="w")
        self.save_button = self.button(self.actions, self.save, style="Accent")
        self.decorate(self.save_button, "save", color="#102120")
        self.save_button.grid(row=1, column=2, sticky="e")

    @staticmethod
    def label(parent, text="", *, bg=BG, color=MUTED, font=FONT, **options):
        return tk.Label(parent, text=text, bg=bg, fg=color, font=font, anchor="w", bd=0, padx=0, pady=0,
                        **options)

    @staticmethod
    def combo(parent, **options):
        return SettingsCombobox(parent, state="readonly", style="Settings.TCombobox", font=FONT,
                                cursor="hand2", **options)

    @staticmethod
    def button(parent, command, style="Settings"):
        return ttk.Button(parent, command=command, style=f"{style}.TButton", width=-1, cursor="hand2")

    def decorate(self, widget, name, color=INK):
        key = name, color
        if key not in self.icons:
            size = 19 if name in SECTIONS else 16
            self.icons[key] = control_icon(self, name, self.px(size), color, gap=self.px(8))
        widget.configure(compound="left", image=self.icons[key])

    def build_languages(self):
        group = self.groups["languages"]
        group.columnconfigure(0, weight=1)
        self.interface = self.combo(group, width=12, values=[CATALOG[code]["name"] for code in self.locales])
        self.interface.current(self.locales.index(self.current.ui_locale))
        self.speech = self.combo(group, width=12)
        for i, (key, box) in enumerate((("interface", self.interface), ("speech", self.speech))):
            caption = self.captions[key] = self.label(group, wraplength=220)
            caption.grid(row=1 + i * 2, column=0, sticky="ew", pady=(self.px(14 * i), 6))
            box.grid(row=2 + i * 2, column=0, sticky="ew")

    def build_phrases(self):
        group = self.groups["phrases"]
        group.columnconfigure(0, weight=1)
        for index, (key, lines) in enumerate((("starts", self.current.starts), ("stop", self.current.stops))):
            row = 1 + index * 2
            caption = self.captions[key] = self.label(group, wraplength=250)
            caption.grid(row=row, sticky="ew", pady=(8 * index, 4))
            well = RoundedFrame(group, outer=BG, fill=INPUT, radius=7)
            group.rowconfigure(row + 1, weight=1)
            well.grid(row=row + 1, sticky="nsew")
            well.rowconfigure(0, weight=1)
            well.columnconfigure(0, weight=1)
            editor = tk.Text(well, width=20, height=5 if index == 0 else 3, font=FONT, wrap="word",
                             undo=True, maxundo=40, spacing1=self.px(1), spacing3=self.px(1),
                             bg=INPUT, fg=INK, insertbackground=CYAN, selectbackground="#305252",
                             relief="flat", borderwidth=0, highlightthickness=0, padx=3, pady=3)
            editor.grid(row=0, column=0, sticky="nsew", padx=(8, 6), pady=6)
            editor.bind("<FocusIn>", lambda _, frame=well: frame.focus_edge(True))
            editor.bind("<FocusOut>", lambda _, frame=well: frame.focus_edge(False))
            scroll = ttk.Scrollbar(well, orient="vertical", command=editor.yview,
                                   style="Text.Settings.Vertical.TScrollbar")
            scroll.grid(row=0, column=1, sticky="ns", padx=(2, 5), pady=7)
            editor.configure(yscrollcommand=lambda first, last, bar=scroll: self.text_scroll(bar, first, last))
            editor.insert("1.0", "\n".join(lines))
            editor.edit_modified(False)
            editor.edit_reset()
            editor.bind("<<Modified>>", self.text_edited)
            # Text normally consumes Ctrl+Tab before the window shortcut sees it.
            editor.bind("<Control-Tab>", lambda _: self.step_section(1))
            editor.bind("<Control-Shift-Tab>", lambda _: self.step_section(-1))
            self.editors[key] = editor

    def build_sounds(self):
        group = self.groups["sounds"]
        group.columnconfigure(0, weight=1)
        self.sound_rows = {}
        self.sound_narrow = None
        for index, event in enumerate(DEFAULT_SOUNDS):
            if index:
                tk.Frame(group, bg=RULE, height=1).grid(row=index * 2, column=0, sticky="ew")
            row = self.sound_rows[event] = tk.Frame(group, bg=BG)
            row.grid(row=1 + index * 2, column=0, sticky="ew", pady=(self.px(12), self.px(12)))
            row.columnconfigure(0, weight=1)
            caption = self.captions[f"sound_{event}"] = self.label(row, wraplength=220, color=INK)
            self.decorate(caption, event, color=MUTED)
            choice = self.combo(row, height=len(TONES), width=17)
            preview = self.button(row, lambda name=event: self.preview(name), style="Preview")
            choice.bind("<<ComboboxSelected>>", lambda _, name=event: self.update_preview(name))
            preview.bind("<Return>", lambda e: e.widget.invoke())
            preview.bind("<Enter>", lambda _, name=event: self.preview_hint(name))
            preview.bind("<Leave>", lambda _: self.preview_hint(None))
            preview.bind("<FocusIn>", lambda _, name=event: self.preview_hint(name))
            preview.bind("<FocusOut>", lambda _: self.preview_hint(None))
            self.choices[event] = choice, preview
        group.bind("<Configure>", lambda event: self.arrange_sounds(event.width))
        self.arrange_sounds(self.px(590))

    def arrange_sounds(self, width):
        stacked = width < self.px(455)
        for event, (choice, preview) in self.choices.items():
            caption = self.captions[f"sound_{event}"]
            if self.sound_narrow != stacked:
                if stacked:
                    caption.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 7))
                    choice.grid(row=1, column=0, sticky="ew")
                else:
                    caption.grid(row=0, column=0, columnspan=1, sticky="ew", pady=0)
                    choice.grid(row=0, column=1, sticky="ew")
                preview.grid(row=int(stacked), column=1 if stacked else 2, sticky="e", padx=(self.px(12), 0))
            remaining = width - self.px(38)
            if not stacked:
                remaining -= choice.winfo_reqwidth() + preview.winfo_reqwidth() + self.px(12)
            caption.configure(wraplength=max(80, remaining))
        self.sound_narrow = stacked

    def preview_hint(self, event):
        if self.notice or not self.ready or (self.canvas_width or 0) < self.px(570):
            return
        text = ""
        if event is not None:
            _, button = self.choices[event]
            if not button.instate(["disabled"]):
                text = strings(self.locale)["preview"]
        self.feedback.set(text)

    def update_preview(self, event):
        choice, button = self.choices[event]
        tone = TONES[choice.current()]
        if self.previewing and self.previewing[0] == event:
            self.previewing = None
        if tone not in self.preview_images:
            self.preview_images[tone] = ImageTk.PhotoImage(preview_art(tone, self.px(23)), master=self)
        button.configure(image=self.preview_images[tone], compound="none")
        button.state(["disabled" if tone == "mute" else "!disabled"])

    def preview(self, event):
        choice, _ = self.choices[event]
        tone = TONES[choice.current()]
        if tone == "mute":
            return
        if self.previewing and time.monotonic() - self.previewing[2] < self.previewing[3]:
            return
        if self.previewing:
            self.update_preview(self.previewing[0])
        play_chime(tone, preview=True)
        if tone in NOTES:
            duration = max(note.start + note.duration for note in NOTES[tone])
            self.previewing = event, tone, time.monotonic(), duration

    def preview_level(self, now):
        event, tone, start, duration = self.previewing
        progress = (now - start) / duration
        if progress >= 1:
            self.update_preview(event)
            return 0
        frame = preview_art(tone, self.px(23)).copy()
        x = round(frame.height * 1.2 + progress * (frame.width - frame.height * 1.2))
        draw = ImageDraw.Draw(frame)
        draw.line((x, 0, x, frame.height), fill=INK, width=2)
        self.playhead = ImageTk.PhotoImage(frame, master=self)
        self.choices[event][1].configure(image=self.playhead)
        return float(tone_levels(tone, 32)[int(32 * progress)])

    def build_chat(self):
        group = self.groups["chat"]
        group.columnconfigure(0, weight=1)
        self.captions["chat_mode"] = self.label(group, wraplength=250)
        self.captions["chat_mode"].grid(row=1, columnspan=2, sticky="ew", pady=(0, 4))
        self.chat_mode = self.combo(group, width=16)
        self.chat_mode.grid(row=2, columnspan=2, sticky="ew")
        self.chat_mode.bind("<<ComboboxSelected>>", lambda _: self.update_chat_controls())
        self.chat_choice = self.combo(group, width=16)
        self.chat_choice.bind("<<ComboboxSelected>>", self.select_chat)
        self.chat_refresh = self.button(group, self.refresh_chats, style="Refresh")
        self.decorate(self.chat_refresh, "refresh")
        self.chat_note = self.label(group, wraplength=320, color=CYAN)
        self.auto_replay = tk.BooleanVar(self, value=self.current.auto_replay)
        self.switches = [switch_art(self, state, round(20 * self.dpi_scale)) for state in (False, True)]
        self.replay_check = tk.Checkbutton(
            group, variable=self.auto_replay, command=self.edited, bg=BG, fg=INK, selectcolor=BG,
            image=self.switches[0], selectimage=self.switches[1], indicatoron=False, compound="left",
            relief="flat", offrelief="flat", borderwidth=0, padx=0, pady=4,
            activebackground=BG, activeforeground=CYAN, highlightthickness=1,
            highlightbackground=BG, highlightcolor=CYAN, anchor="w", justify="left", font=FONT,
            wraplength=300, cursor="hand2", takefocus=True,
        )
        group.bind("<Configure>", self.wrap_chat, add="+")
        self.replay_check.grid(row=5, columnspan=2, sticky="ew", pady=(9, 0))

    def wrap_chat(self, event):
        width = max(120, event.width - 44 - self.switches[0].width())
        self.replay_check.configure(wraplength=width)
        self.chat_note.configure(wraplength=width)

    @property
    def locale(self):
        return self.locales[self.interface.current()]

    def translate(self, language_index):
        labels = strings(self.locale)
        self.update_title()
        rtl = CATALOG[self.locale]["speech"] in RTL_LANGUAGES
        for key, caption in self.captions.items():
            caption.configure(text=labels[key], anchor="e" if rtl else "w",
                              justify="right" if rtl else "left")
        self.message.configure(anchor="e" if rtl else "w", justify="right" if rtl else "left")
        self.speech.configure(values=[labels["auto"], *(
            CATALOG[SPEECH_LOCALES[language]]["name"] for language in self.languages[1:]
        )])
        self.speech.current(language_index)
        self.layout_choice.set_labels(labels)
        self.layout_choice.current(LAYOUTS.index(self.layout))
        self.fit_header(self.canvas_width or self.px(WIDTHS[self.layout] - 50))
        for event, (choice, preview) in self.choices.items():
            index = choice.current()
            choice.configure(values=[labels[f"tone_{tone}"] for tone in TONES])
            choice.current(TONES.index(self.current.sounds[event]) if index < 0 else index)
            preview.configure(text=labels["preview"])
            self.update_preview(event)
        self.check_button.configure(text=labels["check"])
        self.save_button.configure(text=labels["save"])
        mode = self.chat_mode.current()
        self.chat_mode.configure(values=(labels["chat_last"], labels["chat_fixed"]))
        self.chat_mode.current(int(self.current.chat_id is not None) if mode < 0 else mode)
        self.chat_refresh.configure(text=labels["chat_refresh"])
        self.replay_check.configure(text=labels["auto_replay"], anchor="e" if rtl else "w",
                                    justify="right" if rtl else "left", compound="right" if rtl else "left")
        self.update_chat_controls()
        self.report(self.notice)
        self.label_sections()

    def label_sections(self):
        labels = strings(self.locale)
        for key in SECTIONS:
            self.headings[key].configure(text=labels[key])
        self.arrange_navigation()
        self.queue_fit()

    def edited(self, _event=None):
        if not self.ready:
            return
        phrases = (self.editors[k].get("1.0", "end-1c") for k in ("starts", "stop"))
        self.dirty = (
            (self.locale, self.languages[self.speech.current()], self.layout, self.auto_replay.get())
            != (self.current.ui_locale, self.current.speech_language, self.current.layout, self.current.auto_replay)
            or (self.chat_mode.current() == 1) != (self.current.chat_id is not None)
            or (self.chat_mode.current() == 1 and self.chat_id != self.current.chat_id)
            or any(TONES[box.current()] != self.current.sounds[event] for event, (box, _) in self.choices.items())
            or tuple(phrases) != ("\n".join(self.current.starts), "\n".join(self.current.stops))
        )
        self.update_title()
        if self.notice == "saved":
            self.report(None)

    def text_edited(self, event):
        if event.widget.edit_modified():
            event.widget.edit_modified(False)
            self.edited()

    def update_title(self):
        prefix = "* " if self.dirty else ""
        self.title(f'{prefix}{APP_NAME} · {strings(self.locale)["settings"]}')

    def update_chat_controls(self):
        fixed = self.chat_mode.current() == 1
        if fixed != self.chat_controls_visible:
            if fixed:
                self.chat_choice.grid(row=3, column=0, sticky="ew", pady=(8, 0))
                self.chat_refresh.grid(row=3, column=1, padx=(8, 0), pady=(8, 0))
                self.chat_note.grid(row=4, columnspan=2, sticky="ew", pady=(7, 0))
            else:
                for widget in (self.chat_choice, self.chat_refresh, self.chat_note):
                    widget.grid_remove()
            self.chat_controls_visible = fixed
        if not fixed:
            return
        notice = strings(self.locale)[self.chat_notice] if self.chat_notice else ""
        if notice != self.chat_note.cget("text"):
            self.chat_note.configure(text=notice)
        if self.chat_notice is None and not self.chats and self.groups["chat"] in self.placements:
            self.refresh_chats()

    def select_chat(self, _event=None):
        index = self.chat_choice.current()
        if index >= 0:
            self.chat_id = self.chats[index][0]
            self.chat_notice = None
            self.update_chat_controls()

    def refresh_chats(self):
        if self.submit_chats is None or self.chat_job is not None:
            return
        self.chat_notice = "chat_loading"
        self.update_chat_controls()
        self.chat_refresh.state(["disabled"])
        pending = self.submit_chats()

        def receive():
            if not pending.done():
                self.chat_job = self.after(80, receive)
                return
            self.chat_job = None
            self.chat_refresh.state(["!disabled"])
            try:
                self.chats = pending.result()
            except (OSError, RuntimeError, ValueError):
                self.chat_notice = "chat_error"
            else:
                self.chat_choice.configure(values=[title for _, title in self.chats])
                index = next((i for i, (key, _) in enumerate(self.chats) if key == self.chat_id), None)
                if index is not None:
                    self.chat_choice.current(index)
                    self.chat_notice = None
                else:
                    self.chat_choice.set("")
                    self.chat_notice = ("chat_missing" if self.chat_id else
                                        "chat_choose" if self.chats else "chat_empty")
            self.update_chat_controls()

        self.chat_job = self.after(80, receive)

    def resize_window(self):
        self.requested_width = round(WIDTHS[self.layout] * self.dpi_scale)
        self.queue_fit()

    def queue_fit(self):
        if self.size_job is None:
            # Let the child frames settle before sizing the visible window once.
            if self.ready and self.requested_width is None:
                self.size_job = self.after(20, self.fit_window)
            else:
                self.size_job = self.after_idle(self.fit_window)

    def fit_window(self):
        self.size_job = None
        available_width, available_height = self.work_area_size()
        width_limit, height_limit = max(1, available_width - 32), max(1, available_height - 64)
        preferred = self.requested_width or self.winfo_width()
        # A withdrawn Tk toplevel can report 200 px several times before Map.
        if getattr(self, "ready", True):
            self.requested_width = None
        min_width = min(width_limit, round(390 * getattr(self, "dpi_scale", 1)))
        width = min(width_limit, max(min_width, preferred))
        content_height = self.chrome.winfo_reqheight() + self.content.winfo_reqheight() + self.bottom.winfo_reqheight()
        height = min(height_limit, content_height)
        minimum = (min_width, 1)
        if self.minsize() != minimum:
            self.minsize(*minimum)
        if (width, height) != (self.winfo_width(), self.winfo_height()):
            self.geometry(f"{width}x{height}")

    def work_area_size(self):
        try:
            import win32api
            import win32con

            monitor = win32api.MonitorFromWindow(self.winfo_id(), win32con.MONITOR_DEFAULTTONEAREST)
            left, top, right, bottom = win32api.GetMonitorInfo(monitor)["Work"]
            return right - left, bottom - top
        except (OSError, pywintypes.error, tk.TclError):
            return self.winfo_screenwidth(), self.winfo_screenheight()

    def fit_header(self, width):
        switch = self.layout_choice
        caption_width = max(self.nav_font.measure(s) for s in (switch.hint, *switch.names))
        icons_width = sum(b.winfo_reqwidth() + 2 for b in switch.buttons)
        room = width - icons_width - self.brand.width() - 20
        size = 15 if room >= self.px(196) else 12 if room >= self.px(160) else 10
        self.brand_name.configure(font=("Segoe UI Semibold", size))
        if room < self.px(210) + caption_width:
            switch.caption.grid_remove()
        else:
            switch.caption.grid()

    def resize_content(self, event):
        if event.width == self.canvas_width:
            return
        self.canvas_width = event.width
        self.canvas.itemconfigure(self.content_id, width=event.width)
        self.narrow = event.width < self.px(940 if self.layout == "split" else 735)
        self.fit_header(event.width)
        self.wrap_message()
        self.arrange()

    def wrap_message(self):
        room = (self.canvas_width or self.px(590)) - self.check_button.winfo_reqwidth()
        room -= self.save_button.winfo_reqwidth() + self.px(30)
        if room < -self.px(15):
            self.check_button.grid_configure(columnspan=3, sticky="ew", pady=(0, self.px(7)))
            self.save_button.grid_configure(row=2, column=0, columnspan=3, sticky="ew")
        else:
            self.check_button.grid_configure(columnspan=1, sticky="w", pady=0)
            self.save_button.grid_configure(row=1, column=2, columnspan=1, sticky="e")
        if room < self.px(165):
            if self.feedback.get():
                self.message.configure(wraplength=max(100, (self.canvas_width or 390) - 12))
                self.message.grid(row=0, column=0, columnspan=3, sticky="ew", padx=0, pady=(0, 10))
            else:
                self.message.grid_remove()
        else:
            self.message.configure(wraplength=room)
            self.message.grid(row=1, column=1, columnspan=1, sticky="ew", padx=12, pady=0)

    def update_scroll(self, _event=None):
        bounds = self.canvas.bbox("all")
        if bounds and bounds != self.scroll_bounds:
            self.scroll_bounds = bounds
            self.canvas.configure(scrollregion=bounds)
            self.queue_fit()

    def scroll(self, event):
        if not isinstance(event.widget, (tk.Text, ttk.Combobox)):
            self.canvas.yview_scroll(-int(event.delta / 120), "units")

    @staticmethod
    def scroll_indicator(scrollbar, first, last):
        scrollbar.set(first, last)
        style = "Quiet.Vertical.TScrollbar" if float(first) == 0 and float(last) == 1 else "Settings.Vertical.TScrollbar"
        if scrollbar.cget("style") != style:
            scrollbar.configure(style=style)

    @staticmethod
    def text_scroll(scrollbar, first, last):
        scrollbar.set(first, last)
        if float(first) == 0 and float(last) == 1:
            scrollbar.grid_remove()
        elif not scrollbar.winfo_manager():
            scrollbar.grid()

    def change_layout(self, _event=None):
        self.layout = LAYOUTS[self.layout_choice.current()]
        self.narrow = (self.canvas_width or 0) < self.px(940 if self.layout == "split" else 735)
        self.resize_window()
        self.arrange()
        self.canvas.yview_moveto(0)
        self.edited()

    def show_section(self, section):
        self.section = section
        self.arrange()
        self.canvas.yview_moveto(0)

    def step_section(self, delta):
        if self.layout != "split":
            self.show_section(SECTIONS[(SECTIONS.index(self.section) + delta) % len(SECTIONS)])
            self.nav_buttons[self.section].focus_set()
        return "break"

    def arrange_navigation(self):
        if self.layout == "split":
            return
        labels = strings(self.locale)
        width = self.canvas_width or self.px(WIDTHS[self.layout] - 50)
        sidebar = self.layout == "sidebar" and not self.narrow
        widths = [self.nav_font.measure(labels[k]) + self.px(42) for k in SECTIONS]
        # A long translation can borrow room from the other column on small screens.
        pair_width = max(widths[::2]) + max(widths[1::2])
        cols = 1 if sidebar or width < pair_width else (4 if width >= 4 * max(widths) else 2)
        uniform = "nav" if width >= cols * max(widths) else ""
        if (cols, uniform) != self.nav_columns:
            for column in range(4):
                used = column < cols
                self.navigation.columnconfigure(column, weight=int(used), uniform=uniform if used else "")
            self.nav_columns = (cols, uniform)
        for index, key in enumerate(SECTIONS):
            selected = key == self.section
            cell, button, mark = self.nav_cells[key], self.nav_buttons[key], self.nav_marks[key]
            row, col = divmod(index, cols)
            cell.grid(row=row, column=col, sticky="nsew", pady=2 if sidebar else 0)
            button.configure(text=labels[key], style="Navigation.TButton" if sidebar else "Tab.TButton",
                             takefocus=selected)
            button.state(["selected" if selected else "!selected"])
            self.decorate(button, key, color=CYAN if selected else MUTED)
            if sidebar:
                mark.pack_forget()
            else:
                mark.configure(bg=CYAN if selected else RULE)
                mark.pack(fill="x")

    def arrange(self):
        placements = {}
        columns = ((1, 0, ""), (0, 0, ""), (0, 0, ""))
        narrow = self.narrow

        def place(widget, row, column=0, span=1, sticky="ew", padx=0, pady=0, rows=1):
            placements[widget] = {"row": row, "column": column, "columnspan": span,
                                  "sticky": sticky, "padx": padx, "pady": pady, "rowspan": rows}

        gap = self.px(20)
        if self.layout == "split":
            for key in SECTIONS:
                place(self.headings[key], 0, span=2 if key == "chat" else 1, pady=(0, self.px(9)))
            if narrow:
                for i, key in enumerate(SECTIONS):
                    place(self.groups[key], i, pady=(self.px(4), gap))
            else:
                columns = ((1, 0, "half"), (0, 0, ""), (1, 0, "half"))
                place(self.vertical_rule, 0, 1, sticky="ns", padx=gap, pady=(0, gap), rows=3)
                for col, top, bottom, rule in (
                    (0, "phrases", "languages", self.split_rules[0]),
                    (2, "sounds", "chat", self.split_rules[1]),
                ):
                    place(self.groups[top], 0, col, sticky="nsew", pady=(self.px(6), gap))
                    place(rule, 1, col, pady=(0, gap))
                    place(self.groups[bottom], 2, col, sticky="new", pady=(0, gap))
        else:
            self.arrange_navigation()
            if self.layout == "sidebar" and not narrow:
                columns = ((0, self.px(168), ""), (0, 0, ""), (1, 0, ""))
                place(self.navigation, 0, sticky="new", pady=(0, gap))
                place(self.vertical_rule, 0, 1, sticky="ns", padx=gap, pady=(0, gap))
                place(self.headings[self.section], 0, span=2 if self.section == "chat" else 1,
                      pady=(0, self.px(9)))
                place(self.groups[self.section], 0, 2, sticky="new", pady=(0, gap))
            else:
                place(self.navigation, 0)
                inset = self.px(5 if self.section == "sounds" else 20)
                place(self.groups[self.section], 1, pady=(inset, inset))
        if columns != self.grid_columns:
            for column, (weight, minsize, uniform) in enumerate(columns):
                self.content.columnconfigure(column, weight=weight, minsize=minsize, uniform=uniform)
            self.grid_columns = columns
        chat_became_visible = self.groups["chat"] not in self.placements and self.groups["chat"] in placements
        for widget in self.placements.keys() - placements.keys():
            widget.grid_remove()
        for widget, position in placements.items():
            if self.placements.get(widget) != position:
                widget.grid(**position)
        self.placements = placements
        if chat_became_visible:
            self.update_chat_controls()

    def report(self, key):
        self.notice = key
        if isinstance(key, OSError):
            self.feedback.set(key.strerror or str(key))
        else:
            self.feedback.set(strings(self.locale)[key] if key else "")
        self.wrap_message()
        self.queue_fit()

    def save(self):
        starts, stops = (self.editors[key].get("1.0", "end-1c").splitlines() for key in ("starts", "stop"))
        sounds = {event: TONES[choice.current()] for event, (choice, _) in self.choices.items()}
        chat_id = self.chat_id if self.chat_mode.current() == 1 else None
        if self.chat_mode.current() == 1 and chat_id is None:
            self.report("chat_choose")
            return
        if chat_id and self.chat_notice == "chat_missing":
            self.report("chat_missing")
            return
        try:
            saved = save_phrases(starts, stops, self.locale, self.languages[self.speech.current()],
                                 sounds, self.layout, chat_id, self.auto_replay.get())
        except ValueError:
            self.report("invalid")
        except OSError as exc:
            self.report(exc)
        else:
            self.current = saved
            self.dirty = False
            self.update_title()
            self.on_save(saved.ui_locale)
            self.report("saved")

    def check(self):
        self.check_button.state(["disabled"])
        self.report(None)
        pending = self.submit_check()

        def receive():
            if not pending.done():
                self.check_job = self.after(150, receive)
                return
            self.check_job = None
            try:
                self.report(pending.result())
            except (OSError, RuntimeError, ValueError, ImportError, pywintypes.error, pywintypes.com_error):
                self.report("check_failed")
            self.check_button.state(["!disabled"])

        self.check_job = self.after(150, receive)

    def draw_wave(self):
        now = time.monotonic()
        sample = self.preview_level(now) if self.previewing else 0
        width, height = self.wave.winfo_width(), self.wave.winfo_height()
        if width > 4 and height > 4 and self.winfo_viewable():
            level, palette = self.wave_state()
            if level < 0.02 or palette == WAVE_PALETTES["ready"]:
                palette = ((131, 118, 241), (109, 162, 255), (91, 223, 239), (173, 244, 233))
                level = .65 + .12 * sin(now * 1.65)
            if sample:
                level = max(level, .45 + sample * .55)
            frame = wave_frame(level, now * 1.4, width, palette)
            frame = frame.resize((width, height), Image.Resampling.BICUBIC)
            surface = scope_background(width, height).copy()
            surface.paste(frame, mask=frame.getchannel("A"))
            if self.wave_photo is None or self.wave_photo.width() != width or self.wave_photo.height() != height:
                self.wave_photo = ImageTk.PhotoImage(surface, master=self)
                self.wave.itemconfigure(self.wave_item, image=self.wave_photo)
            else:
                self.wave_photo.paste(surface)
        interval = 26 if self.previewing else 48 if self.winfo_viewable() else 220
        self.wave_job = self.after(interval, self.draw_wave)

    def set_dark_titlebar(self):
        try:
            import win32con
            import win32gui

            hwnd = win32gui.GetAncestor(self.winfo_id(), win32con.GA_ROOT)
            dark = ctypes.c_int(1)
            apply = ctypes.windll.dwmapi.DwmSetWindowAttribute
            apply.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint)
            for attribute in (20, 19):
                if apply(hwnd, attribute, ctypes.byref(dark), ctypes.sizeof(dark)) == 0:
                    break
            rounded = ctypes.c_int(2)
            apply(hwnd, 33, ctypes.byref(rounded), ctypes.sizeof(rounded))
        except (AttributeError, OSError):
            pass

    def destroy(self):
        for job in (self.check_job, self.chat_job, self.wave_job, self.size_job):
            if job is not None:
                self.after_cancel(job)
        super().destroy()
