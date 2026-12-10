import json
import os
import config

SAVE_FILE = os.path.join(config.DATA_DIR, "savegame.json")


def guardar_partida(dificultad, niveles_completados, toshi_pos, segment_index=0, point_index=0):
    """Guarda el progreso actual de la partida en assets/data/savegame.json."""
    dif_valor = dificultad[0] if isinstance(dificultad, (list, tuple)) else int(dificultad)
    datos = {
        "dificultad": dif_valor,
        "niveles_completados": sorted(list(niveles_completados)),
        "toshi_pos": [int(toshi_pos[0]), int(toshi_pos[1])],
        "segment_index": int(segment_index),
        "point_index": int(point_index),
    }
    os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
    with open(SAVE_FILE, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)


def cargar_partida():
    """Carga la última partida guardada o devuelve None si no existe."""
    if not os.path.exists(SAVE_FILE):
        return None
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            datos = json.load(f)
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
    except (OSError, ValueError, TypeError):
        return None


def existe_partida():
    return cargar_partida() is not None
