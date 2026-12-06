[app]

# (str) Title of your application
title = Jump and Hit

# (str) Package name
package.name = platformgame

# (str) Package domain (needed for android/ios packaging)
package.domain = com.cirrastec.platformgame

# (str) Source code where the main.py live
source.dir = .

# (list) Source files to include (imagens, áudios, vídeos, fontes, json e código)
source.include_exts = py,png,jpg,jpeg,webp,mp3,wav,ogg,mp4,json,ttf,otf,ico

# (list) Directory exclusions to keep the APK clean and lightweight
source.exclude_dirs = tests,bin,.buildozer,.git,.github,.venv,venv,.docker,.pytest_cache,.vscode,releases,run_build,__pycache__,android,docs

# (str) Application versioning
version = 0.0.3

# (list) Application requirements
# Apenas dependências compatíveis com python-for-android (Pygame via SDL2)
# Python 3.10.12 + p4a v2024.01.21 garantem compatibilidade do header longintrepr.h com pygame
requirements = python3==3.10.12,hostpython3==3.10.12,pygame,pyjnius

# (str) Icon & Presplash of the application
icon.filename = %(source.dir)s/imagens/icones/icon_desktop_new.png
presplash.filename = %(source.dir)s/imagens/logos/game.png
android.presplash_color = #000000

# (str) Supported orientation (landscape, sensorLandscape, portrait or all)
orientation = landscape

# (bool) Indicate if the application should be fullscreen or not
fullscreen = 1

# (int) Target Android API, should be as high as possible.
android.api = 33

# (int) Minimum API your APK / AAB will support.
android.minapi = 21

# (str) Android NDK version to use
android.ndk = 25b

# (bool) If True, then automatically accept SDK license agreements.
android.accept_sdk_license = True

# (str) Android entry point
android.entrypoint = org.kivy.android.PythonActivity

# (list) Permissions
android.permissions = INTERNET

# (str) Android logcat filters to use
android.logcat_filters = *:S python:D

# (bool) Copy library instead of making a libpymodules.so
android.copy_libs = 1

# (list) The Android archs to build for
android.archs = arm64-v8a

# (bool) enables Android auto backup feature (Android API >=23)
android.allow_backup = True

# (str) The format used to package the app for release mode (aab or apk).
android.release_artifact = apk

# (str) The format used to package the app for debug mode (apk or aab).
android.debug_artifact = apk

# (str) Bootstrap to use for android builds (SDL2 para Pygame)
p4a.bootstrap = sdl2

# (str) python-for-android branch/tag to use (fixado para evitar quebras com Python 3.14)
p4a.branch = v2024.01.21

[buildozer]

# (int) Log level (0 = error only, 1 = info, 2 = debug (with command output))
log_level = 2

# (int) Display warning if buildozer is run as root (0 = False, 1 = True)
warn_on_root = 1
