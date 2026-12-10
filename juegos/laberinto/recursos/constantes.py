import os
import config

# Configuración de colores
NEGRO = (0, 0, 0)
BLANCO = (255, 255, 255)
AZUL = (0, 0, 255)
ROJO = (255, 0, 0)
VERDE = (0, 255, 0)
VERDE_O = (24, 51, 11)
VERDE_P = (89, 117, 44)
GOLD = (255, 201, 14)

# Paleta del nuevo diseño de laberinto (templo / seto de piedra pixel-art)
SUELO_CLARO = (196, 178, 134)
SUELO_OSCURO = (182, 163, 120)
SUELO_VISITADO = (218, 204, 152)
SUELO_DETALLE = (158, 141, 102)
RASTRO_COLOR = (232, 190, 88)

MURO_BORDE = (20, 38, 18)
MURO_BASE = (42, 86, 38)
MURO_LUZ = (74, 128, 56)
PILAR_PIEDRA = (98, 106, 112)
PILAR_LUZ = (142, 150, 156)

MARCO_EXTERIOR = (52, 38, 26)
MARCO_BORDE = (114, 86, 54)
SOMBRA_TABLERO = (16, 26, 14, 150)

INICIO_COLOR = (95, 168, 220)
SALIDA_EXTERIOR = (255, 201, 14)
SALIDA_INTERIOR = (255, 245, 170)

# Configuración de pantalla
ANCHO_VENTANA = config.ANCHO_VENTANA
ALTO_VENTANA = config.ALTO_VENTANA

# Tamaño base de celda (se ajusta dinámicamente según dificultad)
TAMANIO_CELDA = 40

# Fuente
ruta_fuente = os.path.join(config.FONTS_DIR, "minecraft.ttf")
