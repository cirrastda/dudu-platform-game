# Configuração e Ambiente de Desenvolvimento

> Voltar para o índice: [README.md](../README.md)

Guia completo para configurar o projeto do zero em outra máquina, ajustar variáveis de ambiente e executar testes.

---

## 1. Pré-requisitos em uma Nova Máquina

### Requisitos comuns
- **Git** instalado.
- **Python 3.8 a 3.13** (recomendado: **Python 3.11** para melhor compatibilidade com Pygame, MoviePy e Buildozer).
- **pip** atualizado (`python -m pip install --upgrade pip`).

### Dependências de sistema por SO

#### Windows
- Instale o Python pelo site oficial marcando **"Add Python to PATH"**.
- Nenhuma biblioteca nativa extra é necessária para rodar em desenvolvimento.

#### Linux (Ubuntu / Debian)
```bash
sudo apt-get update
sudo apt-get install -y \
  python3 python3-venv python3-pip python3-dev \
  libsdl2-dev libsdl2-image-dev libsdl2-mixer-dev libsdl2-ttf-dev \
  ffmpeg
```

#### macOS
```bash
brew install python sdl2 sdl2_image sdl2_mixer sdl2_ttf ffmpeg
```

---

## 2. Instalação do Projeto

```bash
git clone <url-do-repositorio>
cd platform-game2

# Criar ambiente virtual
python -m venv .venv

# Ativar ambiente virtual
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Windows (CMD):
.venv\Scripts\activate.bat
# Linux / macOS:
source .venv/bin/activate

# Instalar dependências
pip install --upgrade pip
pip install -r requirements.txt
```

### Executar o jogo
```bash
python main.py
```

---

## 3. Configuração via `.env` (Apenas Desenvolvimento)

Você pode criar um arquivo `.env` na raiz do projeto (ignorado pelo Git) para facilitar testes locais:

```env
environment=development
fullscreen=false
window_scale=1.0
initial-stage=1
difficulty=normal
shield=off
```

| Chave | Valores aceitos | Descrição |
| :--- | :--- | :--- |
| `environment` | `production` (padrão) ou `development` | Habilita opções de dev como `initial-stage`, `difficulty` e `shield` |
| `fullscreen` | `true` / `false` | Inicia em tela cheia ou modo janela |
| `window_scale` | `0.5` a `3.0` (padrão `1.25`) | Fator de escala da janela quando `fullscreen=false` |
| `initial-stage` | `1` a `51` | Fase inicial (somente com `environment=development`) |
| `difficulty` | `easy`, `normal`, `hard` (ou `facil`, `dificil`, `0`, `1`, `2`) | Dificuldade inicial (somente em `development`) |
| `shield` | `on` / `off` | Inicia com escudo ativo (somente em `development`) |

> **Importante:** Em executáveis compilados (PyInstaller) e no APK Android, o arquivo `.env` é **ignorado automaticamente** para garantir modo `production`.

---

## 4. Variáveis de Ambiente Suportadas

As variáveis de ambiente sobrescrevem o `.env` quando definidas:

| Variável | Exemplo | Efeito |
| :--- | :--- | :--- |
| `DEBUG_MODE` | `1` / `true` | Ativa a tela de erro com traceback no Pygame em caso de exceção não tratada |
| `PLATFORM_GAME_ENV` | `development` | Sobrescreve `environment` |
| `PLATFORM_GAME_FULLSCREEN` | `0` / `1` | Sobrescreve modo tela cheia |
| `PLATFORM_GAME_INITIAL_STAGE` | `10` | Sobrescreve fase inicial |
| `PLATFORM_GAME_DIFFICULTY` | `hard` | Sobrescreve dificuldade |
| `PLATFORM_GAME_DEMO` | `1` | Força o modo Demo (limite de 10 fases) |
| `DISABLE_VIDEO_AUDIO` | `1` | Desativa áudio do MoviePy nos vídeos |
| `SDL_VIDEODRIVER` | `dummy` / `windib` | Driver de vídeo SDL (útil em testes headless ou troubleshooting) |
| `SDL_AUDIODRIVER` | `directsound` / `dummy` | Driver de áudio SDL |

### Exemplo rápido para testar a tela de erro (`DEBUG_MODE`)
```powershell
# Windows PowerShell
$env:DEBUG_MODE="1"
python main.py
```

```bash
# Linux / macOS
DEBUG_MODE=1 python main.py
```

---

## 5. Testes e Utilitários de Diagnóstico

### Suíte de testes unitários
```bash
pytest
# ou usando o runner do projeto
python run_tests.py
```

### Diagnóstico de Joystick / Gamepad
```bash
python debug_joystick.py
python test_joystick.py
```

### Verificação do ambiente
```bash
python test_setup.py
```
