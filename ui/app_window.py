"""Janela principal integrando Quarto 2D (com Caderno pessoal), Interesses, Chat e popups do PC/TV."""

import threading
import time
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from config import APP_TITLE, BRAIN_TICK_SECONDS, FPS_MS, WINDOW_HEIGHT, WINDOW_WIDTH
from core.brain import FoxBrain
from core.memory import MemoryStore
from core.state import FoxState
from ui.room_canvas import RoomCanvas


class FoxAppWindow:
    """Controlador principal da interface desktop da Raposa Virtual."""

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.root.configure(bg="#111827")

        self.memory = MemoryStore()
        self.state = self._load_or_create_fox()
        self.brain = FoxBrain(self.memory, self.state)
        self._running = True

        self._build_layout()
        self._refresh_panels()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._schedule_animation()
        self._start_autonomy_thread()

    def _load_or_create_fox(self) -> FoxState:
        saved = self.memory.load_state()
        if saved:
            return saved

        self.root.withdraw()
        name = simpledialog.askstring(
            "Nova Raposa",
            "Dê um nome para a sua raposa virtual:",
            initialvalue="Kitsune",
            parent=self.root,
        ) or "Kitsune"
        email = simpledialog.askstring(
            "E-mail da Raposa (opcional)",
            "Digite o e-mail que você criou para ela (o login será feito no navegador dela com segurança):",
            initialvalue="",
            parent=self.root,
        ) or ""
        self.root.deiconify()

        state = FoxState(name=name.strip(), email=email.strip())
        self.memory.save_state(state)
        self.memory.add_thought(
            f"Olá! Eu sou {state.name}. Meu caderno acabou de ser aberto pela primeira vez!",
            kind="caderno",
            source="Caderno",
        )
        return state

    def _build_layout(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#111827", borderwidth=0)
        style.configure("TNotebook.Tab", background="#1f2937", foreground="#e5e7eb", padding=[10, 6])
        style.map("TNotebook.Tab", background=[("selected", "#ea580c")], foreground=[("selected", "#ffffff")])

        container = tk.Frame(self.root, bg="#111827")
        container.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        # ---------- Coluna Esquerda: Status + Quarto 2D ----------
        left = tk.Frame(container, bg="#111827")
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 12))

        status_bar = tk.Frame(left, bg="#1f2937", padx=12, pady=10)
        status_bar.pack(fill=tk.X, pady=(0, 10))

        self.lbl_status = tk.Label(
            status_bar,
            text="",
            bg="#1f2937",
            fg="#f8fafc",
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )
        self.lbl_status.pack(fill=tk.X)

        energy_row = tk.Frame(status_bar, bg="#1f2937")
        energy_row.pack(fill=tk.X, pady=(6, 0))
        tk.Label(energy_row, text="Energia:", bg="#1f2937", fg="#cbd5e1", font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.energy_bar = ttk.Progressbar(energy_row, length=240, maximum=100)
        self.energy_bar.pack(side=tk.LEFT, padx=8)
        self.lbl_energy = tk.Label(energy_row, text="100%", bg="#1f2937", fg="#fde68a", font=("Segoe UI", 9, "bold"))
        self.lbl_energy.pack(side=tk.LEFT)

        actions = tk.Frame(status_bar, bg="#1f2937")
        actions.pack(fill=tk.X, pady=(8, 0))
        tk.Button(
            actions,
            text="Abrir Perfil Login (PC)",
            command=self._open_persistent_browser,
            bg="#2563eb",
            fg="#ffffff",
            relief=tk.FLAT,
            padx=8,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(
            actions,
            text="Dormir / Acordar",
            command=self._toggle_sleep,
            bg="#7c3aed",
            fg="#ffffff",
            relief=tk.FLAT,
            padx=8,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(
            actions,
            text="Abrir Caderno",
            command=self._open_notebook_window,
            bg="#d97706",
            fg="#ffffff",
            relief=tk.FLAT,
            padx=8,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.LEFT)

        self.room = RoomCanvas(
            left,
            state=self.state,
            on_click_pc=self._open_pc_window,
            on_click_tv=self._open_tv_window,
            on_click_bed=self._toggle_sleep,
            on_click_notebook=self._open_notebook_window,
        )
        self.room.pack()

        # ---------- Coluna Direita: Abas (Chat e Interesses) ----------
        right = tk.Frame(container, bg="#111827")
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        notebook = ttk.Notebook(right)
        notebook.pack(fill=tk.BOTH, expand=True)

        tab_chat = tk.Frame(notebook, bg="#1f2937")
        notebook.add(tab_chat, text="Conversar / Mandar Fazer")
        self.txt_chat = tk.Text(
            tab_chat,
            bg="#0f172a",
            fg="#f1f5f9",
            font=("Segoe UI", 10),
            wrap=tk.WORD,
            state=tk.DISABLED,
            padx=10,
            pady=10,
        )
        self.txt_chat.pack(fill=tk.BOTH, expand=True, padx=8, pady=(8, 4))

        chat_input_row = tk.Frame(tab_chat, bg="#1f2937")
        chat_input_row.pack(fill=tk.X, padx=8, pady=(4, 8))
        self.entry_chat = tk.Entry(
            chat_input_row,
            bg="#111827",
            fg="#f8fafc",
            insertbackground="#f8fafc",
            font=("Segoe UI", 10),
            relief=tk.FLAT,
        )
        self.entry_chat.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0, 6))
        self.entry_chat.bind("<Return>", lambda _: self._send_chat())
        tk.Button(
            chat_input_row,
            text="Enviar",
            command=self._send_chat,
            bg="#ea580c",
            fg="#ffffff",
            relief=tk.FLAT,
            padx=14,
            pady=6,
            cursor="hand2",
        ).pack(side=tk.LEFT)

        tab_interests = tk.Frame(notebook, bg="#1f2937")
        notebook.add(tab_interests, text="Interesses (Cérebro)")
        self.txt_interests = tk.Text(
            tab_interests,
            bg="#0f172a",
            fg="#fde68a",
            font=("Consolas", 10),
            wrap=tk.WORD,
            state=tk.DISABLED,
            padx=10,
            pady=10,
        )
        self.txt_interests.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

    # ---------- Loops e Threads ----------
    def _schedule_animation(self) -> None:
        if not self._running:
            return
        self.room.step_animation()
        self._update_status_bar()
        self.root.after(FPS_MS, self._schedule_animation)

    def _start_autonomy_thread(self) -> None:
        def _loop() -> None:
            while self._running:
                time.sleep(BRAIN_TICK_SECONDS)
                if not self._running:
                    break
                try:
                    self.brain.tick_autonomy()
                    self.root.after(0, self._refresh_panels)
                except Exception as exc:
                    print(f"[Autonomia] Aviso: {exc}")

        threading.Thread(target=_loop, daemon=True).start()

    # ---------- Atualizações de UI ----------
    def _update_status_bar(self) -> None:
        pause_tag = "  |  [Ouvindo você]" if self.brain.is_chat_paused() and self.state.activity != "sleeping" else ""
        self.lbl_status.config(
            text=f"{self.state.name}  |  Humor: {self.state.mood}  |  Atividade: {self.state.activity.upper()}{pause_tag}"
        )
        self.energy_bar["value"] = self.state.energy
        self.lbl_energy.config(text=f"{int(self.state.energy)}%")

    def _refresh_panels(self) -> None:
        interests = self.memory.get_top_interests(limit=20)
        self.txt_interests.config(state=tk.NORMAL)
        self.txt_interests.delete("1.0", tk.END)
        if not interests:
            self.txt_interests.insert(
                tk.END,
                "Ainda construindo interesses...\nConverse com a raposa ou deixe ela explorar no PC e na TV.",
            )
        else:
            self.txt_interests.insert(tk.END, "INTERESSES EMERGENTES (peso no cérebro)\n" + "=" * 44 + "\n\n")
            for row in interests:
                bar = "#" * min(20, int(float(row["weight"]) * 2))
                note = f" — {row['notes']}" if row["notes"] else ""
                self.txt_interests.insert(
                    tk.END,
                    f"{row['topic']:<20} | {row['weight']:>5.1f}  {bar}{note}\n",
                )
        self.txt_interests.config(state=tk.DISABLED)

        history = self.memory.get_chat_history(limit=50)
        self.txt_chat.config(state=tk.NORMAL)
        self.txt_chat.delete("1.0", tk.END)
        for msg in history:
            who = "Você" if msg["sender"] == "voce" else self.state.name
            self.txt_chat.insert(tk.END, f"{who}: {msg['message']}\n\n")
        self.txt_chat.see(tk.END)
        self.txt_chat.config(state=tk.DISABLED)

    # ---------- Interações do Usuário ----------
    def _send_chat(self) -> None:
        text = self.entry_chat.get().strip()
        if not text:
            return
        self.entry_chat.delete(0, tk.END)

        def _worker() -> None:
            self.brain.handle_user_message(text)
            self.root.after(0, self._refresh_panels)

        threading.Thread(target=_worker, daemon=True).start()

    def _toggle_sleep(self) -> None:
        if self.state.activity == "sleeping":
            self.brain.handle_user_message("acorda")
        else:
            self.brain.handle_user_message("dorme")
        self._refresh_panels()

    def _open_persistent_browser(self) -> None:
        msg = self.brain.browser.open_persistent_profile("https://accounts.google.com")
        messagebox.showinfo("Navegador da Raposa", msg)

    def _open_notebook_window(self) -> None:
        """Exibe apenas as anotações que o próprio George escreveu no Caderno."""
        win = tk.Toplevel(self.root)
        win.title(f"Caderno de {self.state.name} — Anotações Pessoais")
        win.geometry("620x460")
        win.configure(bg="#1c1917")

        tk.Label(
            win,
            text=f"O que {self.state.name} escreveu no próprio caderno",
            bg="#1c1917",
            fg="#fde68a",
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w", padx=14, pady=(14, 6))

        box = tk.Text(
            win,
            bg="#fefce8",
            fg="#1e293b",
            font=("Segoe UI", 10),
            wrap=tk.WORD,
            padx=12,
            pady=12,
        )
        all_items = self.memory.get_recent_thoughts(limit=200)
        notebook_entries = [item for item in all_items if item["kind"] == "caderno"]

        if not notebook_entries:
            box.insert(
                "1.0",
                "O caderno ainda está em branco...\n"
                f"Quando {self.state.name} for até o caderno (ou você pedir 'vá até seu caderno'), "
                "as anotações pessoais dele vão aparecer aqui.",
            )
        else:
            for item in notebook_entries:
                box.insert(tk.END, f"[{item['created_at']}]\n{item['content']}\n\n")

        box.config(state=tk.DISABLED)
        box.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 14))

    def _open_pc_window(self) -> None:
        win = tk.Toplevel(self.root)
        win.title(f"PC de {self.state.name} — Pesquisas")
        win.geometry("560x380")
        win.configure(bg="#111827")

        tk.Label(
            win,
            text=f"Última página lida: {self.state.current_page_title or 'Nenhuma ainda'}",
            bg="#111827",
            fg="#93c5fd",
            font=("Segoe UI", 11, "bold"),
            wraplength=520,
            justify=tk.LEFT,
        ).pack(anchor="w", padx=14, pady=(14, 6))

        tk.Label(
            win,
            text=self.state.current_url or "Sem URL ativa no momento.",
            bg="#111827",
            fg="#94a3b8",
            font=("Consolas", 9),
            wraplength=520,
            justify=tk.LEFT,
        ).pack(anchor="w", padx=14, pady=(0, 10))

        box = tk.Text(win, bg="#0f172a", fg="#e2e8f0", wrap=tk.WORD, height=10, padx=10, pady=10)
        box.insert("1.0", self.state.current_page_summary or "A raposa ainda não leu nenhum artigo.")
        box.config(state=tk.DISABLED)
        box.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 10))

        btn_row = tk.Frame(win, bg="#111827")
        btn_row.pack(fill=tk.X, padx=14, pady=(0, 14))
        tk.Button(
            btn_row,
            text="Abrir página no navegador",
            command=lambda: self.brain.browser.open_in_browser(self.state.current_url),
            bg="#2563eb",
            fg="#ffffff",
            relief=tk.FLAT,
            padx=12,
            pady=6,
        ).pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(
            btn_row,
            text="Abrir navegador com perfil salvo",
            command=self._open_persistent_browser,
            bg="#0d9488",
            fg="#ffffff",
            relief=tk.FLAT,
            padx=12,
            pady=6,
        ).pack(side=tk.LEFT)

    def _open_tv_window(self) -> None:
        win = tk.Toplevel(self.root)
        win.title(f"TV de {self.state.name} — YouTube")
        win.geometry("540x320")
        win.configure(bg="#111827")

        tk.Label(
            win,
            text=f"Assistindo: {self.state.current_video_title or 'TV desligada'}",
            bg="#111827",
            fg="#fca5a5",
            font=("Segoe UI", 11, "bold"),
            wraplength=500,
            justify=tk.LEFT,
        ).pack(anchor="w", padx=14, pady=(14, 6))

        box = tk.Text(win, bg="#0f172a", fg="#e2e8f0", wrap=tk.WORD, height=8, padx=10, pady=10)
        box.insert("1.0", self.state.current_video_notes or "Peça no chat: 'assiste mundial de xadrez' ou 'assiste peppa pig'.")
        box.config(state=tk.DISABLED)
        box.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 10))

        tk.Button(
            win,
            text="Abrir vídeo no YouTube",
            command=lambda: self.brain.tv.open_on_youtube(self.state.current_video_url),
            bg="#dc2626",
            fg="#ffffff",
            relief=tk.FLAT,
            padx=12,
            pady=6,
        ).pack(anchor="w", padx=14, pady=(0, 14))

    def _on_close(self) -> None:
        self._running = False
        self.memory.save_state(self.state)
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()
