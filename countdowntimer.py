"""
Mirror Countdown Timer
----------------------
A small black-and-white countdown timer with a soft mirrored reflection.

Run:
    python mirror_countdown_timer.py

Controls:
    Space  - pause/resume
    R      - restart from original duration
    Esc    - close
"""

import tkinter as tk
from tkinter import simpledialog, messagebox
import time
import re
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont, ImageTk, ImageFilter
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


WINDOW_W = 420
WINDOW_H = 220
BACKGROUND = "black"
FOREGROUND = "white"
FONT_FAMILY = "Consolas"
MAIN_FONT_SIZE = 52
REFLECTION_FONT_SIZE = 70


def center_window(window, width=WINDOW_W, height=WINDOW_H):
    window.update_idletasks()

    screen_w = window.winfo_screenwidth()
    screen_h = window.winfo_screenheight()

    x = (screen_w - width) // 2
    y = (screen_h - height) // 2

    window.geometry(f"{width}x{height}+{x}+{y}")

def parse_duration(raw: str) -> int:
    """
    Accepts:
      90
      1:30
      01:30
      1:02:30
      10m
      1h 15m 20s
      2 minutes
    Returns total seconds.
    """
    if not raw or not raw.strip():
        raise ValueError("No time entered.")

    text = raw.strip().lower()

    # Colon formats: SS, MM:SS, HH:MM:SS
    if re.fullmatch(r"\d+(:\d{1,2}){0,2}", text):
        parts = [int(p) for p in text.split(":")]
        if len(parts) == 1:
            return parts[0]
        if len(parts) == 2:
            minutes, seconds = parts
            return minutes * 60 + seconds
        hours, minutes, seconds = parts
        return hours * 3600 + minutes * 60 + seconds

    # Word/unit formats.
    total = 0
    matches = re.findall(
        r"(\d+)\s*(hours?|hrs?|h|minutes?|mins?|m|seconds?|secs?|s)",
        text,
    )

    if matches:
        for number, unit in matches:
            n = int(number)
            if unit.startswith("h"):
                total += n * 3600
            elif unit.startswith("m"):
                total += n * 60
            elif unit.startswith("s"):
                total += n
        return total

    raise ValueError("Could not understand that time format.")


def format_time(seconds_left: int) -> str:
    seconds_left = max(0, int(seconds_left))
    hours = seconds_left // 3600
    minutes = (seconds_left % 3600) // 60
    seconds = seconds_left % 60

    if hours:
        return f"{hours:02}:{minutes:02}:{seconds:02}"
    return f"{minutes:02}:{seconds:02}"


