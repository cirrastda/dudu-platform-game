# Jump and Hit

**Versão:** `0.0.3-alpha.1` | **Engine:** Python + Pygame | **Plataformas:** Windows, Linux, macOS e Android

> **Status:** Versão alpha em desenvolvimento ativo. Ajude o garoto a atravessar 51 fases em 5 mundos diferentes para recuperar seu videogame.

---

## Documentação

Toda a documentação detalhada está organizada na pasta [`docs/`](docs/):

| Documento | Conteúdo |
| :--- | :--- |
| [Como o Jogo Funciona e Arquitetura](docs/architecture-and-gameplay.md) | Mecânicas, mundos, power-ups, estrutura interna do código, assets e mídia |
| [Configuração e Desenvolvimento](docs/configuration.md) | Pré-requisitos em máquina nova, `.venv`, `.env`, variáveis de ambiente e testes |
| [Build Desktop (Windows, Linux e macOS)](docs/build-desktop.md) | Pré-requisitos por SO, PyInstaller, executável único, distribuição e troubleshooting |
| [Build Android (Buildozer e GitHub Actions)](docs/build-android.md) | APK `debug` vs `release`, `DEBUG_MODE`, assinatura com `.keystore` e build local (WSL2/Linux) |
| [Edição Demo](docs/demo-edition.md) | Regras das 10 fases, como testar localmente e como compilar a versão Demo |
| [Sistema de MODs](docs/mods.md) | Como instalar e criar MODs em Python usando `init_mod(game)` |
| [Histórico de Mudanças (Changelog)](CHANGELOG.md) | Registro de versões e alterações do projeto |

---

## Principais Recursos

- **51 fases** distribuídas em 5 mundos temáticos + batalha contra o boss final.
- **Edição Completa e Edição Demo** (10 primeiras fases com tela de conversão).
- **Sistema de armas e power-ups**: tiros, super tiro, escudo, invencibilidade, pulo duplo e redução de tempo.
- **Mídia completa**: vídeo de abertura e encerramento (com fallback automático para Android), trilha sonora por fase e efeitos sonoros.
- **Controles flexíveis**: teclado, joystick/gamepad (com vibração opcional) e perfis configuráveis.
- **Acessibilidade e extras**: modo visual 8-bit, filtros para daltonismo, ranking local Top 10, autosave e suporte a **MODs**.

---

## Início Rápido (Desenvolvimento)

Pré-requisitos mínimos: **Python 3.8+** e **Git**.

```bash
# 1. Clonar o repositório
git clone <url-do-repositorio>
cd platform-game2

# 2. Criar e ativar o ambiente virtual
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Executar o jogo
python main.py
```

Para detalhes de configuração por sistema operacional, variáveis de ambiente e arquivo `.env`, consulte [docs/configuration.md](docs/configuration.md).

---

## Controles

### Teclado

| Ação | Teclas padrão |
| :--- | :--- |
| Mover | `←` / `→` ou `A` / `D` |
| Pular | `Espaço`, `↑` ou `W` |
| Agachar | `↓` ou `S` |
| Atirar | `Ctrl` ou `X` |
| Pausar / Voltar | `ESC` |
| Reiniciar (Game Over) | `R` |

### Joystick / Gamepad

| Ação | Botão padrão |
| :--- | :--- |
| Mover | Analógico esquerdo ou D-Pad |
| Pular | `A` (Xbox) / `X` (PlayStation) |
| Atirar | `X` (Xbox) / `Quadrado` (PlayStation) |
| Menu / Pausa | `Start` / `Options` |

> Os controles podem ser remapeados no menu **Configurações** dentro do próprio jogo.

---

## Resumo de Builds por Plataforma

| Plataforma | Ferramenta | Comando / Fluxo | Guia completo |
| :--- | :--- | :--- | :--- |
| **Windows / Linux / macOS** (Completa) | PyInstaller | `python run_build/build.py` | [docs/build-desktop.md](docs/build-desktop.md) |
| **Windows / Linux / macOS** (Demo) | PyInstaller | `python run_build/build_demo.py` | [docs/demo-edition.md](docs/demo-edition.md) |
| **Android** (APK Debug / Release) | Buildozer + GitHub Actions | Aba **Actions → Build Android APK** | [docs/build-android.md](docs/build-android.md) |

---

## Testes

```bash
pytest
# ou
python run_tests.py
```

---

## Estrutura do Projeto

```text
platform-game2/
├── main.py                      # Ponto de entrada principal (Desktop e Android)
├── bootstrap.py                 # Ponto de entrada para executável PyInstaller
├── version.py                   # Metadados e número de versão do jogo
├── buildozer.spec               # Configuração de empacotamento Android (Buildozer)
├── requirements.txt             # Dependências Python (Desktop e testes)
├── requirements-mobile.txt      # Dependências opcionais para build mobile local
├── .github/workflows/
│   └── build-apk.yml            # Workflow manual de build Android (debug e release)
├── docs/                        # Documentação organizada por tema
├── internal/
│   ├── engine/                  # Loop principal, estados, câmera, áudio, vídeo, fases, ranking
│   ├── resources/               # Jogador, plataformas, inimigos, projéteis, power-ups, cache
│   └── utils/                   # Constantes, edição (Full/Demo), build_config e resource_path
├── run_build/                   # Scripts de build Desktop/Demo/Android
├── tests/                       # Suíte de testes automatizados (pytest)
├── mods/                        # Pasta para MODs em Python (.py)
├── imagens/                     # Sprites, fundos, ícones e frames de abertura/final
├── musicas/                     # Trilhas sonoras (.mp3)
├── sounds/                      # Efeitos sonoros (.mp3)
└── videos/                      # Vídeos (.mp4) e trilhas de abertura/final (.mp3)
```

---

## Licença

Consulte os termos de licença do projeto ou entre em contato com **CirrasTec**.
