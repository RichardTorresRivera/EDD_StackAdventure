import asyncio
import pygame
import sys
import os
import config
from Menu.paneles.panel_pause import main_panel_pause
from Menu.paneles.panel_book import main_panel_book
from common.utils import mensaje_final
from common.music_config import cargar_configuracion
from juegos.laberinto.recursos.constantes import *
from juegos.laberinto.recursos.grafo import Grafo
from common.pause_button import cargar_boton_pausa, dibujar_boton_pausa, manejar_eventos_boton_pausa
from common.help_button import cargar_boton_help, dibujar_boton_help, manejar_eventos_boton_help


async def main_lab(screen, reloj, estado, dificultad):
    cargar_configuracion(estado)
    pygame.mixer.music.load(os.path.join(config.SOUNDTRACK_DIR, "Laberinto - Enjoy The Silence.ogg"))
    pygame.mixer.music.play(-1)
    fondo_img = pygame.image.load(os.path.join(config.FONDOS_DIR, "laberintoHD.png")).convert()
    fondo_img = pygame.transform.scale(fondo_img, (ANCHO_VENTANA, ALTO_VENTANA))

    # Fuentes
    fuente = pygame.font.Font(ruta_fuente, 42)
    titulo_fuente = pygame.font.Font(ruta_fuente, 40)
    hud_fuente = pygame.font.Font(ruta_fuente, 22)

    dif_valor = dificultad[0] if isinstance(dificultad, (list, tuple)) else dificultad
    filas = (dif_valor + 2) * 3
    columnas = (dif_valor + 2) * 3
    tamanio_celda = min(56, 560 // filas)

    # Cargar sprites del jugador (quieto y en movimiento)
    jugador_idle = [
        pygame.transform.smoothscale(
            pygame.image.load(os.path.join(config.TOSHI_DIR, "stop", f"frameS{i}.png")).convert_alpha(),
            (tamanio_celda, tamanio_celda),
        )
        for i in range(2)
    ]
    jugador_move = [
        pygame.transform.smoothscale(
            pygame.image.load(os.path.join(config.TOSHI_DIR, "moving", f"frame{i}.png")).convert_alpha(),
            (tamanio_celda, tamanio_celda),
        )
        for i in range(4)
    ]

    lab = Grafo(filas, columnas)
    pos_jugador = lab.inicio
    visitados = {pos_jugador}
    pasos = 0
    mirando_izquierda = False
    en_movimiento = False
    indice_frame = 0
    ultimo_paso_ms = 0
    ultimo_frame_ms = pygame.time.get_ticks()
    tiempo_inicio_ms = None

    # Calcular tamaño y márgenes centrados del laberinto
    ancho_laberinto = columnas * tamanio_celda
    alto_laberinto = filas * tamanio_celda
    margen_x = (ANCHO_VENTANA - ancho_laberinto) // 2
    margen_y = (ALTO_VENTANA - alto_laberinto) // 2 + 42

    # Cargar imagen y rectangulo del boton pause y help
    img_boton_pausa, boton_pausa = cargar_boton_pausa()
    img_boton_book, boton_book = cargar_boton_help()

    jugar_lab = True
    estado[0] = config.SCREEN_PANEL_BOOK
    while jugar_lab:
        if estado[0] == config.SCREEN_GAME:
            ahora = pygame.time.get_ticks()
            if tiempo_inicio_ms is None:
                tiempo_inicio_ms = ahora

            for evento in pygame.event.get():
                manejar_eventos_boton_pausa(evento, estado, boton_pausa)
                manejar_eventos_boton_help(evento, estado, boton_book)
                if evento.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

            # Movimiento fluido con intervalo controlado (115 ms por paso)
            teclas = pygame.key.get_pressed()
            dx, dy = 0, 0
            if teclas[pygame.K_w] or teclas[pygame.K_UP]:
                dx, dy = -1, 0
            elif teclas[pygame.K_s] or teclas[pygame.K_DOWN]:
                dx, dy = 1, 0
            elif teclas[pygame.K_a] or teclas[pygame.K_LEFT]:
                dx, dy = 0, -1
                mirando_izquierda = True
            elif teclas[pygame.K_d] or teclas[pygame.K_RIGHT]:
                dx, dy = 0, 1
                mirando_izquierda = False

            en_movimiento = (dx != 0 or dy != 0)
            if en_movimiento and ahora - ultimo_paso_ms >= 115:
                nueva_pos = (pos_jugador[0] + dx, pos_jugador[1] + dy)
                if nueva_pos in lab.obtener_mov_validos(pos_jugador):
                    pos_jugador = nueva_pos
                    visitados.add(pos_jugador)
                    pasos += 1
                    ultimo_paso_ms = ahora

            # Animación del personaje
            sprites_actuales = jugador_move if en_movimiento else jugador_idle
            intervalo_anim = 120 if en_movimiento else 320
            if ahora - ultimo_frame_ms >= intervalo_anim:
                indice_frame = (indice_frame + 1) % len(sprites_actuales)
                ultimo_frame_ms = ahora
            sprite = sprites_actuales[indice_frame % len(sprites_actuales)]
            if mirando_izquierda:
                sprite = pygame.transform.flip(sprite, True, False)

            # Fondo
            screen.blit(fondo_img, (0, 0))

            # Encabezado estilizado
            banner_rect = pygame.Rect(ANCHO_VENTANA // 2 - 220, 12, 440, 56)
            banner_surf = pygame.Surface((banner_rect.width, banner_rect.height), pygame.SRCALPHA)
            pygame.draw.rect(banner_surf, (24, 38, 22, 225), banner_surf.get_rect(), border_radius=10)
            pygame.draw.rect(banner_surf, GOLD, banner_surf.get_rect(), 3, border_radius=10)
            screen.blit(banner_surf, banner_rect.topleft)

            texto_titulo = titulo_fuente.render("Laberinto", True, GOLD)
            screen.blit(texto_titulo, texto_titulo.get_rect(center=banner_rect.center))

            # Panel de estadísticas (izquierda superior)
            segundos = (ahora - tiempo_inicio_ms) // 1000
            mins, segs = divmod(segundos, 60)
            hud_rect = pygame.Rect(18, 14, 215, 72)
            hud_surf = pygame.Surface((hud_rect.width, hud_rect.height), pygame.SRCALPHA)
            pygame.draw.rect(hud_surf, (24, 38, 22, 215), hud_surf.get_rect(), border_radius=8)
            pygame.draw.rect(hud_surf, MARCO_BORDE, hud_surf.get_rect(), 2, border_radius=8)
            screen.blit(hud_surf, hud_rect.topleft)

            txt_pasos = hud_fuente.render(f"Pasos: {pasos}", True, BLANCO)
            txt_tiempo = hud_fuente.render(f"Tiempo: {mins:02d}:{segs:02d}", True, (220, 240, 195))
            screen.blit(txt_pasos, (30, 22))
            screen.blit(txt_tiempo, (30, 50))

            # Dibujar laberinto con el nuevo diseño
            lab.mostrar_lab(screen, pos_jugador, margen_x, margen_y, sprite, tamanio_celda, visitados)

            # Botones pausa y ayuda
            dibujar_boton_pausa(screen, img_boton_pausa)
            dibujar_boton_help(screen, img_boton_book)
            mouse_pos = pygame.mouse.get_pos()
            if boton_pausa.collidepoint(mouse_pos) or boton_book.collidepoint(mouse_pos):
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)
            else:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)

            pygame.display.flip()

            if pos_jugador == lab.salida:
                jugar_lab = False
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                await asyncio.sleep(0.7)
                await mensaje_final(screen, f"¡Felicidades, has llegado a la salida!$Pasos: {pasos}  |  Tiempo: {mins:02d}:{segs:02d}", GOLD, reloj, fuente)
                estado[0] = config.SCREEN_MAPA
                estado[8].add("laberinto")
        elif estado[0] == config.SCREEN_PANEL_PAUSE:
            await main_panel_pause(screen, reloj, estado)
        elif estado[0] == config.SCREEN_PANEL_BOOK:
            await main_panel_book(screen, reloj, estado)
        elif estado[0] == config.SCREEN_MAPA:
            jugar_lab = False
        reloj.tick(config.FPS)
        await asyncio.sleep(0)
