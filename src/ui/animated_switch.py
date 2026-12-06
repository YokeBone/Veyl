import tkinter as tk
from typing import Callable


def _lerp_color(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> str:
    r = int(c1[0] + (c2[0] - c1[0]) * t)
    g = int(c1[1] + (c2[1] - c1[1]) * t)
    b = int(c1[2] + (c2[2] - c1[2]) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


class AnimatedToggleSwitch(tk.Canvas):
    """
    Smooth iOS/macOS-style animated pill toggle switch.
    Slides right and transitions smoothly to emerald green (#22C55E) when ON;
    slides left to slate (#334155) when OFF.
    """

    OFF_RGB = (51, 65, 85)     # #334155
    ON_RGB = (34, 197, 94)     # #22C55E

    def __init__(
        self,
        parent,
        width: int = 62,
        height: int = 32,
        bg_color: str = "#161B2E",
        initial: bool = False,
        command: Callable[[bool], None] | None = None,
    ):
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=bg_color,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._sw = width
        self._sh = height
        self._command = command
        self._state = bool(initial)
        self._pos = 1.0 if self._state else 0.0
        self._anim_job = None

        self.bind("<Button-1>", self._on_click)
        self._draw()

    @property
    def is_on(self) -> bool:
        return self._state

    def set(self, value: bool, animate: bool = True):
        value = bool(value)
        self._state = value
        target = 1.0 if value else 0.0
        if not animate:
            if self._anim_job:
                self.after_cancel(self._anim_job)
                self._anim_job = None
            self._pos = target
            self._draw()
            return
        self._animate_to(target)

    def _on_click(self, _event=None):
        new_state = not self._state
        self.set(new_state, animate=True)
        if self._command:
            self._command(new_state)

    def _animate_to(self, target: float):
        if self._anim_job:
            self.after_cancel(self._anim_job)
            self._anim_job = None

        start = self._pos
        steps = 12
        step_idx = [0]

        def _tick():
            step_idx[0] += 1
            t = step_idx[0] / steps
            # Cubic ease-out for silky motion
            eased = 1 - (1 - t) ** 3
            self._pos = start + (target - start) * eased
            self._draw()
            if step_idx[0] < steps:
                self._anim_job = self.after(14, _tick)
            else:
                self._pos = target
                self._anim_job = None
                self._draw()

        _tick()

    def _draw(self):
        self.delete("all")
        w, h = self._sw, self._sh
        r = h / 2
        track_color = _lerp_color(self.OFF_RGB, self.ON_RGB, self._pos)

        # Rounded pill track (two end circles + center rectangle)
        self.create_oval(1, 1, h - 1, h - 1, fill=track_color, outline="")
        self.create_oval(w - h + 1, 1, w - 1, h - 1, fill=track_color, outline="")
        self.create_rectangle(r, 1, w - r, h - 1, fill=track_color, outline="")

        # Sliding white circular knob
        pad = 4
        knob_d = h - pad * 2
        x_min = pad
        x_max = w - pad - knob_d
        kx = x_min + (x_max - x_min) * self._pos
        ky = pad

        # Subtle depth ring + pure white knob
        self.create_oval(
            kx, ky + 1, kx + knob_d, ky + knob_d + 1, fill="#0F172A", outline=""
        )
        self.create_oval(
            kx, ky, kx + knob_d, ky + knob_d, fill="#FFFFFF", outline=""
        )
