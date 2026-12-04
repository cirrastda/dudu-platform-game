# Sistema de MODs

> Voltar para o índice: [README.md](../README.md)

MODs são arquivos Python (`.py`) carregados automaticamente na inicialização do jogo pelo `ModLoader` (`internal/engine/mod_loader.py`).

---

## 1. Como Instalar MODs

- **Em desenvolvimento**: coloque arquivos `.py` dentro da pasta `mods/` na raiz do projeto e execute `python main.py`.
- **Na versão compilada (Desktop)**: crie uma pasta `mods/` no mesmo diretório do executável e coloque os arquivos `.py` dentro dela.

```text
JumpandHit-0.0.3-alpha.1-win64.exe
mods/
├── extra_lives.py
└── god_mode.py
```

---

## 2. Como Criar um MOD

Todo MOD precisa expor uma função `init_mod(game)`:

```python
def init_mod(game):
    """Chamado automaticamente na inicialização do jogo."""
    game.lives = min(game.lives + 10, 99)
    print(f"[MOD] Vidas ajustadas para: {game.lives}")
```

### Outros exemplos práticos

**Iniciar em uma fase específica:**
```python
def init_mod(game):
    game.current_level = 25
```

**Ativar power-ups no início:**
```python
def init_mod(game):
    game.shield_active = True
    game.player.is_invulnerable = True
    game.player.invulnerability_timer = 3000
```

**Alterar dificuldade:**
```python
def init_mod(game):
    from internal.engine.difficulty import Difficulty
    game.difficulty = Difficulty.EASY
```

---

## 3. Principais Atributos Acessíveis via `game`

| Categoria | Atributos |
| :--- | :--- |
| **Gameplay** | `game.score`, `game.lives`, `game.current_level` (`1`–`51`), `game.difficulty`, `game.state` |
| **Jogador** | `game.player.x`, `game.player.y`, `game.player.vel_x`, `game.player.vel_y`, `game.player.is_invulnerable`, `game.player.double_jump_enabled` |
| **Power-ups** | `game.shield_active`, `game.tempo_active`, `game.super_shot_active`, `game.invincibility_active` |
| **Fase** | `game.platforms`, `game.powerups`, `game.extra_lives`, `game.enemies` |

---

## 4. Segurança e Boas Práticas

- MODs executam código Python arbitrário sem sandbox: **use apenas MODs de fontes confiáveis**.
- Os arquivos são carregados em ordem alfabética.
- Se um MOD lançar exceção, o erro é registrado no console/log e o jogo continua normalmente.
