import types
import pygame

import internal.utils.build_config as build_config
from internal.engine.game import Game
from internal.engine.joystick import Joystick
from internal.engine.screen import Screen
from internal.engine.state import GameState
from internal.engine.touch_controls import TouchControls
import internal.engine.video as video_mod
from internal.resources.platform import Platform
from internal.resources.player import Player
from internal.utils.constants import HEIGHT, WIDTH


def test_build_config_android_and_debug_flag(monkeypatch):
    monkeypatch.delenv("ANDROID_ARGUMENT", raising=False)
    monkeypatch.delenv("ANDROID_PRIVATE", raising=False)
    monkeypatch.delenv("P4A_BOOTSTRAP", raising=False)
    assert build_config.is_android() is False

    monkeypatch.setenv("ANDROID_ARGUMENT", "/data/app")
    assert build_config.is_android() is True

    monkeypatch.delenv("DEBUG_MODE", raising=False)
    monkeypatch.setattr(build_config, "BUILD_DEBUG_MODE", False)
    assert build_config.is_debug_mode() is False

    monkeypatch.setenv("DEBUG_MODE", "1")
    assert build_config.is_debug_mode() is True


def test_joystick_ignores_android_accelerometer_sensor(monkeypatch):
    class FakeJoy:
        def __init__(self, idx):
            self.idx = idx
            self.quit_called = False

        def init(self):
            pass

        def get_name(self):
            return "Android Accelerometer" if self.idx == 0 else "Xbox Wireless Controller"

        def quit(self):
            self.quit_called = True

    monkeypatch.setattr(pygame.joystick, "init", lambda: None)
    monkeypatch.setattr(pygame.joystick, "get_count", lambda: 1)
    monkeypatch.setattr(pygame.joystick, "Joystick", lambda idx: FakeJoy(idx))

    host = types.SimpleNamespace()
    assert Joystick.init(host) is None
    assert host.joystick_connected is False

    # Quando há um controle real no índice 1, deve ignorar o índice 0 e conectar o 1
    monkeypatch.setattr(pygame.joystick, "get_count", lambda: 2)
    joy = Joystick.init(host)
    assert joy is not None
    assert host.joystick_connected is True
    assert host.joystick_name == "Xbox Wireless Controller"


def test_screen_android_resize_and_screen_to_game():
    game = types.SimpleNamespace()
    sm = Screen()
    sm.screen_width = 1920
    sm.screen_height = 1080
    game.screen_manager = sm

    Screen.handle_resize(game, 2400, 1080)
    assert sm.scale_x == sm.scale_y
    assert int(sm.game_height * sm.scale_y) <= 1080
    assert sm.offset_x > 0
    assert sm.offset_y == 0

    # Centro da tela real deve mapear para o centro lógico (WIDTH/2, HEIGHT/2)
    gx, gy = Screen.screen_to_game(game, 1200, 540)
    assert abs(gx - WIDTH / 2) < 1.5
    assert abs(gy - HEIGHT / 2) < 1.5


