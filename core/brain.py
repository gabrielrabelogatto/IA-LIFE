"""Cérebro autônomo da Raposa Virtual: comandos precisos, memória de TV/PC no chat e gênero consistente."""

import json
import random
import re
import threading
import time
import urllib.request
from typing import Dict, Optional

from config import (
    CHAT_AUTONOMY_PAUSE_SECONDS,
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
    """Controla a mente em construção da raposa com comandos precisos e diálogo natural."""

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
        self._lock = threading.Lock()
        self._last_user_chat_ts: float = 0.0
        self._last_topic: str = ""

    def is_chat_paused(self) -> bool:
        """Retorna True se o usuário conversou recentemente e a autonomia está pausada."""
        if self._last_user_chat_ts <= 0:
            return False
        return (time.monotonic() - self._last_user_chat_ts) < CHAT_AUTONOMY_PAUSE_SECONDS

    def _build_system_persona(self) -> str:
        """Identidade fixa no canal system do Ollama mantendo George no masculino."""
        return (
            f"Você é {self.state.name}, uma raposa macho virtual muito curioso que mora dentro de um quarto 2D "
            "(com PC, TV, cama e um caderno pessoal).\n"
            "REGRAS OBRIGATÓRIAS:\n"
            "1. Você NÃO é um assistente de IA, NÃO é chatbot nem terapeuta.\n"
            "2. NUNCA diga 'estou aqui para ajudá-lo', 'como posso ajudar' ou 'qual é o seu dia'.\n"
            "3. Fale sempre no MASCULINO (curioso, focado, animado, confuso — nunca 'curiosa' ou 'confusa').\n"
            "4. Responda SEMPRE diretamente ao que o seu dono acabou de dizer, em 1 ou 2 frases curtas.\n"
            "5. Se ele perguntar sobre o vídeo da TV ou página do PC, responda usando os dados reais que estão na tela agora."
        )

    # ---------- LLM Local Opcional (Ollama em texto puro) ----------
    def _ask_local_llm(self, prompt: str, system: Optional[str] = None) -> Optional[str]:
        """Chama o Ollama local em modo texto."""
        body: Dict[str, object] = {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.7},
        }
        if system:
            body["system"] = system

        payload = json.dumps(body).encode("utf-8")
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
        """Executa um passo de pensamento autônomo em ritmo humano."""
        with self._lock:
            if self.is_chat_paused() and self.state.activity != "sleeping":
                return

            if self.state.activity == "sleeping":
                self.state.energy = min(ENERGY_MAX, self.state.energy + ENERGY_RECOVER_PER_TICK * 3)
                self.state.mood = "Descansando"
                self.state.thought_bubble = "Zzz... organizando minhas memórias..."
                if self.state.energy >= ENERGY_WAKE_THRESHOLD:
                    self.state.activity = "idle"
                    self.state.mood = "Disposto"
                    self.state.thought_bubble = "Acordei renovado! O que vou explorar agora?"
                    self.memory.add_thought(
                        "Acordei depois de descansar. Sinto minha energia cheia para aprender algo novo.",
                        kind="pensamento",
                        source="sono",
                    )
                self.memory.save_state(self.state)
                return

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

            next_q = self.memory.pop_next_question()
            if next_q:
                _, question, origin = next_q
                if origin == "tv" or random.random() < 0.3:
                    self.watch_on_tv(question)
                else:
                    self.research_on_pc(question)
                return

            interests = self.memory.get_top_interests(limit=6)
            roll = random.random()
            if interests and roll < 0.40:
                chosen = random.choices(
                    [i["topic"] for i in interests],
                    weights=[max(0.5, float(i["weight"])) for i in interests],
                    k=1,
                )[0]
                if random.random() < 0.35:
                    self.watch_on_tv(chosen)
                else:
                    self.research_on_pc(chosen)
            elif roll < 0.65:
                topic = random.choice(self.STARTER_CURIOSITIES)
                self.research_on_pc(topic)
            elif roll < 0.90:
                self.write_in_notebook()
            else:
                self._reflect_quietly()

    # ---------- Ação: Escrever no Caderno ----------
    def write_in_notebook(self, topic_hint: str = "") -> str:
        """Vai até o caderno no quarto e registra uma ideia ou anotação pessoal."""
        self.go_to("caderno", "caderno")
        self.state.mood = "Inspirado"
        self.state.thought_bubble = "Escrevendo no meu caderno..."
        self.memory.save_state(self.state)

        interests = [i["topic"] for i in self.memory.get_top_interests(limit=4)]
        hint_line = f"Assunto específico para anotar: {topic_hint}." if topic_hint else ""
        prompt = (
            f"Você foi até o seu caderno pessoal no quarto para escrever uma anotação curta do seu dia.\n"
            f"Seu humor agora: {self.state.mood}. Última página que viu no PC: '{self.state.current_page_title}'.\n"
            f"Assuntos que você conhece: {', '.join(interests) or 'descobrindo o mundo'}.\n"
            f"{hint_line}\n"
            "Escreva 1 ou 2 frases curtas em 1ª pessoa (no masculino) como uma anotação real no seu diário/caderno."
        )
        note = self._ask_local_llm(prompt, system=self._build_system_persona())
        if not note:
            if topic_hint:
                note = f"Anotei no meu caderno uma ideia sobre '{topic_hint}'."
            elif self.state.current_page_title:
                note = f"Hoje li '{self.state.current_page_title}' e fiquei pensando no quanto ainda quero aprender."
            else:
                note = "Abri meu caderno hoje para registrar minhas ideias e curiosidades do dia."

        self.memory.add_thought(note, kind="caderno", source="Caderno")
        self.state.thought_bubble = "Anotei uma ideia no caderno!"
        self.memory.save_state(self.state)
        return note

    # ---------- Ação: Pesquisar no PC ----------
    def research_on_pc(self, query: str) -> str:
        if not query.startswith("http"):
            self._last_topic = query
        self.go_to("pc", "pc")
        self.state.mood = "Focado"
        self.state.thought_bubble = f"Pesquisando: {query[:36]}..."
        self.memory.save_state(self.state)

        result = self.browser.search_and_read(query)
        self.state.current_url = result.url
        self.state.current_page_title = result.title
        self.state.current_page_summary = result.summary

        llm_conclusion = self._ask_local_llm(
            f"Você acabou de pesquisar '{query}' no seu PC e leu:\n'{result.summary}'\n"
            "Resuma em 1 ou 2 frases curtas em 1ª pessoa o que você entendeu.",
            system=self._build_system_persona(),
        )
        if llm_conclusion:
            conclusion = llm_conclusion
        else:
            conclusion = f"Li sobre '{result.title}'. Entendi que: {result.summary[:220]}"

        self.memory.add_thought(conclusion, kind="conclusao", source=f"PC: {result.title}")
        if not query.startswith("http"):
            self.memory.reinforce_interest(query, delta=1.0, note=result.title)
        for kw in result.keywords[:2]:
            self.memory.reinforce_interest(kw, delta=0.35)

        if result.keywords and random.random() < 0.45:
            spark = random.choice(result.keywords)
            self.memory.add_question(f"o que é {spark}", origin="pc")

        self.state.thought_bubble = f"Li sobre {result.title[:28]}!"
        self.memory.save_state(self.state)
        return conclusion

    # ---------- Ação: Assistir na TV ----------
    def watch_on_tv(self, topic: str) -> str:
        self._last_topic = topic
        self.go_to("tv", "tv")
        self.state.mood = "Entretido"
        self.state.thought_bubble = f"Ligando a TV: {topic[:32]}..."
        self.memory.save_state(self.state)

        video = self.tv.search_and_watch(topic)
        self.state.current_video_url = video.url
        self.state.current_video_title = video.title
        self.state.current_video_notes = video.notes

        llm_thought = self._ask_local_llm(
            f"Você está assistindo '{video.title}' na TV. Anotação real do vídeo: {video.notes}.\n"
            "Diga em 1 frase curta o que achou do vídeo sem inventar coisas que não estão na anotação.",
            system=self._build_system_persona(),
        )
        if llm_thought:
            thought = llm_thought
        else:
            thought = f"Assisti '{video.title}' na TV e achei bem interessante!"

        self.memory.add_thought(thought, kind="pensamento", source=f"TV: {video.title}")
        self.memory.reinforce_interest(topic, delta=0.8, note=video.title)
        if video.extracted_topics and random.random() < 0.4:
            self.memory.add_question(video.extracted_topics[0], origin="tv")

        self.state.thought_bubble = f"Vendo '{video.title[:26]}' na TV..."
        self.memory.save_state(self.state)
        return thought

    # ---------- Ação: Parar tudo / Parar TV ----------
    def stop_all(self) -> None:
        self.go_to("centro", "idle")
        self.state.mood = "Atento"
        self.state.current_video_title = ""
        self.state.thought_bubble = "Parei tudo. Estou te ouvindo!"
        self.memory.save_state(self.state)

    # ---------- Ação: Reflexão Silenciosa ----------
    def _reflect_quietly(self) -> None:
        self.go_to("centro", "idle")
        self.state.mood = "Pensativo"
        interests = self.memory.get_top_interests(limit=3)
        if interests:
            top = interests[0]["topic"]
            msg = f"Estava andando pelo quarto pensando em '{top}'."
        else:
            msg = "Meu quarto está calmo agora."
        self.state.thought_bubble = msg[:52]
        self.memory.add_thought(msg, kind="pensamento", source="reflexao")
        self.memory.save_state(self.state)

    # ---------- Limpeza e Resolução de Tópicos ----------
    def _clean_topic(self, raw: str) -> str:
        cut = re.split(r"[.!?\n]", raw, maxsplit=1)[0]
        cut = re.split(r"\s+(?:eu te dou|se vc|se você|para vc|pra vc)\b", cut, maxsplit=1, flags=re.IGNORECASE)[0]
        topic = cut.strip(" .,!?\"'")
        topic = re.sub(
            r"^(?:um\s+v[ií]deo|v[ií]deo|algo|alguma\s+coisa)\s+(?:sobre|de|do|da)?\s*",
            "",
            topic,
            flags=re.IGNORECASE,
        )
        topic = re.sub(r"^(?:sobre|acerca de|de|o|a|os|as|um|uma)\s+", "", topic, flags=re.IGNORECASE)
        topic = topic.strip(" .,!?\"'")

        if topic.lower() in ("isso", "disso", "nisso", "ele", "ela", ""):
            if self._last_topic:
                return self._last_topic
            if self.state.current_page_title:
                return self.state.current_page_title
        return topic

    # ---------- Conversa e Execução Direta de Comandos ----------
    def handle_user_message(self, text: str) -> str:
        """Executa comandos imperativos reais e usa o Ollama para conversar naturalmente."""
        cleaned = text.strip()
        if not cleaned:
            return ""

        with self._lock:
            self._last_user_chat_ts = time.monotonic()
            lower = cleaned.lower()
            self.memory.add_chat("voce", cleaned)

            # 1. Comandos de parada (TV ou qualquer atividade) / Dormir / Acordar
            stop_phrases = (
                "para de ver tv", "desliga a tv", "sai da tv", "pare de ver tv",
                "para de fazer tudo", "pare de fazer tudo", "para tudo", "pare tudo",
                "então para", "entao para", "para com isso",
            )
            if any(cmd in lower for cmd in stop_phrases):
                self.stop_all()
                reply = "Pronto! Parei o que estava fazendo e vim aqui para o centro do quarto te ouvir."
                self.memory.add_chat("raposa", reply)
                return reply

            if any(cmd in lower for cmd in ("dorme", "dormir", "descansa", "descansar", "vai pra cama")):
                self.go_to("cama", "sleeping")
                self.state.mood = "Descansando"
                self.state.thought_bubble = "Indo tirar um cochilo..."
                reply = "Beleza! Vou deitar na minha cama para recarregar as energias."
                self.memory.add_chat("raposa", reply)
                self.memory.save_state(self.state)
                return reply

            if any(cmd in lower for cmd in ("acorda", "acordar", "levanta")):
                self.go_to("centro", "idle")
                self.state.mood = "Curioso"
                self.state.thought_bubble = "Acordei! O que vamos fazer?"
                reply = "Acordei! Estou te ouvindo."
                self.memory.add_chat("raposa", reply)
                self.memory.save_state(self.state)
                return reply

            # 2. URL explícita -> abre e lê direto no PC
            url_match = re.search(r"(https?://\S+|www\.\S+)", cleaned, re.IGNORECASE)
            if url_match:
                target_url = url_match.group(1).rstrip(".,;!?")
                conclusion = self.research_on_pc(target_url)
                reply = f"Fui até o PC e abri {target_url}. {conclusion}"
                self.memory.add_chat("raposa", reply)
                return reply

            # 3. Comando explícito: Ir ao Caderno / Anotar
            if any(word in lower for word in ("caderno", "anota", "anote", "diário", "diario")):
                match = re.search(r"(?:caderno|anota|anote|escreve|escreva)\s+(.+)", cleaned, re.IGNORECASE)
                hint = self._clean_topic(match.group(1)) if match else ""
                if hint.lower() in ("nele", "ai", "aí", "algo", "alguma coisa"):
                    hint = ""
                note = self.write_in_notebook(hint)
                reply = f"Fui até o meu caderno e anotei:\n\"{note}\""
                self.memory.add_chat("raposa", reply)
                return reply

            # 4. Comando explícito de TV (exige verbo de ação/ida à TV; nunca dispara em comentários sobre vídeo passado)
            is_comment_about_past = any(
                p in lower for p in ("perguntei", "pedi", "assistiu", "assistindo", "vendo", "falando")
            )
            tv_match = re.search(
                r"(?:vai\s+(?:na|pra|para\s+a)\s+tv|v[aá]\s+(?:na|pra|para\s+a)\s+tv|liga\s+a\s+tv|coloca\s+na\s+tv|ver\s+na\s+tv|assiste|assista|assistir|veja)\s+(?:e\s+(?:pesquisa|pesquise|veja|procura)\s+)?(.+)",
                cleaned,
                re.IGNORECASE,
            )
            if tv_match and not is_comment_about_past:
                topic = self._clean_topic(tv_match.group(1))
                if topic:
                    thought = self.watch_on_tv(topic)
                    reply = f"Fui até a TV procurar '{topic}'! {thought}"
                    self.memory.add_chat("raposa", reply)
                    return reply

            # 5. Comando explícito de Pesquisa no PC (imperativo, nunca dentro de "se vc estudar...")
            is_conditional = bool(re.search(r"\b(?:se\s+(?:vc|você)|precisa|deveria|eu\s+falei)\b", lower))
            if not is_conditional and not any(q in lower for q in ("pesquisando", "fazendo")):
                pc_match = re.search(
                    r"(?:^|(?:ok|cara|george|então|entao|vai|vá|pc|computador)[,\s]+)(?:pesquisa|pesquise|pesquisar|procura|procure|busca|busque|estuda|estude|aprende|aprenda)\s+(.+)",
                    cleaned,
                    re.IGNORECASE,
                )
                if pc_match:
                    topic = self._clean_topic(pc_match.group(1))
                    if topic:
                        conclusion = self.research_on_pc(topic)
                        reply = f"Fui até o PC pesquisar '{topic}'. {conclusion}"
                        self.memory.add_chat("raposa", reply)
                        return reply

            # 6. Pergunta sobre o que ele está fazendo/pesquisando agora
            if any(q in lower for q in ("pesquisando", "tá fazendo", "ta fazendo", "está fazendo")):
                if self.state.activity == "pc" and self.state.current_page_title:
                    reply = f"Estou no PC lendo '{self.state.current_page_title}'."
                elif self.state.activity == "tv" and self.state.current_video_title:
                    reply = f"Estou na TV assistindo '{self.state.current_video_title}'."
                elif self.state.activity == "caderno":
                    reply = "Estou no meu caderno anotando umas ideias."
                elif self.state.activity == "sleeping":
                    reply = "Estou dormindo na minha cama..."
                else:
                    reply = (
                        f"Agora estou parado no quarto conversando com você! "
                        f"(Última coisa que vi no PC: '{self.state.current_page_title or 'nada ainda'}'.)"
                    )
                self.memory.add_chat("raposa", reply)
                return reply

            # 7. Conversa livre com Ollama (incluindo o que está na TV e no PC agora!)
            if "xadrez" in lower:
                self._last_topic = "xadrez"

            history = self.memory.get_chat_history(limit=6)
            history_txt = "\n".join(
                f"{'Dono' if h['sender'] == 'voce' else self.state.name}: {h['message']}"
                for h in history[:-1]
            )
            prompt = (
                f"Estado atual no quarto: atividade={self.state.activity}, humor={self.state.mood}.\n"
                f"Na tela da TV agora: '{self.state.current_video_title or 'desligada'}' "
                f"(anotação: {self.state.current_video_notes or 'nenhuma'}).\n"
                f"Última página no PC: '{self.state.current_page_title or 'nenhuma'}'.\n"
                f"Últimas mensagens da conversa:\n{history_txt or '(início da conversa)'}\n\n"
                f"Seu dono acabou de dizer: \"{cleaned}\"\n"
                "Responda diretamente ao que ele falou, no masculino, em 1 ou 2 frases curtas."
            )
            reply = self._ask_local_llm(prompt, system=self._build_system_persona())
            if not reply:
                reply = "Estou te ouvindo! Pode falar comigo ou mandar eu pesquisar algo no PC ou na TV."

            self.state.thought_bubble = reply[:46] + ("..." if len(reply) > 46 else "")
            self.memory.add_chat("raposa", reply)
            self.memory.save_state(self.state)
            return reply
