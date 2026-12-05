import pygame
from internal.utils.constants import FPS
from internal.engine.state import GameState


class System:
    def __init__(self, game):
        self.g = game

    def is_development(self):
        return self.g.env_config.get("environment") == "development"

    def run(self):
        g = self.g
        running = True
        fixed_dt_ms = 1000.0 / float(FPS if FPS > 0 else 60)
        accumulator_ms = 0.0

        while running:
            running = g.handle_events()
            if not running:
                break

            if getattr(g, "state", None) == GameState.PLAYING:
                # Fixed-timestep para manter velocidade física constante mesmo se o FPS oscilar
                steps = 0
                while accumulator_ms >= fixed_dt_ms and steps < 3:
                    g.update()
                    accumulator_ms -= fixed_dt_ms
                    steps += 1
                if steps == 0:
                    g.update()
            else:
                accumulator_ms = 0.0
                g.update()

            g.draw()
            dt_ms = g.clock.tick(FPS)
            if isinstance(dt_ms, (int, float)) and dt_ms > 0:
                if getattr(g, "state", None) == GameState.PLAYING:
                    accumulator_ms = min(fixed_dt_ms * 3.0, accumulator_ms + float(dt_ms))
                else:
                    accumulator_ms = 0.0
            elif getattr(g, "state", None) == GameState.PLAYING:
                accumulator_ms = fixed_dt_ms
        # Encerramento gracioso
        try:
            g.shutdown()
        except Exception:
            pass

    def shutdown(self):
        """Encerrar subsistemas e liberar recursos de forma segura."""
        g = self.g
        # Parar música
        try:
            import pygame as _pg

            _pg.mixer.music.stop()
        except Exception:
            pass

        # Limpar vídeo (áudio/thread)
        try:
            if hasattr(g, "video_player") and g.video_player:
                g.video_player.cleanup()
        except Exception:
            pass

        # Limpar cache de recursos
        try:
            from internal.resources.cache import ResourceCache

            ResourceCache().clear_cache()
        except Exception:
            pass

        # Finalizar pygame
        try:
            import pygame as _pg

            _pg.quit()
        except Exception:
            pass