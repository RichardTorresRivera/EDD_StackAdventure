import asyncio
import pygame
import os
import sys
import config
from common.utils import mostrar_indicador_mouse
from common.save_manager import cargar_partida
from Menu.level import main_level
from Menu.mapa import main_mapa


def manejar_eventos_play(estado, buttons, aviso_carga, partida_cargada):
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            # Click izquierdo del raton
            if event.button == 1:
                mouse_pos = event.pos
                # Boton nuevo
                if buttons[0].collidepoint(mouse_pos):
                    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                    print("Mostrando levels")
                    estado[8] = set()
                    estado[0] = config.SCREEN_LEVEL
                # Boton cargar
                elif buttons[1].collidepoint(mouse_pos):
                    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                    datos = cargar_partida()
                    if datos is not None:
                        print("Cargando partida guardada:", datos)
                        estado[8] = set(datos["niveles_completados"])
                        partida_cargada["datos"] = datos
                        estado[0] = config.SCREEN_MAPA
                    else:
                        print("No hay partida guardada")
                        aviso_carga["texto"] = "No hay partida guardada"
                        aviso_carga["hasta"] = pygame.time.get_ticks() + 2200
                # Boton volver
                elif buttons[2].collidepoint(mouse_pos):
                    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                    estado[0] = config.SCREEN_INICIO


def dibujar_play(screen, fondo, aviso_carga=None, aviso_font=None):
    screen.blit(fondo, (0, 0))
    if aviso_carga and aviso_font and aviso_carga["texto"] and pygame.time.get_ticks() < aviso_carga["hasta"]:
        text_surf = aviso_font.render(aviso_carga["texto"], True, (255, 235, 130))
        text_rect = text_surf.get_rect(center=(config.ANCHO_VENTANA // 2, 610))
        bg_rect = text_rect.inflate(28, 14)
        bg_surf = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
        pygame.draw.rect(bg_surf, (20, 18, 48, 220), bg_surf.get_rect(), border_radius=8)
        pygame.draw.rect(bg_surf, (255, 220, 100), bg_surf.get_rect(), 2, border_radius=8)
        screen.blit(bg_surf, bg_rect.topleft)
        screen.blit(text_surf, text_rect)
    pygame.display.flip()


async def main_play(screen, reloj, estado):
    # Botones
    boton_nuevo = pygame.Rect(535, 275, 210, 85)
    boton_cargar = pygame.Rect(535, 375, 210, 85)
    boton_volver = pygame.Rect(535, 475, 210, 85)
    buttons_game = [boton_nuevo, boton_cargar, boton_volver]
    # Imagen
    img_game_path = os.path.join(config.MENU_DIR, "game.png")
    img_game = pygame.image.load(img_game_path)
    aviso_font = pygame.font.Font(os.path.join(config.FONTS_DIR, "minecraft.ttf"), 24)
    aviso_carga = {"texto": "", "hasta": 0}
    partida_cargada = {"datos": None}
    # Bucle principal
    run_game = True
    while run_game:
        if estado[0] == config.SCREEN_PLAY:
            manejar_eventos_play(estado, buttons_game, aviso_carga, partida_cargada)
            mostrar_indicador_mouse(buttons_game)
            dibujar_play(screen, img_game, aviso_carga, aviso_font)
        elif estado[0] == config.SCREEN_INICIO:
            run_game = False
        elif estado[0] == config.SCREEN_LEVEL:
            await main_level(screen, reloj, estado)
        elif estado[0] == config.SCREEN_MAPA and partida_cargada["datos"] is not None:
            datos = partida_cargada["datos"]
            partida_cargada["datos"] = None
            await main_mapa(screen, reloj, estado, [datos["dificultad"]], datos_guardados=datos)
        reloj.tick(config.FPS)
        await asyncio.sleep(0)
