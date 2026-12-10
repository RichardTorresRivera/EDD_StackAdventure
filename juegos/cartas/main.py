import asyncio
import pygame
import random
import sys
import os
import config
from Menu.paneles.panel_pause import main_panel_pause
from Menu.paneles.panel_book import main_panel_book
from common.utils import mensaje_final
from common.colores import *
from common.pause_button import cargar_boton_pausa, dibujar_boton_pausa, manejar_eventos_boton_pausa
from common.help_button import cargar_boton_help, dibujar_boton_help, manejar_eventos_boton_help

# Definición de las Listas Enlazadas
class Nodo:
    def __init__(self, valor, imagen):
        self.valor = valor
        self.imagen = imagen
        self.siguiente = None

class ListaEnlazada:
    def __init__(self):
        self.cabeza = None

    def agregar(self, valor, imagen):
        if not self.cabeza:
            self.cabeza = Nodo(valor, imagen)
        else:
            actual = self.cabeza
            while actual.siguiente:
                actual = actual.siguiente
            actual.siguiente = Nodo(valor, imagen)

    def mostrar(self):
        elementos = []
        actual = self.cabeza
        while actual:
            elementos.append(actual)
            actual = actual.siguiente
        return elementos

    def ordenar(self):
        if not self.cabeza or not self.cabeza.siguiente:
            return

        actual = self.cabeza
        while actual:
            siguiente = actual.siguiente
            while siguiente:
                if actual.valor > siguiente.valor:
                    actual.valor, siguiente.valor = siguiente.valor, actual.valor
                    actual.imagen, siguiente.imagen = siguiente.imagen, actual.imagen
                siguiente = siguiente.siguiente
            actual = actual.siguiente

# Funciones del Juego
def crear_cartas(nivel):
    cartas_info = [
        [("Semilla", "Semilla.png"), ("Planta", "Planta.png"), ("Flor", "Flor.png")],
        [("Nube", "Nube.png"), ("Relámpago", "Relámpago.png"), ("Lluvia", "Lluvia.png"), ("Sol", "Sol.png"), ("Arcoíris", "Arcoiris.png")],
        [("Héroe", "Héroe.png"), ("Casa", "Casa.png"), ("Brujo", "Brujo.png"), ("Pregunta", "Pregunta.png"), ("Check", "Check.png"), ("Llave", "Llave.png"), ("Puerta", "Puerta.png")]
    ]
    cartas = cartas_info[nivel[0] - 1]  # Ajuste aquí para usar nivel-1 como índice
    random.shuffle(cartas)
    lista_enlazada = ListaEnlazada()
    for valor, imagen in cartas:
        lista_enlazada.agregar(valor, imagen)

    return lista_enlazada

def mostrar_mensaje_pantalla(screen, imagen):
    screen.blit(imagen, (0,0))

async def esperar_enter():
    esperando = True
    while esperando:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    esperando = False
                elif event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
        await asyncio.sleep(0)

def manejar_eventos(cartas, mouse_pos, dragging, selected_card, boton_pausa, boton_book, estado):
    for event in pygame.event.get():
        manejar_eventos_boton_pausa(event, estado, boton_pausa)
        manejar_eventos_boton_help(event, estado, boton_book)
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            for carta in cartas:
                if carta["rect"].collidepoint(mouse_pos):
                    dragging = True
                    selected_card = carta
                    break
        elif event.type == pygame.MOUSEBUTTONUP:
            dragging = False
            selected_card = None
        elif event.type == pygame.MOUSEMOTION and dragging:
            selected_card["rect"].center = event.pos

    return dragging, selected_card

def verificar_orden(cartas, nivel):
    orden_correcto = [
        ["Semilla", "Planta", "Flor"],
        ["Nube", "Relámpago", "Lluvia", "Sol", "Arcoíris"],
        ["Héroe", "Casa", "Brujo", "Pregunta", "Check", "Llave", "Puerta"]
    ]
    for i, carta in enumerate(cartas):
        if carta["valor"] != orden_correcto[nivel[0] - 1][i]:  # Ajuste aquí para usar nivel-1 como índice
            return False
    return True

