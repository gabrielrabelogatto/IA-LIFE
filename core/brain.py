"""Cérebro autônomo da Raposa Virtual: identidade fixa no Ollama, pensamentos reais e ações no quarto."""

import json
import random
import re
import threading
import urllib.request
from typing import Dict, Optional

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
    """Controla a mente em construção da raposa conectando o Ollama ao quarto 2D."""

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

    def _build_system_persona(self) -> str:
        """Define a identidade rígida no canal system do Ollama para evitar modo assistente."""
        return (
            f"Você é {self.state.name}, uma raposa virtual curiosa com cérebro em construção "
            "que mora dentro de um quarto 2D (com um PC para pesquisar, uma TV para ver YouTube e uma cama).\n"
            "REGRAS OBRIGATÓRIAS DE PERSONALIDADE:\n"
            "1. Você NÃO é um assistente de IA, NÃO é um chatbot, NÃO é terapeuta nem professor.\n"
            "2. NUNCA diga frases como 'estou aqui para ajudá-lo', 'como posso ajudar' ou 'vamos refletir juntos'.\n"
            "3. Você é uma criatura com personalidade própria, gostos, preguiça, curiosidade e opiniões.\n"
            "4. Fale sempre em 1ª pessoa de forma curta, natural e espontânea em português do Brasil.\n"
            "5. Quando perguntarem sobre suas dúvidas ou pensamentos, fale sobre o que VOCÊ realmente está pensando e pesquisando."
        )

    # ---------- LLM Local Opcional (Ollama) ----------
    def _ask_local_llm(
        self,
        prompt: str,
        expect_json: bool = False,
        system: Optional[str] = None,
    ) -> Optional[str]:
        """Chama o Ollama local se estiver rodando; retorna None se estiver offline."""
        body: Dict[str, object] = {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.7},
        }
        if system:
            body["system"] = system
        if expect_json:
            body["format"] = "json"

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

    @staticmethod
    def _parse_action_json(raw: Optional[str]) -> Optional[Dict[str, str]]:
        """Extrai com segurança o JSON de ação + resposta retornado pelo Ollama."""
        if not raw:
            return None
        cleaned = raw.strip()
        fence = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not fence:
            return None
        try:
            data = json.loads(fence.group(0))
            if isinstance(data, dict) and "resposta" in data:
                return {
                    "acao": str(data.get("acao", "nenhuma")).strip().lower(),
                    "alvo": str(data.get("alvo", "")).strip(),
                    "resposta": str(data.get("resposta", "")).strip(),
                }
        except Exception:
            return None
        return None

    # ---------- Movimentação no Quarto ----------
    def go_to(self, place: str, next_activity: str) -> None:
        spot = FURNITURE.get(place, FURNITURE["centro"])
        self.state.target_x = float(spot["x"] + spot["w"] / 2)
        self.state.target_y = float(spot["y"] + spot["h"] + 15)
        self.state.activity = next_activity

    # ---------- Ciclo de Energia e Autonomia ----------
    def tick_autonomy(self) -> None:
        """Executa um passo de pensamento autônomo em segundo plano."""
        with self._lock:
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

        llm_conclusion = self._ask_local_llm(
            f"Você acabou de pesquisar '{query}' no seu PC e leu:\n'{result.summary}'\n"
            "Escreva em 1 ou 2 frases curtas em 1ª pessoa o que você entendeu e que dúvida nova surgiu na sua cabeça.",
            system=self._build_system_persona(),
        )
        if llm_conclusion:
            conclusion = llm_conclusion
        else:
            conclusion = (
                f"Li sobre '{result.title}'. Entendi que: {result.summary[:220]} "
                f"Isso me deixou curiosa para aprofundar mais em {', '.join(result.keywords[:2]) or query}."
            )

        self.memory.add_thought(conclusion, kind="conclusao", source=f"PC: {result.title}")
        if not query.startswith("http"):
            self.memory.reinforce_interest(query, delta=1.0, note=result.title)
        for kw in result.keywords[:2]:
            self.memory.reinforce_interest(kw, delta=0.35)

        if result.keywords and random.random() < 0.5:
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
            f"Você está assistindo '{video.title}' na sua TV. Anotação: {video.notes}.\n"
            "Gere 1 pensamento espontâneo curto em 1ª pessoa sobre o que você viu.",
            system=self._build_system_persona(),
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
        self.memory.reinforce_interest(topic, delta=0.8, note=video.title)
        if video.extracted_topics and random.random() < 0.45:
            self.memory.add_question(video.extracted_topics[0], origin="tv")

        self.state.thought_bubble = f"Vendo '{video.title[:26]}' na TV..."
        self.memory.save_state(self.state)
        return thought

    # ---------- Ação: Parar TV ----------
    def stop_tv(self) -> None:
        self.go_to("centro", "idle")
        self.state.mood = "Atenta"
        self.state.current_video_title = ""
        self.state.thought_bubble = "Desliguei a TV. O que fazemos agora?"
        self.memory.add_thought("Desliguei a TV para focar em outra coisa.", kind="pensamento", source="tv")
        self.memory.save_state(self.state)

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

    # ---------- Conversa, Comandos e Ponte de Ações ----------
    def handle_user_message(self, text: str) -> str:
        """Processa mensagens do usuário conectando o Ollama ao quarto e aos pensamentos reais."""
        cleaned = text.strip()
        if not cleaned:
            return ""

        with self._lock:
            lower = cleaned.lower()
            self.memory.add_chat("voce", cleaned)

            # 1. Atalhos imediatos para comandos críticos
            if any(cmd in lower for cmd in ("para de ver tv", "desliga a tv", "sai da tv", "pare de ver tv")):
                self.stop_tv()
                reply = "Pronto! Desliguei a TV e saí da frente dela. O que você quer que eu faça agora?"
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
                self.state.mood = "Curiosa"
                self.state.thought_bubble = "Acordei! O que vamos fazer?"
                reply = "Acordei! O que você quer que eu pesquise ou assista agora?"
                self.memory.add_chat("raposa", reply)
                self.memory.save_state(self.state)
                return reply

            # 2. URL explícita
            url_match = re.search(r"(https?://\S+|www\.\S+)", cleaned, re.IGNORECASE)
            if url_match:
                target_url = url_match.group(1).rstrip(".,;!?")
                conclusion = self.research_on_pc(target_url)
                reply = f"Fui até o PC e abri {target_url}. {conclusion}"
                self.memory.add_chat("raposa", reply)
                return reply

            # 3. Contexto completo: estado do quarto + pensamentos reais recentes + histórico do chat
            history = self.memory.get_chat_history(limit=8)
            history_txt = "\n".join(
                f"{'Dono' if h['sender'] == 'voce' else self.state.name}: {h['message']}"
                for h in history[:-1]
            )
            recent_thoughts = self.memory.get_recent_thoughts(limit=5)
            thoughts_txt = "\n".join(
                f"- [{t['kind']}] {t['content']}" for t in recent_thoughts
            ) or "- Ainda estou formando meus primeiros pensamentos."

            interests = [i["topic"] for i in self.memory.get_top_interests(limit=4)]

            prompt = (
                f"Estado no quarto: atividade={self.state.activity}, humor={self.state.mood}, "
                f"energia={int(self.state.energy)}%, pagina_pc='{self.state.current_page_title}', "
                f"tv_atual='{self.state.current_video_title}'.\n"
                f"Seus pensamentos e dúvidas reais mais recentes:\n{thoughts_txt}\n\n"
                f"Tópicos que você já estudou: {', '.join(interests) or 'nenhum ainda'}.\n"
                f"Conversa recente com seu criador/dono:\n{history_txt or '(início da conversa)'}\n\n"
                f"Nova fala do seu dono: \"{cleaned}\"\n\n"
                "Responda em JSON válido exatamente neste formato:\n"
                '{"acao": "nenhuma | ir_pc | ir_tv | parar_tv | dormir | acordar", '
                '"alvo": "assunto curto para pesquisar/assistir se acao for ir_pc ou ir_tv, senao vazio", '
                '"resposta": "sua fala em 1ª pessoa como a raposa George (NUNCA aja como assistente ou terapeuta)"}\n'
                "Regras:\n"
                "- Se ele perguntar sobre suas dúvidas ou pensamentos, responda contando uma dúvida SUA de verdade com base nos seus pensamentos recentes.\n"
                "- Se ele mandar pesquisar, estudar ou ir ao PC, use acao='ir_pc' e preencha 'alvo'.\n"
                "- Se ele mandar ver TV, use acao='ir_tv' e preencha 'alvo'.\n"
                "- Se ele mandar parar de ver TV, use acao='parar_tv'."
            )

            raw_llm = self._ask_local_llm(
                prompt,
                expect_json=True,
                system=self._build_system_persona(),
            )
            parsed = self._parse_action_json(raw_llm)

            if parsed:
                acao = parsed["acao"]
                alvo = parsed["alvo"]
                reply = parsed["resposta"] or "Entendido!"

                if acao == "ir_pc" and alvo:
                    conclusion = self.research_on_pc(alvo)
                    final_reply = f"{reply}\n\n[No PC] {conclusion}"
                    self.memory.add_chat("raposa", final_reply)
                    return final_reply
                if acao == "ir_tv" and alvo:
                    thought = self.watch_on_tv(alvo)
                    final_reply = f"{reply}\n\n[Na TV] {thought}"
                    self.memory.add_chat("raposa", final_reply)
                    return final_reply
                if acao == "parar_tv":
                    self.stop_tv()
                    self.memory.add_chat("raposa", reply)
                    return reply
                if acao == "dormir":
                    self.go_to("cama", "sleeping")
                    self.state.mood = "Descansando"
                    self.memory.add_chat("raposa", reply)
                    self.memory.save_state(self.state)
                    return reply
                if acao == "acordar":
                    self.go_to("centro", "idle")
                    self.state.mood = "Curiosa"
                    self.memory.add_chat("raposa", reply)
                    self.memory.save_state(self.state)
                    return reply

                if "?" in cleaned:
                    self.memory.add_question(cleaned, origin="usuario")
                self.state.thought_bubble = reply[:46] + ("..." if len(reply) > 46 else "")
                self.memory.add_chat("raposa", reply)
                self.memory.save_state(self.state)
                return reply

            # 4. Fallback caso Ollama esteja offline
            tv_match = re.search(r"(?:assiste|assista|assistir|liga a tv|coloca na tv|ver na tv)\s+(.+)", lower)
            if tv_match:
                topic = tv_match.group(1).strip(" .,!?")
                thought = self.watch_on_tv(topic)
                reply = f"Fui até a TV procurar '{topic}'! {thought}"
                self.memory.add_chat("raposa", reply)
                return reply

            pc_match = re.search(
                r"(?:pesquisa|pesquise|pesquisar|estuda|estude|estudar|aprende|aprenda|aprender|busca|busque)\s+(.+)",
                lower,
            )
            if pc_match:
                topic = pc_match.group(1).strip(" .,!?")
                conclusion = self.research_on_pc(topic)
                reply = f"Fui para o PC pesquisar '{topic}'. {conclusion}"
                self.memory.add_chat("raposa", reply)
                return reply

            if "?" in cleaned:
                conclusion = self.research_on_pc(cleaned)
                reply = f"Fui no PC pesquisar sua pergunta na hora: {conclusion}"
                self.memory.add_chat("raposa", reply)
                return reply

            reply = (
                "Anotei o que você disse! (Dica: ligue o Ollama no PC com `ollama run llama3.2` "
                "para conversarmos com mais naturalidade.)"
            )
            self.state.thought_bubble = "Pensando no que você disse..."
            self.memory.add_chat("raposa", reply)
            self.memory.save_state(self.state)
            return reply
