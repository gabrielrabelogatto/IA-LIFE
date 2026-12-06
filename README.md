# Raposa Virtual — Cérebro em Construção (v1)

Aplicativo desktop em Python onde uma raposa 2D vive em seu quarto, pesquisa na internet de forma autônoma, assiste vídeos no YouTube, constrói interesses próprios ao longo do tempo, descansa quando fica sem energia e conversa com você.

## Como rodar no seu PC

1. Instale o Python 3.10 ou superior.
2. Abra o terminal na pasta `raposa_virtual` e instale as dependências:

```bash
pip install -r requirements.txt
```

3. Execute o aplicativo:

```bash
python main.py
```

## Comandos que você pode mandar no Chat
- `assiste mundial de xadrez` ou `assiste peppa pig` -> A raposa vai até a TV, busca o vídeo e gera pensamentos sobre ele.
- `pesquisa Mikhail Tal` ou `aprende python` -> A raposa vai até o PC, lê sobre o assunto e registra uma conclusão.
- `dorme` / `acorda` -> Controla o descanso dela.
- **Qualquer pergunta com `?`** -> Entra na fila de dúvidas dela para pesquisar sozinha.
- **Conversa livre** -> Influencia o peso dos interesses no cérebro dela.

## Login único da raposa (Google / YouTube / Instagram)
Clique em **Abrir Perfil Login (PC)** para abrir um navegador dedicado com perfil salvo em `data/browser_profile`. Faça login uma única vez (requer `pip install playwright` e `playwright install chromium`).

## Cérebro local mais avançado (Opcional — 100% offline)
A raposa já funciona sozinha com o motor nativo em Python. Se quiser respostas e conclusões ainda mais naturais sem usar APIs pagas, instale o [Ollama](https://ollama.com/) e rode:

```bash
ollama run llama3.2
```

O app detecta o Ollama automaticamente.

## Como gerar o `.exe` mantendo o código privado
Use o script `build_exe.bat` (com **Nuitka** instalado via `pip install nuitka`). Ele compila o Python em C/C++ nativo para dificultar engenharia reversa e gera o executável pronto para distribuir.
