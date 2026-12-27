import io
import tkinter as tk
import wave
from functools import lru_cache
from math import pi, sin
from tkinter import ttk

import numpy as np
from PIL import Image, ImageDraw, ImageTk

from chimes import chime_wave

BG, INPUT = "#16181b", "#222529"
INK, MUTED, EDGE = "#f4f5f6", "#b0b6be", "#393e44"
CYAN, ACCENT, RULE = "#8ae7db", "#a9b5c5", "#2c3035"
FONT = ("Segoe UI", 10)
SEMIBOLD = ("Segoe UI Semibold", 10)


def icon_image(name, size, color=INK):
    """Draw at four times the design size, then downsample at the window DPI."""
    scale = 5
    image = Image.new("RGBA", (20 * scale, 20 * scale))
    draw = ImageDraw.Draw(image)

    def xy(x, y):
        return round(x * scale), round(y * scale)

    def box(x0, y0, x1, y1):
        return xy(x0, y0) + xy(x1, y1)

    def stroke(*points, ink=color, weight=7):
        line = [xy(x, y) for x, y in points]
        draw.line(line, fill=ink, width=weight, joint="curve")
        r = (weight - 1) // 2
        for x, y in (line[0], line[-1]):
            draw.ellipse((x - r, y - r, x + r, y + r), fill=ink)

    if name == "sounds":
        for i, amplitude in enumerate((2.3, 5, 8, 4, 2)):
            stroke((2 + i * 4, 10 - amplitude), (2 + i * 4, 10 + amplitude), weight=8)
    elif name == "phrases":
        draw.rounded_rectangle(box(6.6, 1.6, 13.4, 12.6), radius=17, outline=color, width=7)
        draw.arc(box(3.5, 2, 16.5, 15.4), 0, 180, fill=color, width=7)
        stroke((10, 15), (10, 18))
        stroke((7, 18), (13, 18))
    elif name in ("chat", "spoken"):
        draw.rounded_rectangle(box(1.7, 3, 18.3, 15), radius=17, outline=color, width=7)
        draw.rectangle(box(5, 13.5, 10, 15.2), fill=BG)
        stroke((5, 14.5), (5, 18), (10, 14.5))
        if name == "chat":
            stroke((6, 7.6), (14, 7.6))
            stroke((6, 10.5), (10, 10.5))
        else:
            for i, a in enumerate((1, 2.4, 1.3)):
                stroke((7 + i * 3, 9 - a), (7 + i * 3, 9 + a))
    elif name == "languages":
        draw.ellipse(box(1.5, 1.5, 18.5, 18.5), outline=color, width=7)
        draw.ellipse(box(6, 1.5, 14, 18.5), outline=color, width=6)
        stroke((2, 10), (18, 10))
    elif name in ("connected", "disconnected"):
        stroke((8, 4), (5, 4), (3, 6), (3, 14), (5, 16), (8, 16))
        if name == "connected":
            stroke((17, 10), (7, 10))
            stroke((11, 6), (7, 10), (11, 14))
        else:
            stroke((7, 10), (17, 10))
            stroke((13, 6), (17, 10), (13, 14))
    elif name in ("ready", "check"):
        draw.ellipse(box(1.8, 1.8, 18.2, 18.2), outline=color, width=7)
        stroke((6, 10), (9, 13), (14.4, 7.2))
    elif name == "save":
        stroke((3, 10), (8, 15), (17, 5), weight=9)
    elif name == "refresh":
        draw.arc(box(3, 3, 17, 17), 0, 300, fill=color, width=7)
        stroke((16, 2), (16, 7), (11, 7))
    elif name in ("split", "sidebar", "compact"):
        draw.rounded_rectangle(box(1.2, 2.8, 18.8, 17.2), radius=12, outline=color, width=7)
        if name == "compact":
            stroke((2.5, 7.5), (17.5, 7.5))
            stroke((7.2, 4), (7.2, 7))
        else:
            x = 10 if name == "split" else 7
            stroke((x, 4), (x, 16))
            if name == "sidebar":
                draw.rectangle(box(3.4, 5.2, 5, 14.8), fill=color)
    elif name == "mute":
        stroke((2, 8), (5, 8), (9, 4), (9, 16), (5, 12), (2, 12), (2, 8))
        stroke((13, 8), (17, 12))
        stroke((13, 12), (17, 8))
    return image.resize((size, size), Image.Resampling.LANCZOS)


