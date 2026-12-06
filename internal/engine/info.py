from internal.engine.difficulty import Difficulty
from internal.utils.constants import WIDTH, HEIGHT, FPS
import pygame


class Info:
    @staticmethod
    def _get_cache(game):
        cache = getattr(game, "_hud_cache", None)
        if not isinstance(cache, dict):
            cache = {"fonts": {}, "texts": {}, "icons": {}}
            try:
                setattr(game, "_hud_cache", cache)
            except Exception:
                pass
        return cache

    @staticmethod
    def _get_hud_font(cache: dict, size: int):
        fonts = cache["fonts"]
        cached = fonts.get(size)
        if cached is not None:
            return cached
        try:
            f = pygame.font.SysFont("Segoe UI", size, bold=True)
        except Exception:
            try:
                f = pygame.font.SysFont("Arial", size, bold=True)
            except Exception:
                f = pygame.font.Font(None, size)
                try:
                    if hasattr(f, "set_bold"):
                        f.set_bold(True)
                except Exception:
                    pass
        fonts[size] = f
        return f

    @staticmethod
    def _render_cached(cache: dict, font_obj, size: int, text: str, color):
        texts = cache["texts"]
        color_key = tuple(color) if hasattr(color, "__iter__") else color
        key = (size, text, color_key, id(font_obj))
        surf = texts.get(key)
        if surf is not None:
            return surf
        if len(texts) > 64:
            texts.clear()
        surf = font_obj.render(text, True, color)
        texts[key] = surf
        return surf

    def display(game, screen, font, color):
        margin = 10
        spacing = 8
        cache = Info._get_cache(game)

        # Não modificar a fonte recebida (menu/UI geral);
        # criar/reutilizar fontes específicas do HUD com cache por instância de Game.

        # Calcular tamanho da fonte superior (menor que a do rodapé)
        try:
            base_h = int(getattr(font, "get_height", lambda: 40)())
        except Exception:
            base_h = 40
        # Reduzir mais a fonte do topo para ficar mais discreta
        top_h = max(24, int(base_h * 0.65))
        top_font = Info._get_hud_font(cache, top_h)
        bottom_font = Info._get_hud_font(cache, base_h)

        # Topo Esquerdo: Fase atual
        level_text = Info._render_cached(cache, top_font, top_h, f"Fase: {game.current_level}", color)
        screen.blit(level_text, (margin, margin))

        # Em modo development, exibir a dificuldade logo abaixo
        show_difficulty = False
        try:
            show_difficulty = bool(getattr(game, "is_development", lambda: False)())
        except Exception:
            try:
                show_difficulty = (
                    getattr(game, "env_config", {}).get("environment") == "development"
                )
            except Exception:
                show_difficulty = False

        if show_difficulty:
            diff = getattr(game, "difficulty", Difficulty.NORMAL)
            if diff == Difficulty.EASY:
                diff_label = "Fácil"
            elif diff == Difficulty.HARD:
                diff_label = "Difícil"
            else:
                diff_label = "Normal"
            diff_text = Info._render_cached(cache, top_font, top_h, f"Dificuldade: {diff_label}", color)
            screen.blit(diff_text, (margin, margin + level_text.get_height() + spacing))

        # Topo Direito: Pontos atuais (rótulo atualizado)
        score_text = Info._render_cached(cache, top_font, top_h, f"Pontos: {game.score}", color)
        score_pos_x = WIDTH - margin - score_text.get_width()
        screen.blit(score_text, (score_pos_x, margin))

        # Inferior Esquerdo: Ícone de vida + número de vidas
        life_icon = getattr(game, "extra_life_img", None)
        lives_value_text = Info._render_cached(cache, bottom_font, base_h, f"x {getattr(game, 'lives', 0)}", color)
        # Tamanho de ícones do HUD proporcional à altura da fonte
        hud_icon_size = max(32, base_h)

        # Base vertical alinhada pela maior altura entre ícone e texto
        def _transparent_background(surf):
            try:
                w, h = surf.get_width(), surf.get_height()
                c_tl = surf.get_at((0, 0))
                c_tr = surf.get_at((w - 1, 0))
                c_bl = surf.get_at((0, h - 1))
                c_br = surf.get_at((w - 1, h - 1))
                # Se os 4 cantos têm a mesma cor opaca, assumir cor de fundo
                same_corners = c_tl == c_tr == c_bl == c_br
                if same_corners and getattr(c_tl, "a", 255) >= 250:
                    try:
                        surf = surf.convert()
                    except Exception:
                        pass
                    try:
                        surf.set_colorkey((c_tl.r, c_tl.g, c_tl.b))
                    except Exception:
                        pass
                else:
                    # Manter per-pixel alpha quando disponível
                    try:
                        surf = surf.convert_alpha()
                    except Exception:
                        pass
            except Exception:
                # Fallback: manter como está
                pass
            return surf

        def _get_scaled_icon(src_img):
            icons = cache["icons"]
            key = (id(src_img), hud_icon_size)
            cached = icons.get(key)
            if cached is not None and cached[0] is src_img:
                return cached[1]
            try:
                scaled_surf = pygame.transform.smoothscale(
                    src_img, (hud_icon_size, hud_icon_size)
                )
            except Exception:
                scaled_surf = pygame.transform.scale(
                    src_img, (hud_icon_size, hud_icon_size)
                )
            scaled_surf = _transparent_background(scaled_surf)
            if len(icons) > 32:
                icons.clear()
            icons[key] = (src_img, scaled_surf)
            return scaled_surf

        if isinstance(life_icon, pygame.Surface):
            scaled_life = _get_scaled_icon(life_icon)
            icon_w = scaled_life.get_width()
            icon_h = scaled_life.get_height()
        else:
            icon_w = 0
            icon_h = lives_value_text.get_height()

        base_y = HEIGHT - margin - max(icon_h, lives_value_text.get_height())
        if isinstance(life_icon, pygame.Surface):
            screen.blit(scaled_life, (margin, base_y))
            screen.blit(lives_value_text, (margin + icon_w + spacing, base_y))
        else:
            # Fallback: apenas texto se ícone indisponível
            screen.blit(lives_value_text, (margin, base_y))

        # Inferior Direito: Ícones dos power-ups ativos (direita para esquerda)
        powerup_icons = []
        powerup_counters = []
        if getattr(game, "invincibility_active", False):
            img = getattr(game, "powerup_invincibility_img", None)
            if isinstance(img, pygame.Surface):
                powerup_icons.append(img)
                try:
                    remaining = int(getattr(game.player, "invulnerability_timer", 0))
                except Exception:
                    remaining = 0
                powerup_counters.append(remaining)
        # Double jump habilitado no player
        try:
            if getattr(getattr(game, "player", None), "double_jump_enabled", False):
                img = getattr(game, "powerup_double_jump_img", None)
                if isinstance(img, pygame.Surface):
                    powerup_icons.append(img)
                    try:
                        remaining = int(getattr(game.player, "double_jump_frames_left", 0))
                    except Exception:
                        remaining = 0
                    powerup_counters.append(remaining)
        except Exception:
            pass
        # Escudo ativo
        if getattr(game, "shield_active", False):
            img = getattr(game, "powerup_shield_img", None)
            if isinstance(img, pygame.Surface):
                powerup_icons.append(img)
                powerup_counters.append(0)
        # Tempo (lentidão) ativo
        if getattr(game, "tempo_active", False):
            img = getattr(game, "powerup_tempo_img", None)
            if isinstance(img, pygame.Surface):
                powerup_icons.append(img)
                try:
                    remaining = int(getattr(game, "tempo_frames_left", 0))
                except Exception:
                    remaining = 0
                powerup_counters.append(remaining)
        # SuperTiro ativo
        if getattr(game, "super_shot_active", False):
            img = getattr(game, "powerup_super_shot_img", None)
            if isinstance(img, pygame.Surface):
                powerup_icons.append(img)
                try:
                    remaining = int(getattr(game, "super_shot_frames_left", 0))
                except Exception:
                    remaining = 0
                powerup_counters.append(remaining)

        if powerup_icons:
            # Escalar ícones para tamanho do HUD
            y = HEIGHT - margin - hud_icon_size
            x = WIDTH - margin
            # Renderizar da direita para a esquerda
            counter_size = max(14, int(hud_icon_size * 0.45))
            counter_font = Info._get_hud_font(cache, counter_size)
            for idx, img in enumerate(reversed(powerup_icons)):
                scaled = _get_scaled_icon(img)
                w = scaled.get_width()
                x -= w
                screen.blit(scaled, (x, y))
                rem = 0
                try:
                    rem = int(list(reversed(powerup_counters))[idx])
                except Exception:
                    rem = 0
                if rem > 0:
                    try:
                        secs = max(0, (rem + FPS - 1) // FPS)
                    except Exception:
                        secs = rem
                    text_surf = Info._render_cached(cache, counter_font, counter_size, str(secs), (255, 255, 255))
                    bg_w = max(16, int(text_surf.get_width() + 8))
                    bg_h = max(14, int(text_surf.get_height()))
                    bg_x = x + w - bg_w
                    bg_y = y - int(bg_h * 0.25)
                    try:
                        overlay = pygame.Surface((bg_w, bg_h), pygame.SRCALPHA)
                        overlay.fill((0, 0, 0, 130))
                        screen.blit(overlay, (bg_x, bg_y))
                    except Exception:
                        pygame.draw.rect(screen, (0, 0, 0), (bg_x, bg_y, bg_w, bg_h))
                    tx = bg_x + (bg_w - text_surf.get_width()) // 2
                    ty = bg_y + (bg_h - text_surf.get_height()) // 2
                    screen.blit(text_surf, (tx, ty))
                x -= spacing
