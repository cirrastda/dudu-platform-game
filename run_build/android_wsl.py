#!/usr/bin/env python3
"""
Script unificado para build, assinatura e depuração Android local via WSL2.
Usa o buildozer.spec da raiz do projeto e o ambiente WSL configurado.
"""

import argparse
import getpass
import os
import re
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BUILD_CONFIG_PATH = PROJECT_ROOT / "internal" / "utils" / "build_config.py"
KEYSTORE_REL_PATH = "android/keystore/jumpandhit.jks"
DEFAULT_ALIAS = "jumpandhit"


def to_wsl_path(win_path: Path) -> str:
    """Converte um caminho Windows (ex: I:\\Projetos\\...) para /mnt/i/Projetos/..."""
    resolved = win_path.resolve()
    drive = resolved.drive.rstrip(":").lower()
    rel = resolved.as_posix().split(":", 1)[-1]
    return f"/mnt/{drive}{rel}"


def run_wsl(bash_cmd: str, check: bool = True) -> int:
    """Executa um comando bash dentro do WSL na raiz do projeto."""
    wsl_root = to_wsl_path(PROJECT_ROOT)
    full_cmd = f"cd '{wsl_root}' && {bash_cmd}"
    result = subprocess.run(["wsl", "bash", "-c", full_cmd])
    if check and result.returncode != 0:
        sys.exit(result.returncode)
    return result.returncode


def set_build_debug_mode(enabled: bool) -> str:
    """Atualiza BUILD_DEBUG_MODE em internal/utils/build_config.py e retorna o conteúdo anterior."""
    original = BUILD_CONFIG_PATH.read_text(encoding="utf-8")
    flag_val = "True" if enabled else "False"
    updated, count = re.subn(
        r"^BUILD_DEBUG_MODE\s*=\s*(True|False)",
        f"BUILD_DEBUG_MODE = {flag_val}",
        original,
        flags=re.MULTILINE,
    )
    if count == 0:
        raise RuntimeError("BUILD_DEBUG_MODE não encontrado em internal/utils/build_config.py")
    BUILD_CONFIG_PATH.write_text(updated, encoding="utf-8")
    print(f"[CONFIG] BUILD_DEBUG_MODE = {flag_val}")
    return original


def find_wsl_buildozer_cmd() -> str:
    """Retorna o binário buildozer disponível no WSL (prioriza ./venv/bin/buildozer)."""
    return (
        "if [ -x ./venv/bin/buildozer ]; then BUILDOZER=./venv/bin/buildozer; "
        "elif [ -x ~/.local/bin/buildozer ]; then BUILDOZER=~/.local/bin/buildozer; "
        "elif command -v buildozer >/dev/null 2>&1; then BUILDOZER=$(command -v buildozer); "
        "else echo 'Buildozer não encontrado no WSL. Consulte docs/build-android.md.' >&2; exit 1; fi"
    )


def build_apk(mode: str) -> None:
    """Compila APK debug ou release no WSL usando buildozer.spec da raiz."""
    original_config = set_build_debug_mode(mode == "debug")
    try:
        target = "debug" if mode == "debug" else "release"
        print(f"[BUILD] Iniciando buildozer android {target} via WSL...")
        cmd = (
            f"{find_wsl_buildozer_cmd()} && "
            'export GRADLE_OPTS="-Dorg.gradle.jvmargs=-Xmx4096m -XX:MaxMetaspaceSize=512m" && '
            'export JAVA_TOOL_OPTIONS="-Xmx4096m" && '
            f'PATH="$(dirname "$BUILDOZER"):$PATH" yes | "$BUILDOZER" -v android {target}'
        )
        run_wsl(cmd, check=True)
    finally:
        # Restaurar estado padrão (False) para não sujar a working tree após build debug
        BUILD_CONFIG_PATH.write_text(original_config, encoding="utf-8")

    if mode == "release":
        sign_release_apk()


def sign_release_apk() -> None:
    """Alinha com zipalign e assina com apksigner o APK release gerado."""
    keystore_file = PROJECT_ROOT / KEYSTORE_REL_PATH
    if not keystore_file.exists():
        print(f"[AVISO] Keystore não encontrado em {KEYSTORE_REL_PATH}. APK permanecerá sem assinatura.")
        return

    ks_pass = os.environ.get("KEYSTORE_PASSWORD") or getpass.getpass(
        "Senha do keystore (jumpandhit.jks): "
    )
    key_alias = os.environ.get("KEY_ALIAS", DEFAULT_ALIAS)
    key_pass = os.environ.get("KEY_PASSWORD") or ks_pass

    sign_script = (
        "set -euo pipefail; "
        "UNSIGNED_APK=$(ls bin/*-release-unsigned.apk 2>/dev/null | head -n 1 || ls bin/*-release*.apk 2>/dev/null | head -n 1 || true); "
        'if [ -z "$UNSIGNED_APK" ]; then echo "APK release não encontrado em bin/." >&2; exit 1; fi; '
        'BASE_NAME=$(basename "$UNSIGNED_APK" .apk); '
        'BASE_NAME="${BASE_NAME%-unsigned}"; '
        'ALIGNED_APK="bin/${BASE_NAME}-aligned.apk"; '
        'SIGNED_APK="bin/${BASE_NAME}-signed.apk"; '
        'zipalign -v -p 4 "$UNSIGNED_APK" "$ALIGNED_APK"; '
        f'apksigner sign --ks "{KEYSTORE_REL_PATH}" '
        f'--ks-pass "pass:{ks_pass}" --ks-key-alias "{key_alias}" --key-pass "pass:{key_pass}" '
        '--out "$SIGNED_APK" "$ALIGNED_APK"; '
        'apksigner verify "$SIGNED_APK"; '
        'rm -f "$ALIGNED_APK"; '
        'ls -lh "$SIGNED_APK"'
    )
    print("[SIGN] Alinhando e assinando APK release...")
    run_wsl(sign_script, check=True)


def install_apk(mode: str) -> None:
    """Instala o APK mais recente via ADB no WSL."""
    pattern = "bin/*-debug.apk" if mode == "debug" else "bin/*-release-signed.apk"
    print(f"[ADB] Instalando {pattern}...")
    cmd = (
        f"APK=$(ls -t {pattern} 2>/dev/null | head -n 1 || true); "
        'if [ -z "$APK" ]; then echo "Nenhum APK encontrado para instalar." >&2; exit 1; fi; '
        'adb install -r "$APK"'
    )
    run_wsl(cmd, check=True)


def show_logs() -> None:
    """Exibe logs Python do app no dispositivo via ADB logcat."""
    print("[ADB] Exibindo logs Python (Ctrl+C para sair)...")
    run_wsl("adb logcat -s python:D", check=False)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build e teste Android local via WSL2")
    parser.add_argument("--mode", choices=["debug", "release"], default="debug")
    parser.add_argument("--install", action="store_true", help="Instala o APK via ADB após o build")
    parser.add_argument("--logs", action="store_true", help="Abre adb logcat após instalar")
    parser.add_argument("--logs-only", action="store_true", help="Apenas exibe adb logcat")
    args = parser.parse_args()

    if args.logs_only:
        show_logs()
        return

    build_apk(args.mode)
    if args.install:
        install_apk(args.mode)
    if args.logs:
        show_logs()


if __name__ == "__main__":
    main()
