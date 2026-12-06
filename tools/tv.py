"""Módulo da TV: busca vídeos no YouTube, lê transcrições e abre o player."""

from dataclasses import dataclass
from typing import List, Optional
import re
import urllib.parse
import urllib.request
import webbrowser

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


@dataclass
class VideoWatchResult:
    query: str
    title: str
    url: str
    video_id: str
    notes: str
    extracted_topics: List[str]


class FoxTV:
    """Simula a TV da raposa ligada ao YouTube."""

    def search_and_watch(self, query: str) -> VideoWatchResult:
        """Procura um vídeo no YouTube, tenta ler a legenda/transcrição e gera anotações."""
        encoded = urllib.parse.quote(query)
        search_url = f"https://www.youtube.com/results?search_query={encoded}"
        video_id = ""
        title = f"YouTube: {query}"

        try:
            req = urllib.request.Request(search_url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=10) as resp:
                html = resp.read().decode("utf-8", errors="replace")

            match_id = re.search(r'"videoId":"([a-zA-Z0-9_-]{11})"', html)
            if match_id:
                video_id = match_id.group(1)

            match_title = re.search(r'"title":\{"runs":\[\{"text":"([^"]+)"\}\]', html)
            if match_title:
                title = match_title.group(1)
        except Exception:
            pass

        video_url = f"https://www.youtube.com/watch?v={video_id}" if video_id else search_url
        transcript_excerpt = self._try_fetch_transcript(video_id) if video_id else None

        if transcript_excerpt:
            notes = f"Assisti '{title}' e peguei este trecho da fala: \"{transcript_excerpt}\""
        else:
            notes = f"Assisti '{title}' na TV e fiquei pensando no tema '{query}'."

        topics = self._extract_topics(f"{query} {title} {transcript_excerpt or ''}")
        return VideoWatchResult(
            query=query,
            title=title,
            url=video_url,
            video_id=video_id,
            notes=notes,
            extracted_topics=topics,
        )

    @staticmethod
    def _try_fetch_transcript(video_id: str) -> Optional[str]:
        """Se youtube-transcript-api estiver instalada, lê o começo da legenda do vídeo."""
        try:
            from youtube_transcript_api import YouTubeTranscriptApi

            segments = YouTubeTranscriptApi.get_transcript(video_id, languages=["pt", "pt-BR", "en"])
            joined = " ".join(seg.get("text", "") for seg in segments[:12]).strip()
            return (joined[:280] + "...") if len(joined) > 280 else joined
        except Exception:
            return None

    @staticmethod
    def _extract_topics(text: str) -> List[str]:
        stopwords = {
            "youtube", "video", "vídeo", "assistir", "assiste", "sobre", "como",
            "para", "entre", "muito", "mais", "esse", "essa", "isso", "aqui",
            "oficial", "completo", "ao", "vivo", "episodio", "episódio",
        }
        words = re.findall(r"[a-zA-ZáéíóúâêôãõçÁÉÍÓÚÂÊÔÃÕÇ]{4,}", text.lower())
        seen = []
        for w in words:
            if w not in stopwords and w not in seen:
                seen.append(w)
        return seen[:4]

    @staticmethod
    def open_on_youtube(url: str) -> None:
        webbrowser.open(url or "https://www.youtube.com")
