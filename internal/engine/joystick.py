import pygame

_SENSOR_KEYWORDS = (
    "accelerometer",
    "sensor",
    "gyro",
    "gravity",
    "rotation",
    "orientation",
    "magnetometer",
)


class Joystick:

    def init(self):
        pygame.joystick.init()
        self.joystick = None
        self.joystick_connected = False

        # Verificar se há joystick real conectado (ignorar acelerômetro/sensores do Android)
        count = pygame.joystick.get_count()
        for idx in range(count):
            try:
                candidate = pygame.joystick.Joystick(idx)
                candidate.init()
                name = candidate.get_name() or ""
            except Exception:
                continue

            lower_name = name.lower()
            if any(kw in lower_name for kw in _SENSOR_KEYWORDS):
                print(f"Ignorando sensor virtual como joystick: {name}")
                try:
                    candidate.quit()
                except Exception:
                    pass
                continue

            self.joystick = candidate
            self.joystick_connected = True
            self.joystick_name = name
            print(f"Joystick conectado: {self.joystick_name}")
            return self.joystick

        print("Nenhum joystick detectado. Usando controles do teclado/touch.")
        return None
