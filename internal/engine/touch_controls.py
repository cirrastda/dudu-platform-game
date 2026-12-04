import os
import pygame
from internal.utils.constants import WIDTH, HEIGHT, WHITE, YELLOW, CYAN
from internal.utils.build_config import is_android


class TouchControls:
    """Controles virtuais multi-touch para dispositivos móveis (Android)."""

    def __init__(self):
        self.enabled = is_android() or os.environ.get("ENABLE_TOUCH_CONTROLS") == "1"
        self.active_fingers = {}  # finger_id -> action_name
        self.mouse_active = False

        # Botões em coordenadas lógicas (WIDTH=1200, HEIGHT=800)
        btn_y = HEIGHT - 125
        self.buttons = {
            "left": pygame.Rect(35, btn_y, 105, 95),
            "right": pygame.Rect(160, btn_y, 105, 95),
            "crouch": pygame.Rect(285, btn_y + 15, 90, 80),
            "shoot": pygame.Rect(WIDTH - 265, btn_y + 5, 105, 90),
            "jump": pygame.Rect(WIDTH - 140, btn_y - 10, 110, 105),
            "pause": pygame.Rect(WIDTH - 78, 16, 60, 48),
        }
        self.labels = {
            "left": "<",
            "right": ">",
            "crouch": "v",
            "shoot": "TIRO",
            "jump": "PULO",
            "pause": "II",
        }
        self._font = None
        self._small_font = None
        self._cached_surfaces = {}  # (action, is_pressed) -> Surface

    def _hit_test(self, gx: float, gy: float):
        """Retorna a ação correspondente às coordenadas lógicas (gx, gy), com margem de tolerância."""
        for action, rect in self.buttons.items():
            if rect.inflate(18, 18).collidepoint(gx, gy):
                return action
        return None

    def handle_finger_down(self, finger_id, gx: float, gy: float):
        if not self.enabled:
            return None
        action = self._hit_test(gx, gy)
        if action:
            self.active_fingers[finger_id] = action
        return action

    def handle_finger_motion(self, finger_id, gx: float, gy: float):
        if not self.enabled:
            return
        action = self._hit_test(gx, gy)
        if action and action != "pause":
            self.active_fingers[finger_id] = action
        else:
            self.active_fingers.pop(finger_id, None)

    def handle_finger_up(self, finger_id):
        self.active_fingers.pop(finger_id, None)

    def clear(self):
        self.active_fingers.clear()
        self.mouse_active = False

    def get_state(self) -> dict:
        if not self.enabled:
            return {
                "left": False,
                "right": False,
                "crouch": False,
                "jump": False,
                "shoot": False,
            }
        pressed = set(self.active_fingers.values())
        return {
            "left": "left" in pressed,
            "right": "right" in pressed,
            "crouch": "crouch" in pressed,
            "jump": "jump" in pressed,
            "shoot": "shoot" in pressed,
        }

    def _build_button_cache(self):
        """Pré-renderiza os botões nos estados normal e pressionado para zero alocação por frame."""
        self._cached_surfaces.clear()
        for action, rect in self.buttons.items():
            label = self.labels[action]
            font = self._small_font if len(label) > 2 else self._font
            for is_pressed in (False, True):
                surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
                if action == "jump":
                    base_color = (40, 170, 90, 165) if is_pressed else (30, 120, 70, 110)
                    border_color = YELLOW if is_pressed else WHITE
                elif action == "shoot":
                    base_color = (200, 70, 50, 165) if is_pressed else (150, 45, 35, 110)
                    border_color = YELLOW if is_pressed else WHITE
                elif action == "pause":
                    base_color = (70, 70, 90, 180) if is_pressed else (25, 25, 40, 120)
                    border_color = WHITE
                else:
                    base_color = (60, 140, 220, 165) if is_pressed else (20, 60, 110, 110)
                    border_color = CYAN if is_pressed else WHITE

                try:
                    pygame.draw.rect(surf, base_color, surf.get_rect(), border_radius=16)
                    pygame.draw.rect(surf, (*border_color[:3], 190), surf.get_rect(), 2, border_radius=16)
                except Exception:
                    surf.fill(base_color)

                text_surf = font.render(label, True, WHITE)
                text_rect = text_surf.get_rect(center=(rect.width // 2, rect.height // 2))
                surf.blit(text_surf, text_rect)
                self._cached_surfaces[(action, is_pressed)] = surf

    def draw(self, screen) -> None:
        if not self.enabled:
            return

        if self._font is None:
            try:
                self._font = pygame.font.Font(None, 36)
                self._small_font = pygame.font.Font(None, 24)
                self._build_button_cache()
            except Exception:
                return

        pressed = set(self.active_fingers.values())

        for action, rect in self.buttons.items():
            btn_surf = self._cached_surfaces.get((action, action in pressed))
            if btn_surf is not None:
                screen.blit(btn_surf, rect.topleft)
