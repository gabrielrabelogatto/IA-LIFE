"""Quarto 2D interativo em Tkinter Canvas com a raposa animada e móveis clicáveis (PC, TV, Cama, Caderno)."""

import math
import tkinter as tk
from typing import Callable

from config import FURNITURE, ROOM_HEIGHT, ROOM_WIDTH
from core.state import FoxState


class RoomCanvas(tk.Canvas):
    """Desenha o quarto 2D, os móveis clicáveis e a raposa animada."""

    def __init__(
        self,
        parent: tk.Widget,
        state: FoxState,
        on_click_pc: Callable[[], None],
        on_click_tv: Callable[[], None],
        on_click_bed: Callable[[], None],
        on_click_notebook: Callable[[], None],
    ) -> None:
        super().__init__(
            parent,
            width=ROOM_WIDTH,
            height=ROOM_HEIGHT,
            bg="#1b1f2a",
            highlightthickness=2,
            highlightbackground="#2f364a",
        )
        self.state = state
        self.on_click_pc = on_click_pc
        self.on_click_tv = on_click_tv
        self.on_click_bed = on_click_bed
        self.on_click_notebook = on_click_notebook
        self._frame = 0
        self.bind("<Button-1>", self._handle_click)

    def _handle_click(self, event: tk.Event) -> None:
        mx, my = event.x, event.y
        for key, callback in (
            ("pc", self.on_click_pc),
            ("tv", self.on_click_tv),
            ("cama", self.on_click_bed),
            ("caderno", self.on_click_notebook),
        ):
            box = FURNITURE[key]
            if box["x"] <= mx <= box["x"] + box["w"] and box["y"] <= my <= box["y"] + box["h"]:
                callback()
                return

    def step_animation(self) -> None:
        """Atualiza posição da raposa (interpolação suave) e redesenha o quarto."""
        self._frame += 1
        dx = self.state.target_x - self.state.x
        dy = self.state.target_y - self.state.y
        dist = math.hypot(dx, dy)
        speed = 4.2
        if dist > speed:
            self.state.x += (dx / dist) * speed
            self.state.y += (dy / dist) * speed
        else:
            self.state.x = self.state.target_x
            self.state.y = self.state.target_y

        self._render()

    def _render(self) -> None:
        self.delete("all")
        self._draw_room_background()
        self._draw_pc()
        self._draw_tv()
        self._draw_bed()
        self._draw_notebook()
        self._draw_fox()
        self._draw_thought_bubble()

    def _draw_room_background(self) -> None:
        self.create_rectangle(0, 0, ROOM_WIDTH, 115, fill="#242938", outline="")
        self.create_line(0, 115, ROOM_WIDTH, 115, fill="#384158", width=3)

        self.create_rectangle(0, 115, ROOM_WIDTH, ROOM_HEIGHT, fill="#2c2420", outline="")
        for y in range(145, ROOM_HEIGHT, 38):
            self.create_line(0, y, ROOM_WIDTH, y, fill="#352c27", width=1)

        self.create_oval(215, 225, 425, 365, fill="#3d314a", outline="#5a496e", width=3)

        self.create_rectangle(265, 20, 375, 88, fill="#192841", outline="#6c7a9c", width=3)
        self.create_line(320, 20, 320, 88, fill="#6c7a9c", width=2)
        self.create_line(265, 54, 375, 54, fill="#6c7a9c", width=2)
        self.create_oval(342, 30, 358, 46, fill="#f7e396", outline="")

    def _draw_pc(self) -> None:
        b = FURNITURE["pc"]
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]
        active = self.state.activity == "pc"
        self.create_rectangle(x, y + 25, x + w, y + h, fill="#593e2e", outline="#7a5640", width=2)
        screen_color = "#1ee3cf" if active else "#1e2736"
        self.create_rectangle(x + 22, y, x + w - 22, y + 46, fill="#11161f", outline="#94a3b8", width=2)
        self.create_rectangle(x + 28, y + 6, x + w - 28, y + 40, fill=screen_color, outline="")
        self.create_rectangle(x + 30, y + 54, x + w - 30, y + 68, fill="#cbd5e1", outline="#475569")
        self.create_text(
            x + w / 2,
            y + h + 12,
            text="PC (Clique para ver)",
            fill="#93c5fd" if active else "#cbd5e1",
            font=("Segoe UI", 9, "bold"),
        )

    def _draw_tv(self) -> None:
        b = FURNITURE["tv"]
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]
        active = self.state.activity == "tv"
        self.create_rectangle(x + 8, y + 55, x + w - 8, y + h, fill="#47342b", outline="#6b4e40", width=2)
        screen_color = "#3b1d2e" if active else "#141821"
        self.create_rectangle(x, y, x + w, y + 62, fill="#0f172a", outline="#94a3b8", width=2)
        self.create_rectangle(x + 6, y + 6, x + w - 6, y + 56, fill=screen_color, outline="")
        if active:
            cx, cy = x + w / 2, y + 31
            self.create_rectangle(cx - 16, cy - 10, cx + 16, cy + 10, fill="#ef4444", outline="")
            self.create_polygon(cx - 4, cy - 5, cx - 4, cy + 5, cx + 6, cy, fill="#ffffff")
        self.create_text(
            x + w / 2,
            y + h + 12,
            text="TV / YouTube (Clique)",
            fill="#fca5a5" if active else "#cbd5e1",
            font=("Segoe UI", 9, "bold"),
        )

    def _draw_bed(self) -> None:
        b = FURNITURE["cama"]
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]
        sleeping = self.state.activity == "sleeping"
        self.create_rectangle(x, y, x + w, y + h, fill="#4c1d95", outline="#7c3aed", width=2)
        self.create_rectangle(x + 8, y + 10, x + 42, y + h - 10, fill="#f8fafc", outline="#cbd5e1")
        self.create_rectangle(x + 48, y + 6, x + w - 6, y + h - 6, fill="#6d28d9", outline="")
        self.create_text(
            x + w / 2,
            y + h + 12,
            text="Cama (Descanso)",
            fill="#c4b5fd" if sleeping else "#cbd5e1",
            font=("Segoe UI", 9, "bold"),
        )

    def _draw_notebook(self) -> None:
        b = FURNITURE["caderno"]
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]
        writing = self.state.activity == "caderno"
        # Mesinha de apoio
        self.create_rectangle(x, y + 12, x + w, y + h, fill="#593e2e", outline="#7a5640", width=2)
        # Caderno aberto (capa + duas páginas)
        cover_color = "#f59e0b" if writing else "#b45309"
        self.create_rectangle(x + 16, y + 18, x + w - 16, y + h - 12, fill=cover_color, outline="#fde68a", width=2)
        self.create_rectangle(x + 21, y + 22, x + w / 2 - 1, y + h - 16, fill="#fefce8", outline="#cbd5e1")
        self.create_rectangle(x + w / 2 + 1, y + 22, x + w - 21, y + h - 16, fill="#fefce8", outline="#cbd5e1")
        # Linhas nas páginas
        for line_y in range(y + 28, y + h - 20, 7):
            self.create_line(x + 24, line_y, x + w / 2 - 4, line_y, fill="#94a3b8", width=1)
            self.create_line(x + w / 2 + 4, line_y, x + w - 24, line_y, fill="#94a3b8", width=1)
        self.create_text(
            x + w / 2,
            y + h + 12,
            text="Caderno (Clique)",
            fill="#fde68a" if writing else "#cbd5e1",
            font=("Segoe UI", 9, "bold"),
        )

    def _draw_fox(self) -> None:
        fx, fy = self.state.x, self.state.y
        sleeping = self.state.activity == "sleeping"
        bob = 0 if sleeping else math.sin(self._frame * 0.22) * 3.0
        wag = math.sin(self._frame * 0.35) * 6.0

        self.create_oval(fx - 22, fy + 14, fx + 22, fy + 26, fill="#1a1512", outline="")

        self.create_polygon(
            fx - 12, fy + 6 + bob,
            fx - 38, fy - 4 + wag,
            fx - 30, fy + 16 + wag * 0.5,
            fill="#ea580c",
            outline="#9a3412",
            width=1,
        )
        self.create_polygon(
            fx - 30, fy + 0 + wag * 0.8,
            fx - 40, fy - 4 + wag,
            fx - 34, fy + 8 + wag * 0.6,
            fill="#fff7ed",
            outline="",
        )

        self.create_oval(fx - 18, fy - 8 + bob, fx + 18, fy + 20 + bob, fill="#f97316", outline="#9a3412", width=2)
        self.create_oval(fx - 9, fy + 2 + bob, fx + 9, fy + 17 + bob, fill="#ffedd5", outline="")

        hx, hy = fx + 6, fy - 18 + bob
        self.create_polygon(hx - 14, hy - 8, hx - 18, hy - 26, hx - 4, hy - 14, fill="#ea580c", outline="#9a3412")
        self.create_polygon(hx + 4, hy - 14, hx + 18, hy - 26, hx + 14, hy - 8, fill="#ea580c", outline="#9a3412")
        self.create_oval(hx - 16, hy - 14, hx + 16, hy + 12, fill="#f97316", outline="#9a3412", width=2)
        self.create_oval(hx - 13, hy - 1, hx - 1, hy + 10, fill="#fff7ed", outline="")
        self.create_oval(hx + 1, hy - 1, hx + 13, hy + 10, fill="#fff7ed", outline="")
        self.create_oval(hx - 3, hy + 2, hx + 3, hy + 7, fill="#1e293b", outline="")

        if sleeping:
            self.create_line(hx - 9, hy - 3, hx - 3, hy - 3, fill="#1e293b", width=2)
            self.create_line(hx + 3, hy - 3, hx + 9, hy - 3, fill="#1e293b", width=2)
            z_offset = (self._frame % 30) * 0.8
            self.create_text(hx + 22, hy - 18 - z_offset, text="Zzz", fill="#c4b5fd", font=("Segoe UI", 10, "bold"))
        else:
            self.create_oval(hx - 8, hy - 6, hx - 3, hy - 1, fill="#0f172a", outline="")
            self.create_oval(hx + 3, hy - 6, hx + 8, hy - 1, fill="#0f172a", outline="")

        self.create_text(fx, fy + 34, text=self.state.name, fill="#fde68a", font=("Segoe UI", 9, "bold"))

    def _draw_thought_bubble(self) -> None:
        text = self.state.thought_bubble
        if not text:
            return
        bx = min(max(self.state.x, 125), ROOM_WIDTH - 125)
        by = max(self.state.y - 68, 34)
        width = min(max(len(text) * 6.4 + 24, 140), 270)
        self.create_rectangle(
            bx - width / 2,
            by - 16,
            bx + width / 2,
            by + 16,
            fill="#f8fafc",
            outline="#94a3b8",
            width=2,
        )
        self.create_text(
            bx,
            by,
            text=text[:42] + ("..." if len(text) > 42 else ""),
            fill="#0f172a",
            font=("Segoe UI", 8, "bold"),
        )
