# Build para Android (Buildozer e GitHub Actions)

> Voltar para o índice: [README.md](../README.md)

O projeto gera APKs Android (`arm64-v8a`) usando **Buildozer** (`python-for-android`) com bootstrap **SDL2** e Pygame puro.

---

## 1. Como o Jogo Está Adaptado para Android

- **Orientação e tela**: `orientation = landscape` e `fullscreen = 1` no `buildozer.spec`, reforçados em `internal/engine/screen.py`.
- **Arquitetura**: `android.archs = arm64-v8a`.
- **Assets**: `source.include_exts` inclui todas as extensões usadas (`py,png,jpg,jpeg,webp,mp3,wav,ogg,mp4,json,ttf,otf,ico`) com caminhos relativos via `resource_path()`. Pastas pesadas/de desenvolvimento (`tests`, `.venv`, `venv`, `.git`, `releases`, etc.) são excluídas via `source.exclude_dirs`.
- **Áudio e Vídeo**:
  - Músicas e efeitos `.mp3` tocam nativamente via `pygame.mixer` (SDL2_mixer).
  - No Android, `internal/engine/video.py` ignora `moviepy` (incompatível com `python-for-android`) e usa o modo nativo em Pygame com os frames de `imagens/intro/` e `imagens/final/` + áudio `videos/intro.mp3` e `videos/final.mp3`.
- **Controle Debug vs. Release (`DEBUG_MODE`)**:
  - Definido em `internal/utils/build_config.py` (`BUILD_DEBUG_MODE`).
  - **Debug (`BUILD_DEBUG_MODE = True`)**: envolve a execução em `main.py` com `try/except` e exibe o traceback diretamente na tela do Pygame em caso de erro.
  - **Release (`BUILD_DEBUG_MODE = False`)**: desativa completamente a tela de erro de debug.

---

## 2. Build Automático no GitHub Actions (Recomendado)

O workflow está em `.github/workflows/build-apk.yml` e é disparado manualmente (`workflow_dispatch`):

1. No GitHub, abra **Actions → Build Android APK → Run workflow**.
2. Selecione `build_type`:
   - **`debug`**: ativa `BUILD_DEBUG_MODE = True`, gera o APK de teste e publica o artefato `jumpandhit-debug-apk`.
   - **`release`**: mantém `BUILD_DEBUG_MODE = False`, compila o APK de produção, alinha com `zipalign`, assina com `apksigner`, valida a assinatura e publica o artefato `jumpandhit-release-apk`.
3. Ao finalizar, baixe o APK na seção **Artifacts** da execução.

---

## 3. Configuração de Assinatura para Build Release (Keystore + Secrets)

O modo `release` exige 4 secrets cadastrados no GitHub.

### Passo 1: Gerar o arquivo `.keystore`
Requer **JDK** instalado (`keytool` disponível no terminal).

```bash
keytool -genkeypair -v \
  -keystore release.keystore \
  -alias jumpandhit \
  -keyalg RSA \
  -keysize 2048 \
  -validity 10000
```

> **Segurança:** guarde `release.keystore` e as senhas em local seguro. **Nunca** faça commit desse arquivo no repositório.

### Passo 2: Converter o `.keystore` para Base64

- **Windows (PowerShell)** — copia direto para a área de transferência:
  ```powershell
  [Convert]::ToBase64String([IO.File]::ReadAllBytes("release.keystore")) | Set-Clipboard
  ```
- **Linux / macOS**:
  ```bash
  base64 -w 0 release.keystore
  ```

### Passo 3: Cadastrar os Secrets no GitHub
Acesse **Settings → Secrets and variables → Actions → New repository secret** e crie:

| Secret | Valor |
| :--- | :--- |
| `KEYSTORE_BASE64` | Conteúdo Base64 do arquivo `release.keystore` |
| `KEYSTORE_PASSWORD` | Senha do keystore |
| `KEY_ALIAS` | Alias escolhido na geração (ex.: `jumpandhit`) |
| `KEY_PASSWORD` | Senha da chave (pode ser igual à `KEYSTORE_PASSWORD`) |

---

## 4. Build Local em Outra Máquina (Linux ou Windows via WSL2)

> **Nota:** o Buildozer **não roda nativamente no Windows**. Em máquinas Windows, use **WSL2 com Ubuntu 22.04**.

### Pré-requisitos (Ubuntu 22.04 / WSL2)
```bash
sudo apt-get update
sudo apt-get install -y \
  git zip unzip openjdk-17-jdk python3 python3-pip python3-venv \
  autoconf libtool pkg-config zlib1g-dev libncurses5-dev \
  libncursesw5-dev libtinfo5 cmake libffi-dev libssl-dev ccache
```

### Instalar Buildozer e Cython
```bash
python3 -m venv .venv-android
source .venv-android/bin/activate
pip install --upgrade pip
pip install buildozer "cython==0.29.36" setuptools wheel packaging
```

### Compilar o APK localmente
```bash
# APK de teste (debug)
buildozer -v android debug

# APK de produção (release, não assinado)
buildozer -v android release
```

O APK será gerado na pasta `bin/`.

### Instalar e ver logs em um celular via USB (ADB)
```bash
# Instalar APK
adb install -r bin/*-debug.apk

# Ver logs Python em tempo real
adb logcat -s python:D
```
