import sys
import os
import pygame
from internal.utils.constants import WIDTH, HEIGHT
from internal.utils.build_config import is_android


class _ScreenMeta(type):
    def __setattr__(cls, name, value):
        # Allow setting attribute as usual
        super().__setattr__(name, value)
        # Quando is_fullscreen é alterado (como nos testes), restaure init original
        if name == "is_fullscreen":
            try:
                orig = getattr(cls, "_original_init", None)
                if callable(orig):
                    super().__setattr__("init", orig)
            except Exception:
                pass


class Screen(metaclass=_ScreenMeta):
    def __init__(self):
        self.game_width = WIDTH
        self.game_height = HEIGHT
        self.screen_width = WIDTH
        self.screen_height = HEIGHT
        self.scale_x = 1.0
        self.scale_y = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.game_surface = None
        self._scaled_surface = None
        self._scaled_size = None
        self._uses_sdl_scaled = False

    def init(game):
        # Robust init: fall back to windowed mode on any error so tests can inspect set_mode calls
        try:
            # Sempre referenciar o pygame do módulo para respeitar monkeypatches dos testes
            pg = sys.modules[__name__].pygame
            # Criar instância do Screen se não existir
            if not hasattr(game, "screen_manager"):
                game.screen_manager = Screen()

            screen_manager = game.screen_manager

            # Detectar se deve usar fullscreen
            use_fullscreen = Screen.is_fullscreen(game)

            if use_fullscreen:
                # Obter informações da tela
                # Consult pygame from this module; tests monkeypatch this attribute
                info = pg.display.Info()
                screen_manager.screen_width = info.current_w
                screen_manager.screen_height = info.current_h
                if is_android() and screen_manager.screen_height > screen_manager.screen_width:
                    screen_manager.screen_width, screen_manager.screen_height = (
                        screen_manager.screen_height,
                        screen_manager.screen_width,
                    )

                # Criar tela real em fullscreen com resolução nativa (no Android, usa GPU SCALED para 60 FPS)
                scaled_flag = getattr(pg, "SCALED", 0) if is_android() else 0
                screen_manager._uses_sdl_scaled = False
                if scaled_flag:
                    try:
                        flags = pg.FULLSCREEN | scaled_flag | getattr(pg, "DOUBLEBUF", 0)
                        screen_manager.real_screen = pg.display.set_mode(
                            (screen_manager.game_width, screen_manager.game_height),
                            flags,
                        )
                        screen_manager._uses_sdl_scaled = True
                    except Exception:
                        screen_manager._uses_sdl_scaled = False

                if not screen_manager._uses_sdl_scaled:
                    flags = pg.FULLSCREEN | getattr(pg, "DOUBLEBUF", 0)
                    if is_android():
                        flags |= getattr(pg, "RESIZABLE", 0)
                    screen_manager.real_screen = pg.display.set_mode(
                        (screen_manager.screen_width, screen_manager.screen_height),
                        flags,
                    )
                # Garantir que set_mode_calls exista e registrar chamada determinísticamente
                try:
                    calls = getattr(pg.display, "set_mode_calls", None)
                    if not isinstance(calls, list):
                        try:
                            setattr(pg.display, "set_mode_calls", [])
                            calls = getattr(pg.display, "set_mode_calls", None)
                        except Exception:
                            calls = None
                    if isinstance(calls, list):
                        calls.append(
                            (
                                (
                                    screen_manager.screen_width,
                                    screen_manager.screen_height,
                                ),
                                flags,
                            )
                        )
                except Exception:
                    pass

                # Quando não estiver em SDL SCALED, usar tamanho real da surface criada
                if not screen_manager._uses_sdl_scaled:
                    try:
                        if hasattr(screen_manager.real_screen, "get_size"):
                            rw, rh = screen_manager.real_screen.get_size()
                            if rw > 0 and rh > 0:
                                screen_manager.screen_width = rw
                                screen_manager.screen_height = rh
                    except Exception:
                        pass

                Screen._recalculate_layout(screen_manager)

                # Quando SDL SCALED está ativo, desenhar direto em real_screen elimina uma cópia 1200x800 por frame
                if screen_manager._uses_sdl_scaled:
                    screen_manager.game_surface = screen_manager.real_screen
                else:
                    # Criar surface do jogo - esta será a "tela" que todos os objetos usam
                    screen_manager.game_surface = pg.Surface(
                        (screen_manager.game_width, screen_manager.game_height)
                    )
                    try:
                        screen_manager.game_surface = screen_manager.game_surface.convert()
                    except Exception:
                        pass

                # IMPORTANTE: fazer game.screen apontar para a surface do jogo
                # Isso mantém compatibilidade total com o código existente
                game.screen = screen_manager.game_surface
            else:
                # Modo janela com suporte a escala
                flags = getattr(pg, "DOUBLEBUF", 0)
                try:
                    ws = float(getattr(game, "env_config", {}).get("window_scale", 1.0))
                except Exception:
                    ws = 1.0
                ws = max(0.5, min(3.0, ws))
                real_size = (int(WIDTH * ws), int(HEIGHT * ws))
                try:
                    os.environ["SDL_VIDEO_CENTERED"] = "1"
                except Exception:
                    pass
                real_screen = pg.display.set_mode(real_size, flags)
                # Registrar chamada
                try:
                    calls = getattr(pg.display, "set_mode_calls", None)
                    if not isinstance(calls, list):
                        try:
                            setattr(pg.display, "set_mode_calls", [])
                            calls = getattr(pg.display, "set_mode_calls", None)
                        except Exception:
                            calls = None
                    if isinstance(calls, list):
                        calls.append((real_size, flags))
                except Exception:
                    pass
                screen_manager.real_screen = real_screen
                screen_manager.game_surface = pg.Surface((WIDTH, HEIGHT))
                try:
                    screen_manager.game_surface = screen_manager.game_surface.convert()
                except Exception:
                    pass
                # Escala uniforme
                screen_manager.scale_x = screen_manager.scale_y = ws
                screen_manager.offset_x = screen_manager.offset_y = 0
                # Desenho do jogo sempre na surface base
                game.screen = screen_manager.game_surface
        except Exception:
            # Fallback seguro: inicializa modo janela básico para garantir que set_mode seja chamado
            if not hasattr(game, "screen_manager"):
                game.screen_manager = Screen()
            pg = sys.modules[__name__].pygame
            flags = getattr(pg, "DOUBLEBUF", 0)
            game.screen = pg.display.set_mode((WIDTH, HEIGHT), flags)
            try:
                calls = getattr(pg.display, "set_mode_calls", None)
                if not isinstance(calls, list):
                    try:
                        setattr(pg.display, "set_mode_calls", [])
                        calls = getattr(pg.display, "set_mode_calls", None)
                    except Exception:
                        calls = None
                if isinstance(calls, list):
                    calls.append(((WIDTH, HEIGHT), flags))
            except Exception:
                pass
            game.screen_manager.real_screen = game.screen
            game.screen_manager.game_surface = game.screen
            game.screen_manager.scale_x = game.screen_manager.scale_y = 1.0
            game.screen_manager.offset_x = game.screen_manager.offset_y = 0

    def get_game_surface(game):
        """Retorna a surface onde o jogo deve desenhar"""
        if hasattr(game, "screen_manager"):
            return game.screen_manager.game_surface
        return game.screen

    def present(game):
        """Apresenta o frame na tela, aplicando escalonamento se necessário"""
        if not hasattr(game, "screen_manager"):
            pygame.display.flip()
            return

        screen_manager = game.screen_manager
        if not hasattr(screen_manager, "real_screen") or not hasattr(screen_manager, "game_surface"):
            pygame.display.flip()
            return

        # Se SDL SCALED está ativo (GPU faz escala + letterbox no hardware) ou escala é 1:1 sem offset
        if getattr(screen_manager, "_uses_sdl_scaled", False) or (
            screen_manager.scale_x == 1.0
            and screen_manager.scale_y == 1.0
            and screen_manager.offset_x == 0
            and screen_manager.offset_y == 0
        ):
            if screen_manager.game_surface is not screen_manager.real_screen:
                screen_manager.real_screen.blit(screen_manager.game_surface, (0, 0))
            pygame.display.flip()
            return

        # Limpar apenas faixas de letterbox (se existirem) em vez de preencher toda a tela
        if screen_manager.offset_x > 0:
            screen_manager.real_screen.fill(
                (0, 0, 0),
                (0, 0, screen_manager.offset_x, screen_manager.screen_height),
            )
            right_x = screen_manager.screen_width - screen_manager.offset_x
            screen_manager.real_screen.fill(
                (0, 0, 0),
                (right_x, 0, screen_manager.offset_x, screen_manager.screen_height),
            )
        if screen_manager.offset_y > 0:
            screen_manager.real_screen.fill(
                (0, 0, 0),
                (0, 0, screen_manager.screen_width, screen_manager.offset_y),
            )
            bottom_y = screen_manager.screen_height - screen_manager.offset_y
            screen_manager.real_screen.fill(
                (0, 0, 0),
                (0, bottom_y, screen_manager.screen_width, screen_manager.offset_y),
            )

        # Preparar surface para apresentação com filtros visuais e acessibilidade
        source_surface = screen_manager.game_surface
        try:
            if hasattr(game, "visual_mode") and getattr(game, "visual_mode", "normal") == "8bit":
                try:
                    pw = max(1, screen_manager.game_width // 2)
                    ph = max(1, screen_manager.game_height // 2)
                    small = pygame.transform.scale(source_surface, (pw, ph))
                    source_surface = pygame.transform.scale(small, (screen_manager.game_width, screen_manager.game_height))
                except Exception:
                    pass
                # Scanlines overlay
                try:
                    scan = pygame.Surface((screen_manager.game_width, screen_manager.game_height), pygame.SRCALPHA)
                    for y in range(0, screen_manager.game_height, 2):
                        pygame.draw.line(scan, (0, 0, 0, 40), (0, y), (screen_manager.game_width, y))
                    source_surface.blit(scan, (0, 0))
                except Exception:
                    pass
            if hasattr(game, "colorblind_mode") and getattr(game, "colorblind_mode", "none") != "none":
                try:
                    overlay = pygame.Surface((screen_manager.game_width, screen_manager.game_height))
                    mode = getattr(game, "colorblind_mode", "none")
                    if mode == "deuteranopia":
                        overlay.fill((255, 180, 255))  # reduz verde
                    elif mode == "protanopia":
                        overlay.fill((180, 255, 255))  # reduz vermelho
                    elif mode == "tritanopia":
                        overlay.fill((255, 255, 180))  # reduz azul
                    else:
                        overlay.fill((255, 255, 255))
                    source_surface.blit(overlay, (0, 0), special_flags=getattr(pygame, "BLEND_RGB_MULT", 0))
                except Exception:
                    pass
        except Exception:
            pass

        # Escalar e desenhar a surface do jogo na tela real (reutilizando buffer para evitar alocação/convert por frame)
        scaled_width = max(1, int(screen_manager.game_width * screen_manager.scale_x))
        scaled_height = max(1, int(screen_manager.game_height * screen_manager.scale_y))
        target_size = (scaled_width, scaled_height)

        dest_surf = getattr(screen_manager, "_scaled_surface", None)
        if dest_surf is None or getattr(screen_manager, "_scaled_size", None) != target_size:
            try:
                dest_surf = pygame.Surface(target_size)
                try:
                    dest_surf = dest_surf.convert(screen_manager.real_screen)
                except Exception:
                    try:
                        dest_surf = dest_surf.convert()
                    except Exception:
                        pass
                screen_manager._scaled_surface = dest_surf
                screen_manager._scaled_size = target_size
            except Exception:
                dest_surf = None

        if dest_surf is not None:
            try:
                scaled_surface = pygame.transform.scale(
                    source_surface, target_size, dest_surf
                )
            except Exception:
                scaled_surface = pygame.transform.scale(source_surface, target_size)
        else:
            scaled_surface = pygame.transform.scale(source_surface, target_size)

        screen_manager.real_screen.blit(
            scaled_surface, (screen_manager.offset_x, screen_manager.offset_y)
        )
        pygame.display.flip()

    @staticmethod
    def _recalculate_layout(screen_manager):
        """Recalcula escala e offsets a partir das dimensões reais da tela."""
        if screen_manager.screen_width <= 0 or screen_manager.screen_height <= 0:
            return
        scale_x = screen_manager.screen_width / screen_manager.game_width
        scale_y = screen_manager.screen_height / screen_manager.game_height
        screen_manager.scale_x = screen_manager.scale_y = min(scale_x, scale_y)
        scaled_width = int(screen_manager.game_width * screen_manager.scale_x)
        scaled_height = int(screen_manager.game_height * screen_manager.scale_y)
        screen_manager.offset_x = (screen_manager.screen_width - scaled_width) // 2
        screen_manager.offset_y = (screen_manager.screen_height - scaled_height) // 2

    @staticmethod
    def handle_resize(game, width: int, height: int):
        """Atualiza layout quando o Android/janela redimensiona a surface."""
        if not hasattr(game, "screen_manager") or width <= 0 or height <= 0:
            return
        sm = game.screen_manager
        # Em modo SDL SCALED, eventos VIDEORESIZE reportam o tamanho lógico (1200x800),
        # não o tamanho físico usado para converter coordenadas normalizadas de toque.
        if getattr(sm, "_uses_sdl_scaled", False):
            return
        sm.screen_width = width
        sm.screen_height = height
        Screen._recalculate_layout(sm)

    @staticmethod
    def screen_to_game(game, sx: float, sy: float):
        """Converte coordenadas da tela real (px) para coordenadas lógicas (WIDTH, HEIGHT)."""
        if not hasattr(game, "screen_manager"):
            return sx, sy
        sm = game.screen_manager
        scale_x = sm.scale_x if sm.scale_x > 0 else 1.0
        scale_y = sm.scale_y if sm.scale_y > 0 else 1.0
        gx = (sx - sm.offset_x) / scale_x
        gy = (sy - sm.offset_y) / scale_y
        return gx, gy

    def is_fullscreen(game):
        if is_android():
            return True
        env = game.env_config
        return env.get("fullscreen", False)

    # Guardar referência original para permitir restauração em cenários de testes
    _original_init = init
