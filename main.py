import pygame
import sys
import math
import os
import json
import traceback
from enum import Enum
import random
from pathlib import Path
import time

from internal.utils.build_config import DEBUG_MODE, is_android

# Logging simples para diagnosticar execução do executável (PyInstaller)
def _setup_runtime_logging():
    try:
        # Diretório para log: ao lado do executável quando congelado; caso contrário, cwd
        if getattr(sys, "frozen", False):
            log_dir = Path(sys.executable).parent
        else:
            log_dir = Path.cwd()
        log_file = log_dir / "runtime.log"

        class Tee:
            def __init__(self, stream, file_path):
                self.stream = stream
                self.file = open(file_path, "a", encoding="utf-8")

            def write(self, data):
                try:
                    self.stream.write(data)
                except Exception:
                    pass
                try:
                    self.file.write(data)
                    self.file.flush()
                except Exception:
                    pass

            def flush(self):
                try:
                    self.stream.flush()
                except Exception:
                    pass
                try:
                    self.file.flush()
                except Exception:
                    pass

        # Redirecionar stdout/stderr para arquivo também
        try:
            sys.stdout = Tee(sys.stdout, log_file)
        except Exception:
            pass
        try:
            sys.stderr = Tee(sys.stderr, log_file)
        except Exception:
            pass

        def excepthook(exc_type, exc_value, exc_traceback):
            try:
                print("[EXCEPTION]", exc_type.__name__, exc_value)
                import traceback
                traceback.print_tb(exc_traceback)
            except Exception:
                pass
            # Em ambiente congelado, aguardar um instante para garantir escrita
            if getattr(sys, "frozen", False):
                time.sleep(0.2)

        sys.excepthook = excepthook
        print("[BOOT] App iniciado")
        print("[BOOT] Python:", sys.executable)
        print("[BOOT] CWD:", os.getcwd())
        print("[BOOT] Frozen:", getattr(sys, "frozen", False))
    except Exception:
        pass

_setup_runtime_logging()

def _show_pygame_error_screen(error_text: str) -> None:
    """Exibe tela de erro com traceback no Pygame (ativo apenas quando DEBUG_MODE=True)."""
    try:
        if not pygame.get_init():
            pygame.init()
        if not pygame.font.get_init():
            pygame.font.init()

        screen = pygame.display.get_surface()
        if screen is None:
            flags = pygame.FULLSCREEN if is_android() else 0
            screen = pygame.display.set_mode((1200, 800), flags)

        width, height = screen.get_size()
        title_font = pygame.font.Font(None, max(28, height // 22))
        body_font = pygame.font.Font(None, max(20, height // 34))
        line_h = body_font.get_linesize() + 2

        # Quebrar linhas longas para caber na largura da tela
        max_w = max(200, width - 40)
        wrapped_lines = []
        for raw_line in error_text.splitlines() or ["Erro desconhecido"]:
            if not raw_line:
                wrapped_lines.append("")
                continue
            current = ""
            for ch in raw_line:
                test = current + ch
                if body_font.size(test)[0] <= max_w:
                    current = test
                else:
                    wrapped_lines.append(current)
                    current = ch
            if current:
                wrapped_lines.append(current)

        scroll_y = 0
        max_scroll = max(0, len(wrapped_lines) * line_h - (height - 120))
        clock = pygame.time.Clock()
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                        running = False
                    elif event.key == pygame.K_DOWN:
                        scroll_y = min(max_scroll, scroll_y + line_h * 3)
                    elif event.key == pygame.K_UP:
                        scroll_y = max(0, scroll_y - line_h * 3)
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 4:
                        scroll_y = max(0, scroll_y - line_h * 3)
                    elif event.button == 5:
                        scroll_y = min(max_scroll, scroll_y + line_h * 3)
                    elif event.pos[1] < 64:
                        running = False
                elif event.type == pygame.FINGERDOWN:
                    if event.y < 0.12:
                        running = False
                elif event.type == pygame.FINGERMOTION:
                    scroll_y = max(0, min(max_scroll, scroll_y - int(event.dy * height)))

            screen.fill((20, 10, 10))
            pygame.draw.rect(screen, (160, 25, 25), (0, 0, width, 60))
            header = title_font.render(
                "DEBUG ERROR - Toque no topo ou pressione ESC para sair",
                True,
                (255, 255, 255),
            )
            screen.blit(header, (20, 16))

            y = 74 - scroll_y
            for line in wrapped_lines:
                if y + line_h >= 62 and y < height - 10:
                    surf = body_font.render(line, True, (245, 220, 220))
                    screen.blit(surf, (20, y))
                y += line_h

            pygame.display.flip()
            clock.tick(30)
    except Exception:
        pass


def _run_game() -> None:
    # Evitar que o acelerômetro do Android seja tratado como joystick pelo SDL2
    os.environ.setdefault("SDL_ACCELEROMETER_AS_JOYSTICK", "0")
    # Garantir orientação landscape no Android
    os.environ.setdefault("SDL_ORIENTATIONS", "LandscapeLeft LandscapeRight")

    # Inicializar pygame
    pygame.init()

    # Importar constantes e engine do jogo
    from internal.engine.game import Game

    print("[BOOT] Criando Game...")
    game = Game()
    print("[BOOT] Carregando MODs...")
    game.load_mods()
    print("[BOOT] Iniciando loop do jogo...")
    game.run()


if __name__ == "__main__":
    if DEBUG_MODE:
        try:
            _run_game()
        except Exception:
            tb_text = traceback.format_exc()
            print(tb_text)
            _show_pygame_error_screen(tb_text)
    else:
        _run_game()


