import os
import sys
import pygame
import config

vfx_sounds = []
WEB_CONFIG_KEY = "edd_stack_adventure_volume"
IS_WEB = sys.platform == "emscripten"


def _web_storage():
    if not IS_WEB:
        return None
    try:
        import platform
        return platform.window.localStorage
    except Exception:
        return None


def resolver_audio(ruta):
    """Usa automáticamente .ogg si existe (requerido en web/pygbag)."""
    if os.path.exists(ruta):
        return ruta
    base, ext = os.path.splitext(ruta)
    if ext.lower() == ".mp3":
        ogg = base + ".ogg"
        if os.path.exists(ogg):
            return ogg
    return ruta


def cargar_vfx(nombre_archivo, estado):
    ruta = resolver_audio(os.path.join(config.SFX_DIR, nombre_archivo))
    sonido = pygame.mixer.Sound(ruta)
    sonido.set_volume(estado[2])
    vfx_sounds.append(sonido)
    return sonido


def leer_config_volumen():
    """Devuelve un dict con volumen, vfx, slider_volumen_pos, slider_vfx_pos."""
    valores = {}
    contenido = None
    storage = _web_storage()
    if storage is not None:
        try:
            contenido = storage.getItem(WEB_CONFIG_KEY)
        except Exception:
            contenido = None

    if not contenido:
        ruta = os.path.join(config.DATA_DIR, "config_volume.txt")
        if os.path.exists(ruta):
            try:
                with open(ruta, "r", encoding="utf-8") as file:
                    contenido = file.read()
            except OSError:
                contenido = None

    if contenido:
        for line in contenido.splitlines():
            if "=" in line:
                key, value = line.strip().split("=", 1)
                try:
                    valores[key] = float(value)
                except ValueError:
                    pass
    return valores


def guardar_config_volumen(volumen, vfx, slider_vol, slider_vfx):
    contenido = (
        f"volumen={volumen}\n"
        f"vfx={vfx}\n"
        f"slider_volumen_pos={slider_vol}\n"
        f"slider_vfx_pos={slider_vfx}\n"
    )
    storage = _web_storage()
    if storage is not None:
        try:
            storage.setItem(WEB_CONFIG_KEY, contenido)
            return
        except Exception:
            pass
    try:
        with open(os.path.join(config.DATA_DIR, "config_volume.txt"), "w", encoding="utf-8") as file:
            file.write(contenido)
    except OSError:
        pass


def cargar_configuracion(estado):
    valores = leer_config_volumen()
    if "volumen" in valores:
        estado[1] = valores["volumen"]
    if "vfx" in valores:
        estado[2] = valores["vfx"]
    pygame.mixer.music.set_volume(estado[1])
    for sonido in vfx_sounds:
        sonido.set_volume(estado[2])
