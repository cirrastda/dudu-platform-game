# Como o Jogo Funciona e Arquitetura

> Voltar para o índice: [README.md](../README.md)

Este documento descreve a jogabilidade, a arquitetura interna do código e como recursos de mídia e persistência funcionam em Desktop e Android.

---

## 1. Visão Geral da Jogabilidade

**Jump and Hit** é um jogo de plataforma 2D em orientação paisagem (`1200x800` base, escalonável para tela cheia mantendo proporção).

- **Progressão**: 51 fases no modo completo (10 fases no modo Demo), divididas em 5 mundos com temas visuais, trilhas e inimigos próprios, culminando no boss final na fase 51.
- **Vidas e Pontuação**: 3 vidas iniciais, pontuação por plataformas alcançadas e inimigos derrotados, com vidas extras por marcos de pontuação.
- **Power-ups**:
  - Escudo (`shield`)
  - Invencibilidade temporária (`invincibility`)
  - Pulo duplo (`double_jump`)
  - Super tiro (`super_shot`)
  - Redução de tempo / câmera lenta (`tempo`, com transição de trilha sonora)
- **Acessibilidade e Visual**:
  - Modo retrô `8-bit` (downscale + scanlines).
  - Filtros de daltonismo (`deuteranopia`, `protanopia`, `tritanopia`).
  - Controle de volume independente para música e efeitos sonoros.
  - Vibração para joysticks compatíveis.

---

## 2. Arquitetura do Código

```text
main.py / bootstrap.py
 └── internal/engine/game.py (Classe Game - orquestrador principal)
      ├── internal/engine/state.py            # Máquina de estados (SPLASH, MENU, PLAYING, etc.)
      ├── internal/engine/screen.py           # Gerenciamento de tela, escala e fullscreen
      ├── internal/engine/video.py            # VideoPlayer (MoviePy no PC / fallback Pygame no Android)
      ├── internal/engine/ranking.py          # Ranking Top 10 persistente (JSON)
      ├── internal/engine/joystick.py         # Detecção, perfis e vibração de controles
      ├── internal/engine/mod_loader.py       # Carregamento dinâmico de MODs em mods/
      ├── internal/engine/sound/              # Mixer, trilhas sonoras e efeitos sonoros
      ├── internal/engine/level/              # Geração de fases, inimigos e mapeamento de músicas
      └── internal/engine/game_modules/       # Módulos delegados (events, update, draw, menu, life, score, pool, etc.)
```

### Utilitários centrais (`internal/utils/`)

- **`constants.py`**: resolução lógica (`1200x800`), FPS (`60`), física (`GRAVITY`, `JUMP_STRENGTH`, `PLAYER_SPEED`) e paleta de cores.
- **`functions.py`**:
  - `resource_path(relative_path)`: resolve caminhos relativos de assets para desenvolvimento, PyInstaller (`_MEIPASS` / `sys.frozen`) e Android (`python-for-android`).
  - `load_env_config()`: carrega `.env` em desenvolvimento e aplica overrides por variáveis de ambiente. Em executável congelado ou Android, ignora `.env` e assume modo `production` + `fullscreen`.
- **`build_config.py`**:
  - `is_android()`: detecta execução via `python-for-android`.
  - `DEBUG_MODE` / `BUILD_DEBUG_MODE`: controla a tela de erro com traceback no Pygame (ativa apenas em builds de teste/debug).
- **`edition.py`**: identifica se o jogo está rodando como versão **Completa** (51 fases) ou **Demo** (10 fases).

---

## 3. Como Mídia e Assets Funcionam

Todos os recursos usam caminhos relativos resolvidos via `resource_path(...)` e passam por cache em memória (`internal/resources/cache.py`).

| Tipo | Pasta | Formatos | Reprodução no Desktop | Reprodução no Android |
| :--- | :--- | :--- | :--- | :--- |
| Imagens e sprites | `imagens/` | `.png`, `.jpg`, `.ico` | `pygame.image` | `pygame.image` (SDL2_image) |
| Trilhas sonoras | `musicas/` | `.mp3` | `pygame.mixer.music` | `pygame.mixer.music` (SDL2_mixer) |
| Efeitos sonoros | `sounds/` | `.mp3` | `pygame.mixer.Sound` | `pygame.mixer.Sound` (SDL2_mixer) |
| Abertura e final | `videos/` e `imagens/intro`, `imagens/final` | `.mp4`, `.mp3`, `.png`, `.jpg` | `moviepy` + `videos/*.mp3` | Fallback nativo Pygame (sequência de frames com fade + `videos/*.mp3`) |

> **Por que o Android usa fallback para vídeo?**
> A biblioteca `moviepy` (e `imageio-ffmpeg`) não compila de forma confiável no `python-for-android`. No Android, o `VideoPlayer` detecta o ambiente automaticamente e exibe os frames estáticos com transição suave sincronizados com o áudio `.mp3` via `pygame.mixer.music`, mantendo 100% de compatibilidade com SDL2.

---

## 4. Persistência de Dados (Saves, Configurações e Ranking)

- **Em desenvolvimento**: arquivos JSON são gravados em `saves/` (`autosave.json`, `settings.json`) e `records/` (`top10.json`) no diretório do projeto.
- **Em executável PyInstaller**: dados são gravados no diretório de usuário (`%APPDATA%/platform-game/saves` no Windows ou `~/.platform-game/saves` no Linux/macOS).
- **No Android**: gravados no diretório privado gravável do aplicativo fornecido pelo `python-for-android`.
