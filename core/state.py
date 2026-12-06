"""Módulo de estado da raposa (posição, energia, humor e atividade atual)."""

from dataclasses import dataclass, asdict
from typing import Dict, Any


@dataclass
class FoxState:
    name: str = "Kitsune"
    email: str = ""
    x: float = 320.0
    y: float = 290.0
    target_x: float = 320.0
    target_y: float = 290.0
    energy: float = 100.0
    mood: str = "Curiosa"
    activity: str = "idle"          # idle | walking | pc | tv | sleeping
    thought_bubble: str = "Acabei de acordar... o que vou descobrir hoje?"
    current_url: str = ""
    current_page_title: str = ""
    current_page_summary: str = ""
    current_video_url: str = ""
    current_video_title: str = ""
    current_video_notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FoxState":
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)
