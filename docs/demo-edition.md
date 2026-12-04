# Edição Demo (10 Fases)

> Voltar para o índice: [README.md](../README.md)

A **Versão Demo** do Jump and Hit permite jogar gratuitamente as **10 primeiras fases** com todas as mecânicas, power-ups, configurações e ranking local. Ao concluir a fase 10, o jogo exibe uma tela informando onde adquirir a versão completa (51 fases) e retorna ao menu principal.

---

## 1. Como o Modo Demo é Ativado

O módulo `internal/utils/edition.py` (`GameEdition`) ativa o modo Demo automaticamente quando:

1. O nome do executável compilado contém `"Demo"` (ex.: `JumpandHit-0.0.3-alpha.1-Demo-win64.exe`); **ou**
2. A variável de ambiente `PLATFORM_GAME_DEMO=1` está definida.

---

## 2. Como Testar Localmente (Sem Compilar)

### Windows (PowerShell)
```powershell
$env:PLATFORM_GAME_DEMO = "1"
python main.py

# Para desativar depois:
Remove-Item Env:\PLATFORM_GAME_DEMO
```

### Windows (CMD)
```cmd
set PLATFORM_GAME_DEMO=1
python main.py

rem Para desativar depois:
set PLATFORM_GAME_DEMO=
```

### Linux / macOS
```bash
export PLATFORM_GAME_DEMO=1
python main.py

# Para desativar depois:
unset PLATFORM_GAME_DEMO
```

### Atalho para testar direto na fase 10
Crie ou ajuste o `.env` na raiz do projeto:

```env
environment=development
initial-stage=10
```

E rode com `PLATFORM_GAME_DEMO=1`: ao completar a fase 10, a tela de encerramento da Demo aparecerá imediatamente.

---

## 3. Como Compilar a Versão Demo

Na raiz do projeto, com o ambiente virtual ativo:

```bash
python run_build/build_demo.py
```

O executável será gerado em `dist/JumpandHit-<versao>-Demo-<plataforma>[.exe]`.

---

## 4. Como Personalizar Limite de Fases ou Mensagem

Edite `internal/utils/edition.py`:

- `_max_demo_levels = 10` — altera a quantidade de fases jogáveis na Demo.
- `get_demo_message()` — altera o texto e os links exibidos ao completar a última fase da Demo.

> **Nota sobre saves:** o progresso da Demo não é migrado automaticamente para a versão completa.
