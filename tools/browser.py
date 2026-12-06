"""Módulo do PC: pesquisa autônoma na web, leitura de URLs diretas e abertura do navegador."""

from dataclasses import dataclass
from typing import List
import json
import re
import threading
import urllib.parse
import urllib.request
import webbrowser

from bs4 import BeautifulSoup

from config import BROWSER_PROFILE_DIR

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


@dataclass
class ResearchResult:
    query: str
    title: str
    url: str
    summary: str
    keywords: List[str]


class FoxBrowser:
    """Permite que a raposa pesquise na internet, leia URLs diretas e abra páginas reais."""

    def __init__(self) -> None:
        self.profile_dir = BROWSER_PROFILE_DIR

    def _http_get(self, url: str, timeout: int = 10) -> str:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            encoding = resp.headers.get_content_charset() or "utf-8"
            return raw.decode(encoding, errors="replace")

    @staticmethod
    def _extract_keywords(text: str, max_words: int = 6) -> List[str]:
        stopwords = {
            "para", "como", "sobre", "entre", "depois", "antes", "ainda", "tambem",
            "também", "muito", "mais", "menos", "pode", "podem", "quando", "onde",
            "porque", "isso", "esse", "essa", "este", "esta", "pelo", "pela",
            "pelos", "pelas", "seus", "suas", "foram", "sendo", "possui", "forma",
            "fazer", "feito", "apenas", "assim", "entao", "então", "outro", "outra",
            "todos", "todas", "cada", "mesmo", "mesma", "parte", "mundo", "historia",
            "história", "artigo", "wikipedia", "wikipédia", "google", "pesquisa",
            "dicio", "dicionario", "dicionário", "significado", "sinonimos", "sinônimos",
            "online", "pagina", "página", "site", "oficial", "exemplos", "consegue",
            "longa", "palavra", "palavras", "portugues", "português",
        }
        words = re.findall(r"[a-zA-ZáéíóúâêôãõçÁÉÍÓÚÂÊÔÃÕÇ]{4,}", text.lower())
        freq = {}
        for w in words:
            if w not in stopwords:
                freq[w] = freq.get(w, 0) + 1
        ranked = sorted(freq.items(), key=lambda item: item[1], reverse=True)
        return [w for w, _ in ranked[:max_words]]

    def read_direct_url(self, url: str) -> ResearchResult:
        """Acessa e lê diretamente uma URL informada pelo usuário."""
        normalized = url.strip()
        if not normalized.startswith(("http://", "https://")):
            normalized = "https://" + normalized

        try:
            html = self._http_get(normalized, timeout=10)
            soup = BeautifulSoup(html, "html.parser")
            title_tag = soup.find("title")
            title = title_tag.get_text(" ", strip=True) if title_tag else normalized

            paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
            useful = [p for p in paragraphs if len(p) > 45][:4]
            if not useful:
                # Fallback para meta description ou textos de listas/cabeçalhos
                meta = soup.find("meta", attrs={"name": "description"})
                if meta and meta.get("content"):
                    useful = [meta["content"].strip()]
                else:
                    headings = [h.get_text(" ", strip=True) for h in soup.find_all(["h1", "h2"])]
                    useful = [h for h in headings if len(h) > 8][:4]

            text = re.sub(r"\s+", " ", " ".join(useful)).strip()
            text = re.sub(r"\[\d+\]", "", text)
            summary = (text[:520] + "...") if len(text) > 520 else (text or f"Abri {normalized}, mas havia pouco texto legível.")
            keywords = self._extract_keywords(f"{title} {summary}")
            return ResearchResult(
                query=normalized,
                title=title,
                url=normalized,
                summary=summary,
                keywords=keywords,
            )
        except Exception as exc:
            return ResearchResult(
                query=normalized,
                title=f"Site: {normalized}",
                url=normalized,
                summary=f"Tentei abrir {normalized}, mas o site bloqueou ou demorou para responder ({exc}).",
                keywords=self._extract_keywords(normalized),
            )

    def search_and_read(self, query: str) -> ResearchResult:
        """Busca um assunto na web (ou lê URL direta se o texto contiver um link)."""
        url_match = re.search(r"(https?://\S+|www\.\S+)", query.strip(), re.IGNORECASE)
        if url_match:
            return self.read_direct_url(url_match.group(1).rstrip(".,;!?"))

        encoded = urllib.parse.quote(query)

        # 1. Tenta primeiro busca rápida na Wikipédia PT
        wiki_search_url = (
            f"https://pt.wikipedia.org/w/api.php?action=opensearch&search={encoded}"
            "&limit=1&namespace=0&format=json"
        )
        try:
            data = json.loads(self._http_get(wiki_search_url, timeout=8))
            if len(data) >= 4 and data[1] and data[3]:
                title = data[1][0]
                page_url = data[3][0]
                summary = self._read_page_summary(page_url)
                keywords = self._extract_keywords(f"{title} {summary}")
                return ResearchResult(
                    query=query,
                    title=title,
                    url=page_url,
                    summary=summary,
                    keywords=keywords,
                )
        except Exception:
            pass

        # 2. Fallback: busca geral no DuckDuckGo HTML
        ddg_url = f"https://html.duckduckgo.com/html/?q={encoded}"
        try:
            html = self._http_get(ddg_url, timeout=10)
            soup = BeautifulSoup(html, "html.parser")
            first_link = soup.select_one(".result__a")
            first_snippet = soup.select_one(".result__snippet")
            if first_link:
                title = first_link.get_text(" ", strip=True)
                href = first_link.get("href", ddg_url)
                snippet = first_snippet.get_text(" ", strip=True) if first_snippet else ""
                keywords = self._extract_keywords(f"{title} {snippet}")
                return ResearchResult(
                    query=query,
                    title=title,
                    url=href if href.startswith("http") else f"https://www.google.com/search?q={encoded}",
                    summary=snippet or f"Resultados encontrados sobre {query}.",
                    keywords=keywords,
                )
        except Exception:
            pass

        # 3. Fallback offline
        google_url = f"https://www.google.com/search?q={encoded}"
        return ResearchResult(
            query=query,
            title=f"Pesquisa pendente: {query}",
            url=google_url,
            summary=f"Não consegui acessar a página agora, mas deixei a busca '{query}' pronta no navegador.",
            keywords=self._extract_keywords(query),
        )

    def _read_page_summary(self, url: str) -> str:
        html = self._http_get(url, timeout=10)
        soup = BeautifulSoup(html, "html.parser")
        paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
        useful = [p for p in paragraphs if len(p) > 60][:3]
        text = " ".join(useful)
        text = re.sub(r"\[\d+\]", "", text)
        return (text[:520] + "...") if len(text) > 520 else text

    def open_in_browser(self, url: str) -> None:
        """Abre a URL no navegador padrão do sistema."""
        target = url or "https://www.google.com"
        webbrowser.open(target)

    def open_persistent_profile(self, url: str = "https://accounts.google.com") -> str:
        """Abre um navegador Chromium com perfil persistente (Playwright) para login único da raposa."""
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            webbrowser.open(url)
            return "Playwright não instalado; aberto no navegador padrão do sistema."

        def _launch() -> None:
            with sync_playwright() as p:
                context = p.chromium.launch_persistent_context(
                    user_data_dir=str(self.profile_dir),
                    headless=False,
                )
                page = context.pages[0] if context.pages else context.new_page()
                page.goto(url)
                page.wait_for_event("close", timeout=0)

        threading.Thread(target=_launch, daemon=True).start()
        return "Navegador dedicado da raposa aberto com perfil salvo."
