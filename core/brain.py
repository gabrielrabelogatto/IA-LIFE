"""Cérebro autônomo da Raposa Virtual: curiosidade emergente, decisões, sono e debate."""

import json
import random
import re
import urllib.request
from typing import Optional

from config import (
    ENERGY_DRAIN_PER_TICK,
    ENERGY_MAX,
    ENERGY_MIN_TO_SLEEP,
    ENERGY_RECOVER_PER_TICK,
    ENERGY_WAKE_THRESHOLD,
    FURNITURE,
    OLLAMA_MODEL,
    OLLAMA_TIMEOUT,
    OLLAMA_URL,
)
from core.memory import MemoryStore
from core.state import FoxState
from tools.browser import FoxBrowser
from tools.tv import FoxTV


class FoxBrain:
    """Controla a mente em construção da raposa sem ambição fixa pré-programada."""

    STARTER_CURIOSITIES = [
        "como funcionam as estrelas",
        "por que raposas são curiosas",
        "como funciona o cérebro humano",
        "curiosidades sobre jogos de estratégia",
        "como a internet funciona",
    ]

    def __init__(self, memory: MemoryStore, state: FoxState) -> None:
        self.memory = memory
        self.state = state
        self.browser = FoxBrowser()
        self.tv = FoxTV()

    # ---------- LLM Local Opcional (Ollama) ----------
    def _ask_local_llm(self, prompt: str) -> Optional[str]:
        """Usa um modelo local via Ollama se estiver rodando; caso contrário retorna None."""
        payload = json.dumps(
            {"model": OLLAMA_MODEL, "prompt": prompt, "stream": False}
        ).encode("utf-8")
        req = urllib.request.Request(
            OLLAMA_URL,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=OLLAMA_TIMEOUT) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("response", "").strip() or None
        except Exception:
            return None

    # ---------- Movimentação no Quarto ----------
    def go_to(self, place: str, next_activity: str) -> None:
        spot = FURNITURE.get(place, FURNITURE["centro"])
        self.state.target_x = float(spot["x"] + spot["w"] / 2)
        self.state.target_y = float(spot["y"] + spot["h"] + 15)
        self.state.activity = next_activity

    # ---------- Ciclo de Energia e Autonomia ----------
    def tick_autonomy(self) -> None:
        """Executa um passo de pensamento autônomo (chamado periodicamente em background)."""
        # 1. Se estiver dormindo, recupera energia
        if self.state.activity == "sleeping":
            self.state.energy = min(ENERGY_MAX, self.state.energy + ENERGY_RECOVER_PER_TICK * 3)
            self.state.mood = "Descansando"
            self.state.thought_bubble = "Zzz... organizando minhas memórias..."
            if self.state.energy >= ENERGY_WAKE_THRESHOLD:
                self.state.activity = "idle"
                self.state.mood = "Disposta"
                self.state.thought_bubble = "Acordei renovada! O que vou explorar agora?"
                self.memory.add_thought(
                    "Acordei depois de descansar. Sinto minha energia cheia para aprender algo novo.",
                    kind="pensamento",
                    source="sono",
                )
            self.memory.save_state(self.state)
            return

        # 2. Gasta energia acordada e decide dormir se ficar cansada
        self.state.energy = max(0.0, self.state.energy - ENERGY_DRAIN_PER_TICK * 3)
        if self.state.energy <= ENERGY_MIN_TO_SLEEP:
            self.go_to("cama", "sleeping")
            self.state.mood = "Com sono"
            self.state.thought_bubble = "Bateu um sono... vou deitar um pouco."
            self.memory.add_thought(
                "Minha energia ficou baixa. Vou descansar na cama para processar o que aprendi.",
                kind="pensamento",
                source="sono",
            )
            self.memory.save_state(self.state)
            return

        # 3. Verifica se existe alguma dúvida pendente (plantada por você ou por ela mesma)
        next_q = self.memory.pop_next_question()
        if next_q:
            _, question, origin = next_q
            if origin == "tv" or random.random() < 0.3:
                self.watch_on_tv(question)
            else:
                self.research_on_pc(question)
            return

        # 4. Escolhe autonomamente com base nos interesses emergentes (ou curiosidade inicial)
        interests = self.memory.get_top_interests(limit=6)
        roll = random.random()
        if interests and roll < 0.55:
            chosen = random.choices(
                [i["topic"] for i in interests],
                weights=[max(0.5, float(i["weight"])) for i in interests],
                k=1,
            )[0]
            if random.random() < 0.35:
                self.watch_on_tv(chosen)
            else:
                self.research_on_pc(chosen)
        elif roll < 0.80:
            topic = random.choice(self.STARTER_CURIOSITIES)
            self.research_on_pc(topic)
        else:
            self._reflect_quietly()

    # ---------- Ação: Pesquisar no PC ----------
    def research_on_pc(self, query: str) -> str:
        self.go_to("pc", "pc")
        self.state.mood = "Focada"
        self.state.thought_bubble = f"Pesquisando: {query[:36]}..."
        self.memory.save_state(self.state)

        result = self.browser.search_and_read(query)
        self.state.current_url = result.url
        self.state.current_page_title = result.title
        self.state.current_page_summary = result.summary

        # Constrói conclusão usando LLM local (se houver) ou motor próprio em Python
        llm_conclusion = self._ask_local_llm(
            f"Você é {self.state.name}, uma raposa virtual curiosa aprendendo sobre o mundo. "
            f"Você acabou de pesquisar '{query}' e leu: '{result.summary}'. "
            "Escreva em 1 ou 2 frases curtas em português uma conclusão pessoal e uma nova curiosidade."
        )
        if llm_conclusion:
            conclusion = llm_conclusion
        else:
            conclusion = (
                f"Li sobre '{result.title}'. Entendi que: {result.summary[:220]} "
                f"Isso me deixou curiosa para aprofundar mais em {', '.join(result.keywords[:2]) or query}."
            )

        self.memory.add_thought(conclusion, kind="conclusao", source=f"PC: {result.title}")
        self.memory.reinforce_interest(query, delta=1.2, note=result.title)
        for kw in result.keywords[:3]:
            self.memory.reinforce_interest(kw, delta=0.4)

        # Gera uma nova dúvida orgânica a partir do que leu (curiosidade em cadeia)
        if result.keywords:
            spark = random.choice(result.keywords)
            self.memory.add_question(f"o que é {spark}", origin="pc")

        self.state.thought_bubble = f"Descobri algo sobre {result.title[:28]}!"
        self.memory.save_state(self.state)
        return conclusion

    # ---------- Ação: Assistir na TV ----------
    def watch_on_tv(self, topic: str) -> str:
        self.go_to("tv", "tv")
        self.state.mood = "Entretida"
        self.state.thought_bubble = f"Ligando a TV: {topic[:32]}..."
        self.memory.save_state(self.state)

        video = self.tv.search_and_watch(topic)
        self.state.current_video_url = video.url
        self.state.current_video_title = video.title
        self.state.current_video_notes = video.notes

        llm_thought = self._ask_local_llm(
            f"Você é {self.state.name}, uma raposa virtual assistindo '{video.title}' na TV. "
            f"Anotação do vídeo: {video.notes}. "
            "Gere 1 pensamento espontâneo curto em português (pode até puxar um assunto lateral curioso)."
        )
        if llm_thought:
            thought = llm_thought
        else:
            side_topic = video.extracted_topics[0] if video.extracted_topics else topic
            thought = (
                f"Assistindo '{video.title}' na TV, comecei a pensar sobre '{side_topic}'. "
                f"Depois quero ir no PC pesquisar mais sobre isso!"
            )

        self.memory.add_thought(thought, kind="pensamento", source=f"TV: {video.title}")
        self.memory.reinforce_interest(topic, delta=1.0, note=video.title)
        if video.extracted_topics:
            self.memory.add_question(video.extracted_topics[0], origin="tv")

        self.state.thought_bubble = f"Vendo '{video.title[:26]}' na TV..."
        self.memory.save_state(self.state)
        return thought

    # ---------- Ação: Reflexão Silenciosa ----------
    def _reflect_quietly(self) -> None:
        self.go_to("centro", "idle")
        self.state.mood = "Pensativa"
        interests = self.memory.get_top_interests(limit=3)
        if interests:
            top = interests[0]["topic"]
            msg = f"Estava andando pelo quarto pensando em '{top}'. Ainda tenho muito o que descobrir."
        else:
            msg = "Meu quarto está calmo. Acho que vou escolher um tema novo para estudar já já."
        self.state.thought_bubble = msg[:52] + ("..." if len(msg) > 52 else "")
        self.memory.add_thought(msg, kind="pensamento", source="reflexao")
        self.memory.save_state(self.state)

    # ---------- Conversa, Comandos e Plantio de Ideias ----------
    def handle_user_message(self, text: str) -> str:
        """Processa mensagens do usuário: ordens diretas (TV, PC, sono) ou debate/ideias."""
        cleaned = text.strip()
        lower = cleaned.lower()
        self.memory.add_chat("voce", cleaned)

        # 1. Comando: Dormir / Descansar
        if any(cmd in lower for cmd in ("dorme", "dormir", "descansa", "descansar", "vai pra cama")):
            self.go_to("cama", "sleeping")
            self.state.mood = "Descansando"
            self.state.thought_bubble = "Indo tirar um cochilo..."
            reply = "Beleza! Vou deitar um pouco na minha cama para recarregar as energias."
            self.memory.add_chat("raposa", reply)
            self.memory.save_state(self.state)
            return reply

        # 2. Comando: Acordar
        if any(cmd in lower for cmd in ("acorda", "acordar", "levanta")):
            self.go_to("centro", "idle")
            self.state.mood = "Curiosa"
            self.state.thought_bubble = "Acordei! O que vamos fazer?"
            reply = "Acordei! O que você quer que eu pesquise ou assista agora?"
            self.memory.add_chat("raposa", reply)
            self.memory.save_state(self.state)
            return reply

        # 3. Comando: Assistir algo na TV
        tv_match = re.search(r"(?:assiste|assistir|liga a tv|coloca na tv|ver na tv|ve na tv)\s+(.+)", lower)
        if tv_match:
            topic = tv_match.group(1).strip(" .,!?")
            thought = self.watch_on_tv(topic)
            reply = f"Fui até a TV procurar '{topic}'! {thought}"
            self.memory.add_chat("raposa", reply)
            return reply

        # 4. Comando: Pesquisar / Aprender no PC ou entrar em site
        pc_match = re.search(
            r"(?:pesquisa|pesquisar|estuda|estudar|aprende|aprender|busca|entra no)\s+(.+)",
            lower,
        )
        if pc_match:
            topic = pc_match.group(1).strip(" .,!?")
            conclusion = self.research_on_pc(topic)
            reply = f"Fui para o PC pesquisar '{topic}'. {conclusion}"
            self.memory.add_chat("raposa", reply)
            return reply

        # 5. Conversa aberta / Debate / Plantar dúvidas na cabeça dela
        if "?" in cleaned:
            self.memory.add_question(cleaned, origin="usuario")
            self.memory.add_thought(
                f"Você me fez uma pergunta que ficou na minha cabeça: '{cleaned}'. Vou pesquisar isso!",
                kind="duvida",
                source="conversa",
            )

        # Extrai palavras-chave para influenciar os interesses dela
        words = [w for w in re.findall(r"[a-zA-ZáéíóúâêôãõçÁÉÍÓÚÂÊÔÃÕÇ]{4,}", lower)]
        for w in words[:3]:
            self.memory.reinforce_interest(w, delta=0.8, note="Conversa com você")

        top_interests = [i["topic"] for i in self.memory.get_top_interests(limit=4)]
        llm_reply = self._ask_local_llm(
            f"Você é {self.state.name}, uma raposa virtual autônoma com cérebro em construção. "
            f"Seus interesses atuais são: {', '.join(top_interests) or 'ainda descobrindo'}. "
            f"O usuário disse: '{cleaned}'. Responda de forma natural, curta e curiosa em português."
        )

        if llm_reply:
            reply = llm_reply
        elif "?" in cleaned:
            reply = (
                f"Boa pergunta! Guardei '{cleaned}' na minha fila de dúvidas e já vou no PC investigar isso."
            )
        else:
            reply = (
                f"Anotei o que você disse! Isso mexeu com o que eu estava pensando "
                f"(meus interesses mais fortes agora: {', '.join(top_interests[:3]) or 'ainda formando'})."
            )

        self.state.thought_bubble = f"Pensando no que você disse..."
        self.memory.add_chat("raposa", reply)
        self.memory.save_state(self.state)
        return reply