def test_video_player_android_dialog_completion_and_skip(monkeypatch, tmp_path):
    fake_mp4 = tmp_path / "opening.mp4"
    fake_mp4.write_bytes(b"fake-mp4")

    state_log = {"shown": False, "dismissed": False, "started": False, "video_path": None}
    captured = {}

    class FakeViewGroupLayoutParams:
        MATCH_PARENT = -1

        def __init__(self, w, h):
            self.w = w
            self.h = h

    class FakeLayoutParams(FakeViewGroupLayoutParams):
        def addRule(self, *_a):
            pass

    class FakeRelativeLayout:
        CENTER_IN_PARENT = 13
        TRUE = -1

        def __init__(self, _act):
            self.views = []

        def setBackgroundColor(self, _c):
            pass

        def setOnTouchListener(self, listener):
            captured["layout_touch"] = listener

        def addView(self, v):
            self.views.append(v)

    class FakeVideoView:
        def __init__(self, _act):
            pass

        def setLayoutParams(self, _p):
            pass

        def setOnCompletionListener(self, listener):
            captured["on_completion"] = listener

        def setOnErrorListener(self, listener):
            captured["on_error"] = listener

        def setOnTouchListener(self, listener):
            captured["video_touch"] = listener

        def setVideoPath(self, path):
            state_log["video_path"] = path

        def start(self):
            state_log["started"] = True

        def stopPlayback(self):
            pass

        def setVisibility(self, _v):
            pass

    class FakeDialog:
        def __init__(self, _act, _theme):
            self.showing = False

        def setCancelable(self, _flag):
            pass

        def setOnCancelListener(self, listener):
            captured["on_cancel"] = listener

        def setContentView(self, _view):
            pass

        def show(self):
            self.showing = True
            state_log["shown"] = True

        def isShowing(self):
            return self.showing

        def dismiss(self):
            self.showing = False
            state_log["dismissed"] = True

    class FakeActivity:
        def runOnUiThread(self, runnable):
            runnable.run()

    class FakePythonActivity:
        mActivity = FakeActivity()

    class FakePythonJavaClass:
        pass

    def fake_autoclass(name):
        mapping = {
            "org.kivy.android.PythonActivity": FakePythonActivity,
            "android.app.Dialog": FakeDialog,
            "android.R$style": types.SimpleNamespace(Theme_Black_NoTitleBar_Fullscreen=1),
            "android.widget.RelativeLayout": FakeRelativeLayout,
            "android.widget.RelativeLayout$LayoutParams": FakeLayoutParams,
            "android.widget.VideoView": FakeVideoView,
            "android.graphics.Color": types.SimpleNamespace(BLACK=0),
            "android.view.View": types.SimpleNamespace(GONE=8),
            "android.view.ViewGroup$LayoutParams": FakeViewGroupLayoutParams,
        }
        return mapping[name]

    monkeypatch.setattr(video_mod, "is_android", lambda: True)
    monkeypatch.setattr(video_mod, "ANDROID_VIDEO_AVAILABLE", True)
    monkeypatch.setattr(video_mod, "autoclass", fake_autoclass, raising=False)
    monkeypatch.setattr(video_mod, "PythonJavaClass", FakePythonJavaClass, raising=False)
    monkeypatch.setattr(video_mod, "java_method", lambda _sig: (lambda fn: fn), raising=False)
    monkeypatch.setattr(video_mod, "resource_path", lambda _p: str(fake_mp4))

    vp = video_mod.VideoPlayer()
    assert vp.load_video("videos/opening.mp4") is True
    assert vp.android_mode is True

    vp.start_playback()
    assert state_log["shown"] is True
    assert state_log["started"] is True
    assert state_log["video_path"] == str(fake_mp4)
    assert vp.is_finished() is False

    # Simular fim natural do vídeo (OnCompletion)
    captured["on_completion"].onCompletion(None)
    assert vp.is_finished() is True
    assert state_log["dismissed"] is True

    # Simular toque para pular vídeo
    state_log["dismissed"] = False
    vp2 = video_mod.VideoPlayer()
    assert vp2.load_video("videos/opening.mp4") is True
    vp2.start_playback()
    captured["video_touch"].onTouch(None, types.SimpleNamespace(getAction=lambda: 0))
    assert vp2.is_finished() is True
    assert state_log["dismissed"] is True


