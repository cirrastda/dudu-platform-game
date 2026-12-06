import math
import os
import pygame
from internal.utils.constants import WIDTH, HEIGHT, WHITE, YELLOW, CYAN, LIGHT_GRAY
from internal.utils.build_config import is_android


class TouchControls:
    """Controles virtuais modernos para mobile:
    - Metade esquerda da tela: joystick analógico flutuante (criado no ponto do toque).
    - Metade direita da tela: botões circulares ergonômicos (Pulo, Tiro, Agachar) + Pausa.
    """

    def __init__(self):
        self.enabled = is_android() or os.environ.get("ENABLE_TOUCH_CONTROLS") == "1"
        self.active_fingers = {}  # finger_id -> action_name (para botões da direita)

        # Joystick analógico flutuante (lado esquerdo)
        self.stick_finger_id = None
        self.stick_default_center = (150, HEIGHT - 135)
        self.stick_center = self.stick_default_center
        self.stick_knob = self.stick_default_center
        self.stick_max_radius = 64
        self.stick_deadzone_x = 16
        self.stick_crouch_y = 34
        self.stick_zone_max_x = WIDTH * 0.52

        # Botões ergonômicos no lado direito (arco natural do polegar direito)
        self.button_specs = {
            "jump": ((WIDTH - 110, HEIGHT - 125), 56),
            "shoot": ((WIDTH - 245, HEIGHT - 95), 46),
            "crouch": ((WIDTH - 245, HEIGHT - 205), 42),
            "pause": ((WIDTH - 48, 44), 26),
        }
        # Rects compatíveis para hit-test e testes
        self.buttons = {
            action: pygame.Rect(cx - r, cy - r, r * 2, r * 2)
            for action, ((cx, cy), r) in self.button_specs.items()
        }
        self.labels = {
            "jump": "PULO",
            "shoot": "TIRO",
            "crouch": "ABAIXAR",
            "pause": "II",
        }

        self._font = None
        self._small_font = None
        self._cached_buttons = {}  # (action, is_pressed) -> Surface
        self._stick_base_idle = None
        self._stick_base_active = None
        self._stick_knob_idle = None
        self._stick_knob_active = None

    def _hit_test_button(self, gx: float, gy: float):
        """Testa colisão circular nos botões do lado direito/topo."""
        for action, ((cx, cy), r) in self.button_specs.items():
            dx = gx - cx
            dy = gy - cy
            hit_r = r + 14
            if dx * dx + dy * dy <= hit_r * hit_r:
                return action
        return None

    def _update_stick_knob(self, gx: float, gy: float) -> None:
        cx, cy = self.stick_center
        dx = gx - cx
        dy = gy - cy
        dist = math.hypot(dx, dy)
        if dist > self.stick_max_radius and dist > 0:
            scale = self.stick_max_radius / dist
            dx *= scale
            dy *= scale
        self.stick_knob = (cx + dx, cy + dy)

    def handle_finger_down(self, finger_id, gx: float, gy: float):
        if not self.enabled:
            return None

        # 1. Priorizar botões explícitos (Pulo, Tiro, Agachar, Pausa)
        action = self._hit_test_button(gx, gy)
        if action:
            self.active_fingers[finger_id] = action
            return action

        # 2. Lado esquerdo da tela: cria o joystick analógico flutuante no ponto do toque
        if gx <= self.stick_zone_max_x and self.stick_finger_id is None:
            margin = self.stick_max_radius + 16
            clamped_x = max(margin, min(self.stick_zone_max_x - margin, gx))
            clamped_y = max(margin + 60, min(HEIGHT - margin, gy))
            self.stick_finger_id = finger_id
            self.stick_center = (clamped_x, clamped_y)
            self._update_stick_knob(gx, gy)
            return "stick"

        return None

    def handle_finger_motion(self, finger_id, gx: float, gy: float):
        if not self.enabled:
            return

        if finger_id == self.stick_finger_id:
            self._update_stick_knob(gx, gy)
            return

        action = self._hit_test_button(gx, gy)
        if action and action != "pause":
            self.active_fingers[finger_id] = action
        else:
            self.active_fingers.pop(finger_id, None)

    def handle_finger_up(self, finger_id):
        if finger_id == self.stick_finger_id:
            self.stick_finger_id = None
            self.stick_center = self.stick_default_center
            self.stick_knob = self.stick_default_center
        self.active_fingers.pop(finger_id, None)

    def clear(self):
        self.active_fingers.clear()
        self.stick_finger_id = None
        self.stick_center = self.stick_default_center
        self.stick_knob = self.stick_default_center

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
        left = False
        right = False
        stick_crouch = False

        if self.stick_finger_id is not None:
            dx = self.stick_knob[0] - self.stick_center[0]
            dy = self.stick_knob[1] - self.stick_center[1]
            if dx < -self.stick_deadzone_x:
                left = True
            elif dx > self.stick_deadzone_x:
                right = True
            if dy > self.stick_crouch_y:
                stick_crouch = True

        return {
            "left": left,
            "right": right,
            "crouch": stick_crouch or ("crouch" in pressed),
            "jump": "jump" in pressed,
            "shoot": "shoot" in pressed,
        }

    def _build_cache(self):
        """Pré-renderiza base/knob do analógico e botões circulares (zero alocação por frame)."""
        self._cached_buttons.clear()

        # 1. Base e knob do joystick analógico flutuante
        base_size = (self.stick_max_radius + 8) * 2
        bc = base_size // 2
        for is_active in (False, True):
            base_surf = pygame.Surface((base_size, base_size), pygame.SRCALPHA)
            fill_a = 95 if is_active else 45
            ring_a = 190 if is_active else 95
            ring_col = CYAN if is_active else LIGHT_GRAY
            pygame.draw.circle(base_surf, (15, 35, 65, fill_a), (bc, bc), self.stick_max_radius)
            pygame.draw.circle(base_surf, (*ring_col[:3], ring_a), (bc, bc), self.stick_max_radius, 3)
            # Pequenas setas direcionais discretas na base
            pygame.draw.circle(base_surf, (*ring_col[:3], ring_a // 2), (bc, bc), 10, 1)
            if is_active:
                self._stick_base_active = base_surf
            else:
                self._stick_base_idle = base_surf

        knob_r = 26
        knob_size = (knob_r + 4) * 2
        kc = knob_size // 2
        for is_active in (False, True):
            knob_surf = pygame.Surface((knob_size, knob_size), pygame.SRCALPHA)
            fill_col = (70, 185, 245, 210) if is_active else (180, 210, 235, 115)
            border_col = (255, 255, 255, 230) if is_active else (255, 255, 255, 140)
            pygame.draw.circle(knob_surf, fill_col, (kc, kc), knob_r)
            pygame.draw.circle(knob_surf, border_col, (kc, kc), knob_r, 2)
            if is_active:
                self._stick_knob_active = knob_surf
            else:
                self._stick_knob_idle = knob_surf

        # 2. Botões circulares da direita
        for action, ((_cx, _cy), r) in self.button_specs.items():
            label = self.labels[action]
            font = self._small_font if len(label) > 2 else self._font
            size = r * 2 + 4
            center = (size // 2, size // 2)
            for is_pressed in (False, True):
                surf = pygame.Surface((size, size), pygame.SRCALPHA)
                if action == "jump":
                    fill_col = (40, 195, 115, 200) if is_pressed else (25, 130, 80, 115)
                    border_col = YELLOW if is_pressed else (220, 255, 235)
                elif action == "shoot":
                    fill_col = (225, 80, 55, 200) if is_pressed else (165, 50, 40, 115)
                    border_col = YELLOW if is_pressed else (255, 220, 210)
                elif action == "pause":
                    fill_col = (70, 80, 105, 190) if is_pressed else (20, 28, 45, 120)
                    border_col = WHITE
                else:
                    fill_col = (75, 155, 230, 195) if is_pressed else (25, 70, 125, 110)
                    border_col = CYAN if is_pressed else WHITE

                pygame.draw.circle(surf, fill_col, center, r)
                pygame.draw.circle(surf, (*border_col[:3], 215 if is_pressed else 160), center, r, 3 if is_pressed else 2)

                text_surf = font.render(label, True, WHITE)
                surf.blit(text_surf, text_surf.get_rect(center=center))
                self._cached_buttons[(action, is_pressed)] = surf

    def draw(self, screen) -> None:
        if not self.enabled:
            return

        if self._font is None:
            try:
                self._font = pygame.font.Font(None, 32)
                self._small_font = pygame.font.Font(None, 24)
                self._build_cache()
            except Exception:
                return

        # Desenhar joystick analógico (ativo no ponto do toque ou âncora discreta)
        is_stick_active = self.stick_finger_id is not None
        base_surf = self._stick_base_active if is_stick_active else self._stick_base_idle
        knob_surf = self._stick_knob_active if is_stick_active else self._stick_knob_idle
        if base_surf is not None:
            screen.blit(
                base_surf,
                (
                    int(self.stick_center[0] - base_surf.get_width() // 2),
                    int(self.stick_center[1] - base_surf.get_height() // 2),
                ),
            )
        if knob_surf is not None:
            screen.blit(
                knob_surf,
                (
                    int(self.stick_knob[0] - knob_surf.get_width() // 2),
                    int(self.stick_knob[1] - knob_surf.get_height() // 2),
                ),
            )

        # Desenhar botões circulares do lado direito
        pressed = set(self.active_fingers.values())
        for action, ((cx, cy), _r) in self.button_specs.items():
            btn_surf = self._cached_buttons.get((action, action in pressed))
            if btn_surf is not None:
                screen.blit(
                    btn_surf,
                    (cx - btn_surf.get_width() // 2, cy - btn_surf.get_height() // 2),
                )
