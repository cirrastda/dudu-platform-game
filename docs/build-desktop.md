# Build e Distribuição — Desktop (Windows, Linux e macOS)

> Voltar para o índice: [README.md](../README.md)

O jogo pode ser empacotado em um **executável único (`onefile`)** via **PyInstaller**, contendo o interpretador Python, bibliotecas e todos os assets (`imagens/`, `musicas/`, `sounds/`, `videos/`).

---

## 1. Pré-requisitos na Máquina de Build

> **Regra do PyInstaller:** o executável precisa ser compilado no **mesmo sistema operacional** de destino (compile no Windows para gerar `.exe`, no Linux para gerar binário Linux e no macOS para gerar binário macOS).

1. **Python 3.8 a 3.13** instalado e no `PATH`.
2. **Ambiente virtual ativo** com as dependências de `requirements.txt` instaladas:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```
3. **Dependências extras por SO**:
   - **Windows**: nenhuma dependência extra obrigatória.
   - **Linux (Ubuntu/Debian)**:
     ```bash
     sudo apt-get update
     sudo apt-get install -y python3-dev libsdl2-dev libsdl2-image-dev libsdl2-mixer-dev libsdl2-ttf-dev ffmpeg
     ```
   - **macOS**:
     ```bash
     brew install sdl2 sdl2_image sdl2_mixer sdl2_ttf ffmpeg
     ```

---

## 2. Como Compilar

Execute sempre a partir da **raiz do projeto**.

### Versão Completa (51 fases)
```bash
python run_build/build.py
```

Saída gerada em `dist/`:
- **Windows**: `dist/JumpandHit-<versao>-win64.exe`
- **Linux**: `dist/JumpandHit-<versao>-linux64`
- **macOS**: `dist/JumpandHit-<versao>-macos`

### Versão Demo (10 fases)
```bash
python run_build/build_demo.py
```

Saída gerada em `dist/`:
- `dist/JumpandHit-<versao>-Demo-<plataforma>[.exe]`

Para detalhes sobre o modo Demo, consulte [docs/demo-edition.md](demo-edition.md).

### Build simplificado alternativo (Windows)
```bash
python build_simple.py
```
Gera `dist/JumpandHit.exe` usando `bootstrap.py` e PyInstaller `--onefile`.

---

## 3. Opções Úteis do `run_build/build.py`

```bash
# Verificar dependências antes de compilar
python run_build/build.py --check

# Instalar dependências automaticamente
python run_build/build.py --install

# Limpar pastas temporárias de build anteriores
python run_build/build.py --clean

# Ver todas as opções
python run_build/build.py --help
```

---

## 4. Características do Executável Gerado

- **Arquivo único**: não exige Python nem bibliotecas instaladas na máquina do usuário final.
- **Modo produção forçado**: ignora `.env` local e usa configurações padrão de produção.
- **Tamanho aproximado**: ~295 MB (inclui Python, Pygame, MoviePy, FFmpeg, NumPy e todos os assets).
- **Logs de diagnóstico**: cria `runtime.log` ao lado do executável para rastrear problemas de inicialização.
- **Suporte a MODs**: o usuário pode criar uma pasta `mods/` ao lado do executável e colocar arquivos `.py` (veja [docs/mods.md](mods.md)).

### Compactação opcional para distribuição
```powershell
# Windows (ZIP)
Compress-Archive -Path dist\JumpandHit-*.exe -DestinationPath JumpandHit-win64.zip
```

```bash
# Linux / macOS
chmod +x dist/JumpandHit-*-linux64
tar -czf JumpandHit-linux64.tar.gz -C dist JumpandHit-*-linux64
```

---

## 5. Requisitos Mínimos para o Usuário Final

- **SO**: Windows 10+ (x64), Linux com X11/Wayland (x64) ou macOS 10.14+ (x64/ARM64).
- **RAM**: 512 MB mínimo (1 GB recomendado).
- **Disco**: 350 MB livres.
- **Resolução mínima**: `800x600`.

---

## 6. Troubleshooting

| Problema | Como resolver |
| :--- | :--- |
| Executável não abre | Verifique o arquivo `runtime.log` gerado ao lado do executável e procure por `[EXCEPTION]` ou `[BOOT]`. |
| `PyInstaller not found` | Ative a `.venv` e rode `pip install -r requirements.txt` ou `python run_build/build.py --install`. |
| Assets não encontrados | Execute o comando de build sempre a partir da **raiz do repositório**. |
| Falha de vídeo no Windows | Teste definir `set SDL_VIDEODRIVER=windib` antes de rodar o `.exe`. |
| Sem áudio no Windows | Teste definir `set SDL_AUDIODRIVER=directsound` antes de rodar o `.exe`. |