class MirrorCountdown:
    def __init__(self, root: tk.Tk, total_seconds: int):
        self.root = root
        self.total_seconds = total_seconds
        self.remaining = total_seconds
        self.paused = False
        self.finished = False

        self.end_time = time.monotonic() + self.total_seconds
        self.pause_started = None

        self.root.title("Countdown")
        center_window(self.root)
        self.root.configure(bg=BACKGROUND)
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)

        self.canvas = tk.Canvas(
            self.root,
            width=WINDOW_W,
            height=WINDOW_H,
            bg=BACKGROUND,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self.main_font = (FONT_FAMILY, MAIN_FONT_SIZE, "normal")
        self.reflection_font = (FONT_FAMILY, REFLECTION_FONT_SIZE, "normal")

        self.root.bind("<space>", self.toggle_pause)
        self.root.bind("<r>", self.restart)
        self.root.bind("<R>", self.restart)
        self.root.bind("<Escape>", self.return_to_prompt)

        self.draw()
        self.tick()

    def toggle_pause(self, event=None):
        if self.finished:
            return

        self.paused = not self.paused

        if self.paused:
            self.pause_started = time.monotonic()
        else:
            pause_length = time.monotonic() - self.pause_started
            self.end_time += pause_length
            self.pause_started = None

    def restart(self, event=None):
        self.remaining = self.total_seconds
        self.paused = False
        self.finished = False
        self.pause_started = None
        self.end_time = time.monotonic() + self.total_seconds
        self.draw()

    def return_to_prompt(self, event=None):
        """
        Close only the active countdown window.
        The main program loop will reopen the time-entry prompt.
        """
        self.root.destroy()

    def tick(self):
        if not self.paused and not self.finished:
            self.remaining = max(0, round(self.end_time - time.monotonic()))

            if self.remaining <= 0:
                self.finished = True
                self.remaining = 0

        self.draw()
        self.root.after(100, self.tick)

    def get_font_path(self):
        """
        Try to find a clean monospace font on Windows first, then fall back.
        Pillow needs a real .ttf path to render high-quality mirrored text.
        """
        candidates = [
            r"C:\Windows\Fonts\consola.ttf",
            r"C:\Windows\Fonts\cour.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
        ]

        for candidate in candidates:
            if Path(candidate).exists():
                return candidate

        return None

    def draw_reflection(self, text: str):
        """
        Draws a true vertically inverted timer reflection using Pillow.
        If Pillow is not installed, it falls back to a simple subdued text echo.
        """
        if not PIL_AVAILABLE:
            self.canvas.create_text(
                WINDOW_W // 2,
                142,
                text=text,
                fill="#333333",
                font=self.reflection_font,
                anchor="center",
            )
            return

        img_w = WINDOW_W
        img_h = 74

        image = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)

        font_path = self.get_font_path()

        try:
            font = ImageFont.truetype(font_path, REFLECTION_FONT_SIZE) if font_path else ImageFont.load_default()
        except Exception:
            font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]

        x = (img_w - text_w) // 2
        y = 0

        # Render upright text, then mirror it horizontally only.
        # This keeps the reflection close to the clock instead of turning it upside down.
        draw.text((x, y - bbox[1]), text, fill=(255, 255, 255, 92), font=font)
        image = image.transpose(Image.FLIP_TOP_BOTTOM)
        image = image.filter(ImageFilter.GaussianBlur(radius=0.45))

        alpha = image.getchannel("A")

        # Gentle vertical fade so it feels like a reflection/glow instead of a duplicate clock.
        fade = Image.new("L", (img_w, img_h), 0)
        fade_pixels = fade.load()

        for yy in range(img_h):
            opacity = int(145 * max(0, 1 - (yy / img_h)) ** 1.35)
            for xx in range(img_w):
                fade_pixels[xx, yy] = opacity

        alpha = Image.composite(alpha, fade, fade)
        image.putalpha(alpha)

        self.reflection_photo = ImageTk.PhotoImage(image)
        self.canvas.create_image(
            WINDOW_W // 2,
            70,
            image=self.reflection_photo,
            anchor="n",
        )

    def draw(self):
        self.canvas.delete("all")

        text = "DONE" if self.finished else format_time(self.remaining)

        # Main timer
        self.canvas.create_text(
            WINDOW_W // 2,
            72,
            text=text,
            fill=FOREGROUND,
            font=self.main_font,
            anchor="center",
        )

        self.draw_reflection(text)

        # Tiny status text.
        if self.paused:
            status = "PAUSED"
        elif self.finished:
            status = "R = RESTART   ESC = NEW TIMER"
        else:
            status = "SPACE = PAUSE   R = RESTART   ESC = NEW TIMER"

        self.canvas.create_text(
            WINDOW_W // 2,
            WINDOW_H - 13,
            text=status,
            fill="#555555",
            font=(FONT_FAMILY, 8),
            anchor="center",
        )


def ask_for_duration() -> int | None:
    prompt_root = tk.Tk()
    prompt_root.title("Countdown")
    center_window(prompt_root)
    prompt_root.configure(bg=BACKGROUND)
    prompt_root.resizable(False, False)
    prompt_root.attributes("-topmost", True)

    result = {"seconds": None}

    label = tk.Label(
        prompt_root,
        text="Enter countdown time",
        bg=BACKGROUND,
        fg=FOREGROUND,
        font=(FONT_FAMILY, 18),
    )
    label.pack(pady=(35, 10))

    entry = tk.Entry(
        prompt_root,
        bg=BACKGROUND,
        fg=FOREGROUND,
        insertbackground=FOREGROUND,
        justify="center",
        relief="flat",
        font=(FONT_FAMILY, 24),
        width=12,
    )
    entry.pack(pady=(0, 10))
    entry.focus_set()

    helper = tk.Label(
        prompt_root,
        text="Examples: 90   1:30   10m   1h 15m",
        bg=BACKGROUND,
        fg="#666666",
        font=(FONT_FAMILY, 8),
    )
    helper.pack(pady=(0, 12))

    error_label = tk.Label(
        prompt_root,
        text="",
        bg=BACKGROUND,
        fg="#999999",
        font=(FONT_FAMILY, 8),
    )
    error_label.pack()

    def submit(event=None):
        raw = entry.get()

        try:
            total_seconds = parse_duration(raw)

            if total_seconds <= 0:
                raise ValueError("Time must be greater than zero.")

            result["seconds"] = total_seconds
            prompt_root.destroy()

        except ValueError as exc:
            error_label.config(text=str(exc))

    def cancel(event=None):
        result["seconds"] = None
        prompt_root.destroy()

    prompt_root.bind("<Return>", submit)
    prompt_root.bind("<Escape>", cancel)

    prompt_root.mainloop()

    return result["seconds"]


def main():
    while True:
        total_seconds = ask_for_duration()

        if total_seconds is None:
            return

        root = tk.Tk()
        MirrorCountdown(root, total_seconds)
        root.mainloop()


if __name__ == "__main__":
    main()