def test_full_android_lifecycle_touch_flow(monkeypatch):
    monkeypatch.setenv("ANDROID_ARGUMENT", "/data/app")
    monkeypatch.setattr(
        Screen,
        "init",
        lambda game: (
            setattr(game, "screen", pygame.Surface((WIDTH, HEIGHT))),
            setattr(game, "screen_manager", Screen()),
        ),
    )

    g = Game()
    g.music.play_menu_music = lambda *_a, **_k: None
    g.music.play_level_music = lambda *_a, **_k: None
    g.music.play_music = lambda *_a, **_k: None

    # Garantir TouchControls ativo no modo Android
    assert g.touch_controls.enabled is True

    # 1. SPLASH -> TITLE_SCREEN
    g.state = GameState.SPLASH
    g.splash_timer = g.splash_duration
    g.update()
    assert g.state == GameState.TITLE_SCREEN

    # 2. Toque na TITLE_SCREEN -> OPENING_VIDEO (usando fallback determinístico)
    monkeypatch.setattr(g.video_player, "load_video", lambda _p: g.video_player.load_fallback_video())
    tap_center = pygame.event.Event(pygame.FINGERDOWN, {"finger_id": 1, "x": 0.5, "y": 0.5})
    monkeypatch.setattr(pygame.event, "get", lambda: [tap_center])
    assert g.handle_events() is True
    assert g.state == GameState.OPENING_VIDEO

    # 3. Ao terminar o vídeo, deve ir para MAIN_MENU
    g.video_player.finished = True
    g.video_player.is_playing = False
    g.update()
    assert g.state == GameState.MAIN_MENU

    # 4. Toque em "Novo Jogo" no MAIN_MENU -> SELECT_DIFFICULTY (ou CONFIRM_NEW_GAME)
    novo_idx = g.menu_options.index("Novo Jogo")
    novo_y_norm = (300 + novo_idx * 60) / float(HEIGHT)
    tap_menu = pygame.event.Event(pygame.FINGERDOWN, {"finger_id": 2, "x": 0.5, "y": novo_y_norm})
    monkeypatch.setattr(pygame.event, "get", lambda: [tap_menu])
    g.handle_events()
    if g.state == GameState.CONFIRM_NEW_GAME:
        tap_confirm = pygame.event.Event(pygame.FINGERDOWN, {"finger_id": 3, "x": 0.25, "y": 0.5})
        monkeypatch.setattr(pygame.event, "get", lambda: [tap_confirm])
        g.handle_events()
    assert g.state == GameState.SELECT_DIFFICULTY

    # 5. Toque em "Normal" -> PLAYING
    norm_idx = 1
    diff_y_norm = (280 + norm_idx * 60) / float(HEIGHT)
    tap_diff = pygame.event.Event(pygame.FINGERDOWN, {"finger_id": 4, "x": 0.5, "y": diff_y_norm})
    monkeypatch.setattr(pygame.event, "get", lambda: [tap_diff])
    g.handle_events()
    assert g.state == GameState.PLAYING

    # 6. Idle estável em cima de plataforma sem entrada touch
    plat = Platform(0, 500, 400, 20)
    p = Player(100, 500 - 95)
    for _ in range(10):
        p.update([plat], game=g)
    assert p.on_ground is True
    assert p.current_animation == "idle"

    # 7. Multi-touch com joystick analógico flutuante (lado esquerdo) + Pulo (lado direito)
    tc = TouchControls()
    g.touch_controls = tc
    jump_btn = tc.buttons["jump"]
    pause_btn = tc.buttons["pause"]

    # Tocar em qualquer ponto da metade esquerda cria o analógico ali; arrastar para a direita move
    ev_stick_down = pygame.event.Event(
        pygame.FINGERDOWN,
        {"finger_id": 10, "x": 0.20, "y": 0.72},
    )
    ev_stick_right = pygame.event.Event(
        pygame.FINGERMOTION,
        {"finger_id": 10, "x": 0.26, "y": 0.72},
    )
    ev_jump = pygame.event.Event(
        pygame.FINGERDOWN,
        {"finger_id": 11, "x": jump_btn.centerx / WIDTH, "y": jump_btn.centery / HEIGHT},
    )
    monkeypatch.setattr(pygame.event, "get", lambda: [ev_stick_down, ev_stick_right, ev_jump])
    g.handle_events()
    state = tc.get_state()
    assert state["right"] is True
    assert state["jump"] is True

    p.update([plat], game=g)
    assert p.vel_x > 0
    assert p.vel_y < 0

    # Arrastar analógico para baixo ativa agachar e para a esquerda move à esquerda
    ev_stick_left_crouch = pygame.event.Event(
        pygame.FINGERMOTION,
        {"finger_id": 10, "x": 0.14, "y": 0.80},
    )
    monkeypatch.setattr(pygame.event, "get", lambda: [ev_stick_left_crouch])
    g.handle_events()
    state2 = tc.get_state()
    assert state2["left"] is True
    assert state2["crouch"] is True

    # Soltar o dedo do analógico retorna para neutro
    ev_stick_up = pygame.event.Event(pygame.FINGERUP, {"finger_id": 10, "x": 0.14, "y": 0.80})
    monkeypatch.setattr(pygame.event, "get", lambda: [ev_stick_up])
    g.handle_events()
    assert tc.get_state()["left"] is False

    # 8. Toque no botão de pausa -> PAUSED
    ev_pause = pygame.event.Event(
        pygame.FINGERDOWN,
        {"finger_id": 12, "x": pause_btn.centerx / WIDTH, "y": pause_btn.centery / HEIGHT},
    )
    monkeypatch.setattr(pygame.event, "get", lambda: [ev_pause])
    g.handle_events()
    assert g.state == GameState.PAUSED

    # 9. Desenhar MAIN_MENU e CONFIRM_EXIT_TO_MENU no Android (botões touch) e testar toque em Voltar / Sair
    g.state = GameState.MAIN_MENU
    g.draw()
    g.state = GameState.CONFIRM_EXIT_TO_MENU
    g.draw()

    box_bottom = HEIGHT // 2 + 120
    btn_back = pygame.Rect(WIDTH // 2 + 25, box_bottom - 58, 165, 42)
    btn_exit = pygame.Rect(WIDTH // 2 - 190, box_bottom - 58, 165, 42)

    ev_back = pygame.event.Event(
        pygame.FINGERDOWN,
        {"finger_id": 13, "x": btn_back.centerx / WIDTH, "y": btn_back.centery / HEIGHT},
    )
    monkeypatch.setattr(pygame.event, "get", lambda: [ev_back])
    g.handle_events()
    assert g.state == GameState.PAUSED

    g.state = GameState.CONFIRM_EXIT_TO_MENU
    ev_exit = pygame.event.Event(
        pygame.FINGERDOWN,
        {"finger_id": 14, "x": btn_exit.centerx / WIDTH, "y": btn_exit.centery / HEIGHT},
    )
    monkeypatch.setattr(pygame.event, "get", lambda: [ev_exit])
    g.handle_events()
    assert g.state == GameState.MAIN_MENU

    # 10. SELECT_DIFFICULTY no Android: desenha botões e botão Voltar funcional
    g.state = GameState.SELECT_DIFFICULTY
    g.draw()
    back_diff = pygame.Rect(WIDTH // 2 - 110, HEIGHT - 95, 220, 44)
    ev_diff_back = pygame.event.Event(
        pygame.FINGERDOWN,
        {"finger_id": 15, "x": back_diff.centerx / WIDTH, "y": back_diff.centery / HEIGHT},
    )
    monkeypatch.setattr(pygame.event, "get", lambda: [ev_diff_back])
    g.handle_events()
    assert g.state == GameState.MAIN_MENU

    # 11. ENTER_NAME no Android: ativa teclado virtual, recebe TEXTINPUT e confirma por toque
    kb_calls = {"start": 0, "stop": 0}
    monkeypatch.setattr(pygame.key, "start_text_input", lambda: kb_calls.__setitem__("start", kb_calls["start"] + 1))
    monkeypatch.setattr(pygame.key, "stop_text_input", lambda: kb_calls.__setitem__("stop", kb_calls["stop"] + 1))

    g.state = GameState.ENTER_NAME
    g.player_name = ""
    g.score = 999999
    g.draw()
    ev_text = pygame.event.Event(pygame.TEXTINPUT, {"text": "Dudu"})
    monkeypatch.setattr(pygame.event, "get", lambda: [ev_text])
    g.handle_events()
    assert kb_calls["start"] >= 1
    assert g.player_name == "Dudu"

    confirm_btn = pygame.Rect(WIDTH // 2 - 110, HEIGHT // 2 + 64, 220, 44)
    ev_confirm_name = pygame.event.Event(
        pygame.FINGERDOWN,
        {"finger_id": 16, "x": confirm_btn.centerx / WIDTH, "y": confirm_btn.centery / HEIGHT},
    )
    monkeypatch.setattr(pygame.event, "get", lambda: [ev_confirm_name])
    g.handle_events()
    assert g.state == GameState.SHOW_RANKING
    # Próximo handle_events fora de ENTER_NAME deve encerrar o teclado virtual
    monkeypatch.setattr(pygame.event, "get", lambda: [])
    g.handle_events()
    assert kb_calls["stop"] >= 1

    # 12. PAUSED e telas de OPTIONS no Android: renderizam botões touch e Voltar funciona
    for st in (
        GameState.PAUSED,
        GameState.OPTIONS_MENU,
        GameState.OPTIONS_AUDIO,
        GameState.OPTIONS_VIDEO,
        GameState.OPTIONS_ACCESSIBILITY,
        GameState.OPTIONS_CONTROLS,
    ):
        g.state = st
        g.draw()

    g.state = GameState.OPTIONS_MENU
    ev_voltar = pygame.event.Event(
        pygame.FINGERDOWN,
        {"finger_id": 17, "x": 0.5, "y": (260 + 4 * 50) / float(HEIGHT)},
    )
    monkeypatch.setattr(pygame.event, "get", lambda: [ev_voltar])
    g.handle_events()
    assert g.state == GameState.MAIN_MENU


def test_screen_present_reuses_scaled_buffer_and_touch_cache(monkeypatch):
    # Testar Screen.present() no desktop (is_android=False) com letterbox e escala != 1.0
    monkeypatch.delenv("ANDROID_ARGUMENT", raising=False)
    monkeypatch.delenv("ANDROID_PRIVATE", raising=False)
    monkeypatch.delenv("P4A_BOOTSTRAP", raising=False)

    sm = Screen()
    sm.real_screen = pygame.Surface((1600, 900))
    sm.game_surface = pygame.Surface((WIDTH, HEIGHT))
    sm.screen_width = 1600
    sm.screen_height = 900
    Screen._recalculate_layout(sm)
    game = types.SimpleNamespace(screen_manager=sm, visual_mode="normal", colorblind_mode="none")

    Screen.present(game)
    first_buf = sm._scaled_surface
    assert first_buf is not None

    Screen.present(game)
    assert sm._scaled_surface is first_buf

    # Desktop: TouchControls desativado não desenha nem constrói cache
    tc_desktop = TouchControls()
    assert tc_desktop.enabled is False
    tc_desktop.draw(sm.game_surface)
    assert tc_desktop._cached_buttons == {}

    # Mobile/habilitado: pré-renderiza botões circulares (4 botões x 2 estados = 8) + analógico e reutiliza
    monkeypatch.setenv("ENABLE_TOUCH_CONTROLS", "1")
    tc_mobile = TouchControls()
    assert tc_mobile.enabled is True
    tc_mobile.draw(sm.game_surface)
    assert len(tc_mobile._cached_buttons) == 8
    assert tc_mobile._stick_base_active is not None
    cached_ref = tc_mobile._cached_buttons[("jump", False)]
    tc_mobile.draw(sm.game_surface)
    assert tc_mobile._cached_buttons[("jump", False)] is cached_ref


def test_screen_android_uses_sdl_scaled_without_cpu_scaling(monkeypatch):
    monkeypatch.setenv("ANDROID_ARGUMENT", "/data/app")
    sm = Screen()
    sm._uses_sdl_scaled = True
    sm.real_screen = pygame.Surface((WIDTH, HEIGHT))
    sm.game_surface = pygame.Surface((WIDTH, HEIGHT))
    sm.screen_width = 2400
    sm.screen_height = 1080
    Screen._recalculate_layout(sm)
    game = types.SimpleNamespace(screen_manager=sm, visual_mode="normal", colorblind_mode="none")

    Screen.present(game)
    # Em modo SDL SCALED, não deve alocar buffer de escala em CPU
    assert sm._scaled_surface is None

    # VIDEORESIZE com tamanho lógico (1200x800) não deve sobrescrever a resolução física (2400x1080)
    Screen.handle_resize(game, WIDTH, HEIGHT)
    assert sm.screen_width == 2400
    assert sm.screen_height == 1080
    assert sm.offset_x > 0


def test_widescreen_android_touch_buttons_stay_aligned_after_videoresize(monkeypatch):
    monkeypatch.setenv("ANDROID_ARGUMENT", "/data/app")
    monkeypatch.setattr(
        Screen,
        "init",
        lambda game: (
            setattr(game, "screen", pygame.Surface((WIDTH, HEIGHT))),
            setattr(game, "screen_manager", Screen()),
        ),
    )

    g = Game()
    g.music.play_menu_music = lambda *_a, **_k: None
    g.music.play_level_music = lambda *_a, **_k: None
    g.music.play_music = lambda *_a, **_k: None
    g.state = GameState.PLAYING

    # Simular tela widescreen 2400x1080 com SDL SCALED ativo (letterbox lateral)
    sm = g.screen_manager
    sm._uses_sdl_scaled = True
    sm.screen_width = 2400
    sm.screen_height = 1080
    Screen._recalculate_layout(sm)
    assert sm.offset_x > 0

    # Simular eventos VIDEORESIZE / WINDOWSIZECHANGED emitidos pelo SDL2 com tamanho lógico
    ev_resize = pygame.event.Event(pygame.VIDEORESIZE, {"w": WIDTH, "h": HEIGHT})
    monkeypatch.setattr(pygame.event, "get", lambda: [ev_resize])
    g.handle_events()
    assert sm.screen_width == 2400
    assert sm.screen_height == 1080

    # Converter centro real de cada botão (jump, shoot, crouch) para coordenada normalizada física (0..1)
    tc = TouchControls()
    g.touch_controls = tc
    plat = Platform(0, 500, 400, 20)
    p = Player(100, 500 - 95)

    for idx, action in enumerate(("shoot", "crouch", "jump"), start=1):
        btn = tc.buttons[action]
        phys_x = sm.offset_x + btn.centerx * sm.scale_x
        phys_y = sm.offset_y + btn.centery * sm.scale_y
        ev_down = pygame.event.Event(
            pygame.FINGERDOWN,
            {"finger_id": idx, "x": phys_x / sm.screen_width, "y": phys_y / sm.screen_height},
        )
        ev_up = pygame.event.Event(
            pygame.FINGERUP,
            {"finger_id": idx, "x": phys_x / sm.screen_width, "y": phys_y / sm.screen_height},
        )
        monkeypatch.setattr(pygame.event, "get", lambda e=ev_down: [e])
        g.handle_events()
        st = tc.get_state()
        assert st[action] is True, f"Botão {action} não foi ativado no toque alinhado"
        p.update([plat], game=g)
        if action == "shoot":
            assert len(p.bullets) >= 1
        elif action == "crouch":
            assert p.is_crouching is True
        elif action == "jump":
            assert p.vel_y < 0
        monkeypatch.setattr(pygame.event, "get", lambda e=ev_up: [e])
        g.handle_events()
