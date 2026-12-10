import json
import os
import sys
import config

SAVE_FILE = os.path.join(config.DATA_DIR, "savegame.json")
WEB_SAVE_KEY = "edd_stack_adventure_savegame"
IS_WEB = sys.platform == "emscripten"


def _web_storage():
    if not IS_WEB:
        return None
    try:
        import platform
        return platform.window.localStorage
    except Exception:
        return None


def guardar_partida(dificultad, niveles_completados, toshi_pos, segment_index=0, point_index=0):
    """Guarda el progreso actual en localStorage (web) o assets/data/savegame.json (escritorio)."""
    dif_valor = dificultad[0] if isinstance(dificultad, (list, tuple)) else int(dificultad)
    datos = {
        "dificultad": dif_valor,
        "niveles_completados": sorted(list(niveles_completados)),
        "toshi_pos": [int(toshi_pos[0]), int(toshi_pos[1])],
        "segment_index": int(segment_index),
        "point_index": int(point_index),
    }
    payload = json.dumps(datos, ensure_ascii=False, indent=2)

    storage = _web_storage()
    if storage is not None:
        try:
            storage.setItem(WEB_SAVE_KEY, payload)
            return
        except Exception:
            pass

    try:
        os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            f.write(payload)
    except OSError:
        pass


def cargar_partida():
    """Carga la última partida guardada o devuelve None si no existe."""
    raw = None
    storage = _web_storage()
    if storage is not None:
        try:
            raw = storage.getItem(WEB_SAVE_KEY)
        except Exception:
            raw = None

    if not raw:
        if not os.path.exists(SAVE_FILE):
            return None
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                raw = f.read()
        except OSError:
            return None

    try:
        datos = json.loads(raw)
        if not isinstance(datos, dict):
            return None
        dificultad = int(datos.get("dificultad", 1))
        if dificultad not in (1, 2, 3):
            dificultad = 1
        niveles = datos.get("niveles_completados", [])
        if not isinstance(niveles, list):
            niveles = []
        pos = datos.get("toshi_pos", [130, 75])
        if not isinstance(pos, list) or len(pos) != 2:
            pos = [130, 75]
        return {
            "dificultad": dificultad,
            "niveles_completados": niveles,
            "toshi_pos": (int(pos[0]), int(pos[1])),
            "segment_index": int(datos.get("segment_index", 0)),
            "point_index": int(datos.get("point_index", 0)),
        }
    except (ValueError, TypeError):
        return None


def existe_partida():
    return cargar_partida() is not None
