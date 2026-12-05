import os

# Flags de controle embutidas no build.
# Em builds de teste (debug), o workflow ajusta BUILD_DEBUG_MODE para True.
# Em builds Demo, o workflow ajusta BUILD_DEMO_MODE para True.
BUILD_DEBUG_MODE = False
BUILD_DEMO_MODE = False


def is_android() -> bool:
    """Detecta se o jogo está rodando em ambiente Android (python-for-android)."""
    return (
        "ANDROID_ARGUMENT" in os.environ
        or "ANDROID_PRIVATE" in os.environ
        or "P4A_BOOTSTRAP" in os.environ
    )


def is_debug_mode() -> bool:
    """Retorna True se o modo debug estiver ativo via env var DEBUG_MODE ou build flag."""
    env_val = os.environ.get("DEBUG_MODE")
    if env_val is not None:
        return env_val.strip().lower() in {"1", "true", "yes", "on"}
    return bool(BUILD_DEBUG_MODE)


DEBUG_MODE = is_debug_mode()