async def jugar_nivel(screen, font, nivel, fondo_img, estado, reloj):
    screen.blit(fondo_img, (0, 0))
    frases = [
        pygame.image.load(os.path.join(config.CARTAS_DIR, "planta.png")),
        pygame.image.load(os.path.join(config.CARTAS_DIR, "arcoiris.png")),
        pygame.image.load(os.path.join(config.CARTAS_DIR, "llave.png"))
    ]
    #mostrar_mensaje_pantalla(screen, font, frases[nivel - 1]) # Ajuste aquí para usar nivel-1 como índice
    imagen = frases[nivel[0] - 1]
    mostrar_mensaje_pantalla(screen, imagen)

    cartas = crear_cartas(nivel)
    cartas_desordenadas = cartas.mostrar()
    cartas_pos_y = 300
    
    carta_imgs = []
    num_cartas = len(cartas_desordenadas)
    total_ancho_cartas = num_cartas * 100
    inicio_x = (1200 - total_ancho_cartas) // 2

    for i, carta in enumerate(cartas_desordenadas):
        imagen = pygame.image.load(os.path.join(config.CARTASIN_DIR, "recursos", carta.imagen)).convert_alpha()
        imagen = pygame.transform.scale(imagen, (100, 150))
        rect = imagen.get_rect(topleft=(inicio_x + i * 100, cartas_pos_y))
        carta_imgs.append({"img": imagen, "rect": rect, "valor": carta.valor})
    # Cargar imagen y rectangulo del boton pause y help
    img_boton_pausa, boton_pausa = cargar_boton_pausa()
    img_boton_book, boton_book = cargar_boton_help()

    dragging = False
    selected_card = None
    nivel_completado = False
    ruta_fuente = os.path.join(config.FONTS_DIR, "minecraft.ttf")
    fuente = pygame.font.Font(ruta_fuente, 45)
    estado[0] = config.SCREEN_PANEL_BOOK
    while not nivel_completado:
        if estado[0] == config.SCREEN_GAME:
            screen.blit(fondo_img, (0, 0))
            imagen = frases[nivel[0] - 1]
            mostrar_mensaje_pantalla(screen, imagen) # Ajuste aquí para usar nivel-1 como índice
            
            mouse_pos = pygame.mouse.get_pos()
            dragging, selected_card = manejar_eventos(carta_imgs, mouse_pos, dragging, selected_card, boton_pausa, boton_book, estado)
            
            for carta in carta_imgs:
                screen.blit(carta["img"], carta["rect"])
            
            # Dibujar boton pausa y help
            dibujar_boton_pausa(screen, img_boton_pausa)
            dibujar_boton_help(screen, img_boton_book)
            mouse_pos = pygame.mouse.get_pos()
            if boton_pausa.collidepoint(mouse_pos):
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)
            elif boton_book.collidepoint(mouse_pos):
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)
            else:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
            pygame.display.flip()
            
            keys = pygame.key.get_pressed()
            if keys[pygame.K_RETURN]:
                carta_imgs.sort(key=lambda x: x["rect"].x)
                if verificar_orden(carta_imgs, nivel):
                    nivel_completado = True
                    if nivel_completado is True:
                        await mensaje_final(screen, "¡Felicidades! Has completado el nivel$Puedes avanzar al siguiente desafio", GOLD, reloj, fuente)
                        estado[0] = config.SCREEN_MAPA
                        print("FELICIDADES")
                        estado[8].add("cartas")
        elif estado[0] == config.SCREEN_PANEL_PAUSE:
            await main_panel_pause(screen, reloj, estado)
        elif estado[0] == config.SCREEN_PANEL_BOOK:
            await main_panel_book(screen, reloj, estado)
        elif estado[0] == config.SCREEN_MAPA:
            nivel_completado = True
        reloj.tick(config.FPS)
        await asyncio.sleep(0)

async def main_cartas(screen, reloj, estado, dificultad):
    # Ambiente
    pygame.mixer.music.load(os.path.join(config.SOUNDTRACK_DIR, 'Cartas - Hungarian Dance No.5.ogg'))
    pygame.mixer.music.play(-1)
    
    fondo_img = pygame.image.load(os.path.join(config.FONDOS_DIR, 'cartasHD.png')).convert()
    fondo_img = pygame.transform.scale(fondo_img, (1280, 720))
    
    font = pygame.font.Font(None, 36)
    
    await jugar_nivel(screen, font, dificultad, fondo_img, estado, reloj)

if __name__ == "__main__":
    asyncio.run(main_cartas(pygame.display.set_mode((1280, 720)), pygame.time.Clock(), [0], [1]))
