"""Configurações centrais do projeto Raposa Virtual."""

from pathlib import Path

# Diretórios base
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "raposa_brain.db"
BROWSER_PROFILE_DIR = DATA_DIR / "browser_profile"

# Garante que as pastas de dados existam
DATA_DIR.mkdir(parents=True, exist_ok=True)
BROWSER_PROFILE_DIR.mkdir(parents=True, exist_ok=True)

# Configurações da janela e do quarto 2D
APP_TITLE = "Raposa Virtual — Cérebro em Construção (v1)"
WINDOW_WIDTH = 1180
WINDOW_HEIGHT = 720
ROOM_WIDTH = 640
ROOM_HEIGHT = 500
FPS_MS = 40  # ~25 FPS para animação fluida e baixo uso de CPU

# Posições dos móveis no quarto (x, y)
FURNITURE = {
    "pc": {"x": 115, "y": 150, "w": 120, "h": 85, "label": "PC (Pesquisa)"},
    "tv": {"x": 450, "y": 135, "w": 135, "h": 90, "label": "TV (YouTube)"},
    "cama": {"x": 110, "y": 370, "w": 130, "h": 85, "label": "Cama (Sono)"},
    "caderno": {"x": 465, "y": 365, "w": 110, "h": 80, "label": "Caderno (Ideias)"},
    "centro": {"x": 320, "y": 290, "w": 40, "h": 40, "label": "Quarto"},
}

# Ciclo de energia e autonomia (ritmo humano + pausa automática no chat)
ENERGY_MAX = 100.0
ENERGY_MIN_TO_SLEEP = 20.0
ENERGY_WAKE_THRESHOLD = 95.0
ENERGY_DRAIN_PER_TICK = 0.35       # Gasto de energia acordada (por ciclo)
ENERGY_RECOVER_PER_TICK = 1.60     # Recuperação dormindo
BRAIN_TICK_SECONDS = 40.0          # Intervalo humano entre decisões autônomas
CHAT_AUTONOMY_PAUSE_SECONDS = 60.0 # Pausa automática após você falar no chat

# Integração opcional com LLM local (Ollama)
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2"
OLLAMA_TIMEOUT = 20
