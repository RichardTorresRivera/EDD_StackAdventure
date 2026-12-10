import math
import random
import pygame
from juegos.laberinto.recursos.constantes import *


class Grafo:
    def __init__(self, filas, columnas):
        self.filas = filas
        self.columnas = columnas
        self.grafo = {}
        self.inicio = (0, 0)
        self.salida = None
        self.generar_lab()

    def agregar_aristas(self, vertice):
        direcciones = [(0, 1), (0, -1), (1, 0), (-1, 0)]
        random.shuffle(direcciones)
        for dx, dy in direcciones:
            x, y = vertice
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.filas and 0 <= ny < self.columnas and (nx, ny) not in self.grafo:
                self.grafo[vertice].append((nx, ny))
                self.grafo[(nx, ny)] = [(x, y)]
                self.agregar_aristas((nx, ny))

    def generar_lab(self):
        self.inicio = (0, 0)
        self.grafo[self.inicio] = []
        self.agregar_aristas(self.inicio)
        self.salida = (self.filas - 1, self.columnas - 1)

    def obtener_mov_validos(self, posicion):
        return self.grafo.get(posicion, [])

    def _dibujar_muro_segmento(self, pantalla, p1, p2, grosor):
        # Sombra / borde oscuro exterior
        pygame.draw.line(pantalla, MURO_BORDE, p1, p2, grosor + 4)
        # Cuerpo principal de seto/muro
        pygame.draw.line(pantalla, MURO_BASE, p1, p2, grosor)
        # Franja superior de luz para efecto de volumen
        grosor_luz = max(2, grosor // 3)
        offset = max(1, grosor // 4)
        if p1[1] == p2[1]:  # Horizontal
            pygame.draw.line(pantalla, MURO_LUZ, (p1[0], p1[1] - offset), (p2[0], p2[1] - offset), grosor_luz)
        else:  # Vertical
            pygame.draw.line(pantalla, MURO_LUZ, (p1[0] - offset, p1[1]), (p2[0] - offset, p2[1]), grosor_luz)

    def mostrar_lab(self, pantalla, jugador, margen_x, margen_y, jugador_img, tamanio_celda=TAMANIO_CELDA, visitados=None):
        visitados = visitados or set()
        ancho = self.columnas * tamanio_celda
        alto = self.filas * tamanio_celda

        # Sombra proyectada y marco de piedra/madera alrededor del laberinto
        sombra_surf = pygame.Surface((ancho + 28, alto + 28), pygame.SRCALPHA)
        pygame.draw.rect(sombra_surf, SOMBRA_TABLERO, sombra_surf.get_rect(), border_radius=14)
        pantalla.blit(sombra_surf, (margen_x - 10, margen_y - 8))

        marco_rect = pygame.Rect(margen_x - 12, margen_y - 12, ancho + 24, alto + 24)
        pygame.draw.rect(pantalla, MARCO_EXTERIOR, marco_rect, border_radius=12)
        pygame.draw.rect(pantalla, MARCO_BORDE, marco_rect, 4, border_radius=12)

        # 1. Dibujar baldosas de suelo y rastro visitado
        for fila in range(self.filas):
            for columna in range(self.columnas):
                x = margen_x + columna * tamanio_celda
                y = margen_y + fila * tamanio_celda
                rect = pygame.Rect(x, y, tamanio_celda, tamanio_celda)

                if (fila, columna) in visitados:
                    color_suelo = SUELO_VISITADO
                else:
                    color_suelo = SUELO_CLARO if (fila + columna) % 2 == 0 else SUELO_OSCURO
                pygame.draw.rect(pantalla, color_suelo, rect)

                # Pequeñas piedritas deterministas para textura pixel-art
                seed = (fila * 31 + columna * 17) % 11
                if seed in (2, 7):
                    px = x + (seed * 5) % max(8, tamanio_celda - 8) + 4
                    py = y + (seed * 7) % max(8, tamanio_celda - 8) + 4
                    pygame.draw.rect(pantalla, SUELO_DETALLE, (px, py, 3, 3))

                # Marca sutil de camino recorrido
                if (fila, columna) in visitados and (fila, columna) not in (jugador, self.inicio, self.salida):
                    pygame.draw.circle(
                        pantalla,
                        RASTRO_COLOR,
                        (x + tamanio_celda // 2, y + tamanio_celda // 2),
                        max(3, tamanio_celda // 9),
                    )

        # 2. Dibujar casilla de inicio (baldosa azulada)
        ix = margen_x + self.inicio[1] * tamanio_celda
        iy = margen_y + self.inicio[0] * tamanio_celda
        inicio_rect = pygame.Rect(ix + 5, iy + 5, tamanio_celda - 10, tamanio_celda - 10)
        pygame.draw.rect(pantalla, INICIO_COLOR, inicio_rect, 2, border_radius=6)

        # 3. Dibujar portal/meta de salida animado
        sx = margen_x + self.salida[1] * tamanio_celda + tamanio_celda // 2
        sy = margen_y + self.salida[0] * tamanio_celda + tamanio_celda // 2
        pulso = int(math.sin(pygame.time.get_ticks() / 220.0) * 3)
        radio_ext = max(8, tamanio_celda // 2 - 5 + pulso)
        radio_int = max(4, radio_ext // 2)
        pygame.draw.circle(pantalla, (180, 120, 10), (sx, sy), radio_ext + 2)
        pygame.draw.circle(pantalla, SALIDA_EXTERIOR, (sx, sy), radio_ext)
        pygame.draw.circle(pantalla, SALIDA_INTERIOR, (sx, sy), radio_int)

        # 4. Dibujar muros con efecto de seto/piedra con relieve
        grosor_muro = max(5, tamanio_celda // 6)
        for fila in range(self.filas):
            for columna in range(self.columnas):
                x = margen_x + columna * tamanio_celda
                y = margen_y + fila * tamanio_celda
                vecinos = self.grafo.get((fila, columna), [])

                # Solo dibujamos derecha y abajo (mas borde superior/izquierdo del contorno) para evitar duplicados
                if (fila, columna + 1) not in vecinos:
                    self._dibujar_muro_segmento(pantalla, (x + tamanio_celda, y), (x + tamanio_celda, y + tamanio_celda), grosor_muro)
                if (fila + 1, columna) not in vecinos:
                    self._dibujar_muro_segmento(pantalla, (x, y + tamanio_celda), (x + tamanio_celda, y + tamanio_celda), grosor_muro)
                if columna == 0 and (fila, columna - 1) not in vecinos:
                    self._dibujar_muro_segmento(pantalla, (x, y), (x, y + tamanio_celda), grosor_muro)
                if fila == 0 and (fila - 1, columna) not in vecinos:
                    self._dibujar_muro_segmento(pantalla, (x, y), (x + tamanio_celda, y), grosor_muro)

        # 5. Pilares de piedra en cada interseccion de muros
        radio_pilar = max(3, grosor_muro // 2 + 1)
        for fila in range(self.filas + 1):
            for columna in range(self.columnas + 1):
                px = margen_x + columna * tamanio_celda
                py = margen_y + fila * tamanio_celda
                pilar_rect = pygame.Rect(px - radio_pilar, py - radio_pilar, radio_pilar * 2, radio_pilar * 2)
                pygame.draw.rect(pantalla, MURO_BORDE, pilar_rect.inflate(2, 2), border_radius=2)
                pygame.draw.rect(pantalla, PILAR_PIEDRA, pilar_rect, border_radius=2)
                pygame.draw.rect(pantalla, PILAR_LUZ, (pilar_rect.x + 1, pilar_rect.y + 1, max(2, radio_pilar), max(2, radio_pilar // 2)))

        # 6. Dibujar jugador sobre su celda actual
        jx = margen_x + jugador[1] * tamanio_celda
        jy = margen_y + jugador[0] * tamanio_celda
        pantalla.blit(jugador_img, (jx, jy))
