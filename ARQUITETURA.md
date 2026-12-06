# Mapa da Arquitetura (para edições rápidas sem quebrar o código)

Cada arquivo tem uma única responsabilidade. Quando quiser mudar algo no futuro, basta editar apenas o arquivo correspondente:

- `main.py` — Apenas inicia a janela principal (`FoxAppWindow`).
- `config.py` — Constantes globais: tamanho da janela, coordenadas dos móveis (`FURNITURE`), taxa de sono/energia e endereço do Ollama local.
- `core/state.py` — Dataclass `FoxState` com o estado exato salvo ao fechar o app (posição x/y, energia, humor, atividade, URL/vídeo atual).
- `core/memory.py` — Persistência em SQLite (`data/raposa_brain.db`): tabelas `fox_state`, `thoughts`, `interests`, `pending_questions` e `chat_history`.
- `core/brain.py` — Lógica autônoma (`FoxBrain`): ciclo de sono, curiosidade emergente, pesquisa no PC, TV, interpretação de comandos e debate no chat.
- `tools/browser.py` — Pesquisa na web (Wikipédia / DuckDuckGo), resumo de artigos e abertura do navegador com perfil persistente (`Playwright`).
- `tools/tv.py` — Busca de vídeos no YouTube e leitura opcional de legendas (`youtube-transcript-api`).
- `ui/room_canvas.py` — Desenho 2D do quarto, móveis clicáveis (PC, TV, Cama) e animação da raposa.
- `ui/app_window.py` — Janela principal com barra de energia, abas (Pensamentos, Interesses, Chat) e popups ao clicar no PC ou na TV.