def control_icon(master, name, size=18, color=INK, gap=0):
    image = icon_image(name, size, color)
    if gap:
        padded = Image.new("RGBA", (size + gap, size))
        padded.paste(image)
        image = padded
    return ImageTk.PhotoImage(image, master=master)


def signature(master, height):
    """The three crossing strokes of the application icon, without a tile."""
    image = Image.new("RGBA", (220, 150))
    draw = ImageDraw.Draw(image)
    for offset, color in ((-24, "#a89bff"), (24, "#60b8fc"), (0, CYAN)):
        line = []
        for x in range(8, 213):
            u = (x - 8) / 204
            y = 75 + (offset - 62 * sin(2 * pi * u)) * sin(pi * u)
            line.append((x, y))
        draw.line(line, fill=color, width=10, joint="curve")
    return ImageTk.PhotoImage(image.resize((round(height * 1.47), height), Image.Resampling.LANCZOS),
                              master=master)


@lru_cache(maxsize=3)
def scope_background(width, height):
    """Static guide points for the settings waveform, independent of the desktop overlay."""
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    middle = height // 2
    step = max(8, round(height / 8))
    for x in range(width // 2 % step, width, step):
        for y in range(middle % step, height, step):
            if 3 < y < height - 4:
                draw.point((x, y), fill="#40464e" if y == middle else "#30343a")
    for x in range(width // 2 % (5 * step), width, step * 5):
        for y in (3, height - 5):
            draw.line((x, y, x, y + 2), fill="#484c51")
    return image


@lru_cache(maxsize=40)
def tone_levels(tone, bars):
    """Peak envelope of the same PCM data played by the preview button."""
    with wave.open(io.BytesIO(chime_wave(tone)), "rb") as source:
        pcm = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2")
    # Emphasize changes in the signal so rising and falling two-note cues
    # with identical amplitude envelopes have distinguishable previews.
    slope = np.abs(np.diff(pcm.astype(np.float32), prepend=np.float32(0)))
    levels = np.maximum.reduceat(slope, np.arange(bars) * len(pcm) // bars)
    return tuple(np.sqrt(levels / max(1, levels.max())))


@lru_cache(maxsize=48)
def preview_art(tone, height):
    scale = 4
    h = height * scale
    w = round(3.8 * height) * scale
    image = Image.new("RGBA", (w, h))
    if tone == "mute":
        mark = icon_image("mute", height, MUTED)
        image = image.resize((w // scale, height))
        image.paste(mark, ((image.width - height) // 2, 0))
        return image
    draw = ImageDraw.Draw(image)
    draw.ellipse((2, 2, h - 3, h - 3), outline=CYAN, width=5)
    draw.polygon([(h * .41, h * .30), (h * .41, h * .70), (h * .72, h * .5)], fill=CYAN)
    if tone == "system":
        for x in (2.12, 2.48):
            for y in (.16, .52):
                draw.rectangle((x * h, y * h, (x + .31) * h, (y + .31) * h), fill=MUTED)
    else:
        levels = tone_levels(tone, 21)
        for i, level in enumerate(levels):
            x = round(h * 1.29 + i * (w - h * 1.38) / (len(levels) - 1))
            radius = round(h * .037)
            a = max(radius, int(level * .4 * h))
            draw.rounded_rectangle((x - radius, h // 2 - a, x + radius, h // 2 + a),
                                   radius=radius, fill="#94b7ba")
    return image.resize((w // scale, height), Image.Resampling.LANCZOS)


def switch_art(master, enabled, height):
    image = Image.new("RGBA", (176, 80))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, 145, 78), radius=39, fill=CYAN if enabled else "#50575e")
    x = 106 if enabled else 40
    draw.ellipse((x - 26, 14, x + 26, 66), fill=BG if enabled else INK)
    return ImageTk.PhotoImage(image.resize((round(height * 2.2), height), Image.Resampling.LANCZOS),
                              master=master)


@lru_cache(maxsize=16)
def rounded_surface(width, height, radius, fill, edge):
    scale = 3
    image = Image.new("RGBA", (width * scale, height * scale))
    painter = ImageDraw.Draw(image)
    painter.rounded_rectangle((1, 1, image.width - 2, image.height - 2),
                              radius=radius * scale, fill=fill, outline=edge, width=scale)
    return image.resize((width, height), Image.Resampling.LANCZOS)


@lru_cache(maxsize=16)
def frame_surface(width, height, radius, fill, edge):
    inset = radius + 2
    size = inset * 2 + 1
    if width < size or height < size:
        return rounded_surface(width, height, radius, fill, edge)
    tile = rounded_surface(size, size, radius, fill, edge)
    image = Image.new("RGBA", (width, height), fill)
    tile_edges = (0, inset, inset + 1, size)
    xs = (0, inset, width - inset, width)
    ys = (0, inset, height - inset, height)
    for row in range(3):
        for column in range(3):
            if row == column == 1:
                continue
            part = tile.crop((tile_edges[column], tile_edges[row],
                              tile_edges[column + 1], tile_edges[row + 1]))
            target = (xs[column + 1] - xs[column], ys[row + 1] - ys[row])
            if part.size != target:
                part = part.resize(target, Image.Resampling.NEAREST)
            image.paste(part, (xs[column], ys[row]))
    return image


class RoundedFrame(tk.Frame):
    def __init__(self, parent, *, outer, fill=BG, edge=EDGE, radius=13):
        super().__init__(parent, bg=outer)
        self.fill = fill
        self.edge = edge
        self.radius = radius
        self.plate = tk.Label(self, bg=outer, borderwidth=0, highlightthickness=0)
        self.plate.place(x=0, y=0, relwidth=1, relheight=1, bordermode="ignore")
        self.plate.lower()
        self.image = None
        self.surface_key = None
        self.bind("<Configure>", self.draw)

    def draw(self, _event=None):
        width, height = self.winfo_width(), self.winfo_height()
        key = width, height, self.radius, self.fill, self.edge
        if width < 3 or height < 3 or key == self.surface_key:
            return
        self.image = ImageTk.PhotoImage(
            frame_surface(*key), master=self,
        )
        self.surface_key = key
        self.plate.configure(image=self.image)

    def focus_edge(self, active):
        self.edge = CYAN if active else EDGE
        self.draw()


class SettingsCombobox(ttk.Combobox):
    def __init__(self, parent, **options):
        super().__init__(parent, **options)
        self.bind("<Enter>", lambda _: self.state(["alternate"]), add="+")
        self.bind("<Leave>", lambda _: self.state(["!alternate"]), add="+")
        self.bind("<MouseWheel>", self.scroll_form)

    def scroll_form(self, event):
        # A wheel gesture over a closed list must not change its selection.
        window = self.winfo_toplevel()
        if hasattr(window, "canvas"):
            window.canvas.yview_scroll(-int(event.delta / 120), "units")
        return "break"


def style_settings(window):
    root = window._root()
    if hasattr(root, "_settings_style_images"):
        return
    style = ttk.Style(root)
    style.theme_use("clam")
    images = root._settings_style_images = []

    def photo(image):
        result = ImageTk.PhotoImage(image, master=root)
        images.append(result)
        return result

    def element(name, base, states):
        # Tk tiles the center and edges on every repaint. Use a wide source to
        # cover each row in one pass while retaining the original minimum size.
        def image(colors):
            return photo(frame_surface(512, 46, 7, *colors))

        normal = image(base)
        variants = [(*state, image(colors)) for state, colors in states]
        style.element_create(name, "image", normal, *variants, border=7, padding=1,
                             width=29, height=29, sticky="nswe")

    def keep_corner_background(name, outer):
        # The transparent corners must blend with the parent in every state.
        style.map(name, background=[(state, outer) for state in ("disabled", "pressed", "active")])

    for label, background, foreground, hover, outline in (
        ("Settings", BG, INK, "#262a2e", "#44494e"),
        ("Preview", BG, CYAN, "#222c2e", BG),
        ("Refresh", INPUT, INK, "#30363a", EDGE),
        ("Accent", CYAN, "#102120", "#aff6eb", CYAN),
        ("Tab", BG, MUTED, "#202327", BG),
        ("Navigation", BG, MUTED, "#202327", BG),
        ("Layout", "#222529", MUTED, "#32363b", "#222529"),
    ):
        name = f"{label}.TButton"
        plate = f"{label}.RoundedButton.border"
        selected = "#364144" if label == "Layout" else "#233033" if label == "Navigation" else BG
        element(plate, (background, outline), [
            (("disabled",), (BG, BG) if label == "Preview" else (INPUT, EDGE)),
            (("pressed",), (hover, CYAN)),
            (("focus", "selected"), (selected, CYAN)),
            (("focus",), (background, CYAN)),
            (("selected",), (selected, selected)),
            (("active",), (hover, hover if outline == background else "#717d84")),
        ])
        style.layout(name, [(plate, {"sticky": "nswe", "children": [
            ("Button.padding", {"sticky": "nswe", "children": [
                ("Button.label", {"sticky": "nswe"}),
            ]}),
        ]})])
        style.configure(name, font=SEMIBOLD, padding=(12, 8), background=BG, foreground=foreground)
        keep_corner_background(name, BG)
        colors = [("disabled", "#929ba3")]
        if label in ("Navigation", "Tab"):
            colors.extend([("selected", CYAN), ("active", INK)])
        style.map(name, foreground=colors)

    style.configure("Tab.TButton", anchor="center", padding=(4, 10))
    style.configure("Navigation.TButton", anchor="w", padding=(14, 11))
    style.configure("Layout.TButton", padding=(10, 7))
    style.configure("Preview.TButton", padding=(6, 6))
    style.configure("Accent.TButton", padding=(22, 10))
    style.configure("Settings.TButton", padding=(14, 10))

    plate = "Settings.RoundedCombobox.field"
    element(plate, (INPUT, EDGE), [
        (("focus",), (INPUT, CYAN)),
        (("alternate", "!disabled"), (INPUT, "#717f84")),
        (("active",), (INPUT, "#717f84")),
    ])
    arrow = Image.new("RGBA", (72, 54))
    ImageDraw.Draw(arrow).line([(20, 21), (35, 34), (50, 21)],
                              fill=ACCENT, width=5, joint="curve")
    arrow_name = "Settings.RoundedCombobox.downarrow"
    style.element_create(arrow_name, "image", photo(arrow.resize((24, 18), Image.Resampling.LANCZOS)),
                         sticky="")
    style.layout("Settings.TCombobox", [(plate, {"sticky": "nswe", "children": [
        (arrow_name, {"side": "right"}),
        ("Combobox.padding", {"sticky": "nswe", "children": [
            ("Combobox.textarea", {"sticky": "nswe"}),
        ]}),
    ]})])
    style.configure("Settings.TCombobox", padding=(12, 8, 6, 8), font=FONT, foreground=INK, background=BG,
                    fieldbackground=INPUT, selectbackground="#305252", selectforeground=INK,
                    insertcolor=INK)
    style.map("Settings.TCombobox", fieldbackground=[("readonly", INPUT)],
              foreground=[("readonly", INK)])
    keep_corner_background("Settings.TCombobox", BG)
    thumb = photo(rounded_surface(8, 21, 4, "#505962", "#505962"))
    style.element_create("Settings.Scrollbar.thumb", "image", thumb, border=4, sticky="nswe")
    style.layout("Settings.Vertical.TScrollbar", [
        ("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
            ("Settings.Scrollbar.thumb", {"sticky": "nswe"}),
        ]}),
    ])
    style.configure("Settings.Vertical.TScrollbar", troughcolor=BG, bordercolor=BG, background=BG)
    style.configure("Text.Settings.Vertical.TScrollbar", troughcolor=INPUT, bordercolor=INPUT, background=INPUT)
    empty_thumb = photo(Image.new("RGBA", (8, 21)))
    style.element_create("Quiet.Scrollbar.thumb", "image", empty_thumb, sticky="nswe")
    style.layout("Quiet.Vertical.TScrollbar", [
        ("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
            ("Quiet.Scrollbar.thumb", {"sticky": "nswe"}),
        ]}),
    ])
    style.configure("Quiet.Vertical.TScrollbar", troughcolor=BG, bordercolor=BG, background=BG)
    for name, value in {
        "background": INPUT, "foreground": INK, "selectBackground": "#305252",
        "selectForeground": INK, "font": FONT, "borderWidth": 0, "highlightThickness": 0,
    }.items():
        root.option_add(f"*TCombobox*Listbox.{name}", value)
