import asyncio
from collections import deque
import os
import random
import string
import sys
import pygame
import config
from Menu.paneles.panel_pause import main_panel_pause
from Menu.paneles.panel_book import main_panel_book
from common.colores import *
from common.pause_button import cargar_boton_pausa, dibujar_boton_pausa, manejar_eventos_boton_pausa
from common.help_button import cargar_boton_help, dibujar_boton_help, manejar_eventos_boton_help


class Cola:
    """Estructura de datos Cola (FIFO: First In, First Out)."""

    def __init__(self, elementos_iniciales=None):
        self._datos = deque(elementos_iniciales or [])

    def encolar(self, elemento):
        """Agrega un elemento al final de la cola."""
        self._datos.append(elemento)

    def desencolar(self):
        """Retira y devuelve el elemento del frente de la cola."""
        if self.esta_vacia():
            return None
        return self._datos.popleft()

    def frente(self):
        """Devuelve el elemento del frente sin retirarlo."""
        if self.esta_vacia():
            return None
        return self._datos[0]

    def rotar_al_final(self):
        """Desencola el elemento del frente y lo vuelve a encolar al final."""
        if len(self._datos) > 1:
            self.encolar(self.desencolar())
            return True
        return False

    def esta_vacia(self):
        return len(self._datos) == 0

    def elementos(self):
        return list(self._datos)

    def __len__(self):
        return len(self._datos)


# Coordenadas exactas de las 6 jaulas en assets/images/fondos/palabrasHD.png (1280x720)
CAGE_RECTS = [
    pygame.Rect(104, 132, 128, 148),
    pygame.Rect(296, 20, 128, 148),
    pygame.Rect(476, 128, 132, 148),
    pygame.Rect(704, 24, 128, 148),
    pygame.Rect(884, 140, 128, 148),
    pygame.Rect(1076, 32, 132, 148),
]

# Metadatos de los contenedores de palabras en assets/images/contenedores/palabras/
CONTAINER_SPECS = {
    4: {
        "filename": "Palabra Pila o Cola.png",
        "scale": 1.0,
        "bar_y": (140, 155),
        "slots": [(43, 106), (123, 186), (203, 266), (283, 346)],
    },
    5: {
        "filename": "Palabra Grafo o Arbol.png",
        "scale": 1.5,
        "bar_y": (89, 98),
        "slots": [(29, 68), (79, 118), (129, 168), (179, 218), (229, 268)],
    },
    13: {
        "filename": "Palabra Lista Enlazada.png",
        "scale": 1.45,
        "bar_y": (90, 99),
        "slots": [
            (27, 66), (77, 116), (127, 166), (177, 216), (227, 266),
            (307, 346), (357, 396), (407, 446), (457, 496), (507, 546),
            (557, 596), (607, 646), (657, 696),
        ],
    },
}


class CompleteWordsPuzzle:
    def __init__(self, screen, nivel, estado=None):
        self.screen = screen
        self.nivel = nivel
        self.estado = estado
        self.word_list = self.obtener_palabras()
        self.words_guessed = []
        self.lives = 3
        self.waiting_for_key = False
        self.message = ""
        self.final_message = False

        # Fuentes pixel-art consistentes con el juego
        font_path = os.path.join(config.FONTS_DIR, "minecraft.ttf")
        self.letter_font = pygame.font.Font(font_path, 52)
        self.slot_font_large = pygame.font.Font(font_path, 50)
        self.slot_font_small = pygame.font.Font(font_path, 38)
        self.ui_font = pygame.font.Font(font_path, 26)
        self.small_font = pygame.font.Font(font_path, 22)
        self.badge_font = pygame.font.Font(font_path, 18)

        # Recursos graficos de jaula y contenedores de palabra
        contenedores_dir = os.path.join(config.IMAGES_DIR, "contenedores", "palabras")
        jaula_raw = pygame.image.load(os.path.join(contenedores_dir, "jaula.png")).convert_alpha()
        self.jaula_imgs = [
            pygame.transform.smoothscale(jaula_raw, (rect.width, rect.height))
            for rect in CAGE_RECTS
        ]

        self.containers = {}
        for length, spec in CONTAINER_SPECS.items():
            raw_img = pygame.image.load(os.path.join(contenedores_dir, spec["filename"])).convert_alpha()
            scale = spec["scale"]
            scaled_size = (int(raw_img.get_width() * scale), int(raw_img.get_height() * scale))
            scaled_img = pygame.transform.smoothscale(raw_img, scaled_size)
            self.containers[length] = {
                "image": scaled_img,
                "scale": scale,
                "bar_y": spec["bar_y"],
                "slots": spec["slots"],
            }

        # Zona/boton para enviar la letra del frente al final de la cola (FIFO)
        self.requeue_rect = pygame.Rect(
            screen.get_width() // 2 - 210,
            screen.get_height() - 68,
            420,
            48,
        )

        # Estado de arrastre (drag & drop) y retroalimentacion
        self.cola_letras = Cola()
        self.dragging = False
        self.drag_letter = None
        self.drag_pos = (0, 0)
        self.feedback_text = "Arrastra la letra del FRENTE (Jaula 1) a su espacio."
        self.feedback_color = (255, 235, 140)
        self.feedback_until = 0

        self.current_word = ""
        self.guesses = []
        self.attempts = 6
        self.container_rect = pygame.Rect(0, 0, 0, 0)
        self.slot_rects = []

        self.reset_puzzle()

    def _nivel_valor(self):
        if isinstance(self.nivel, (list, tuple)) and self.nivel:
            return self.nivel[0]
        return self.nivel

    def obtener_palabras(self):
        palabras = {
            1: ["PILA", "COLA", "ARBOL"],
            2: ["PILA", "COLA", "ARBOL", "GRAFO"],
            3: ["PILA", "COLA", "ARBOL", "GRAFO", "LISTAENLAZADA"],
        }
        return palabras.get(self._nivel_valor(), palabras[1])

    def set_feedback(self, text, color=(255, 235, 140), duration_ms=2600):
        self.feedback_text = text
        self.feedback_color = color
        self.feedback_until = pygame.time.get_ticks() + duration_ms

    def _build_word_layout(self):
        length = len(self.current_word)
        container = self.containers.get(length)
        center_x = self.screen.get_width() // 2
        center_y = 528

        self.slot_rects = []
        if container:
            img = container["image"]
            self.container_rect = img.get_rect(center=(center_x, center_y))
            scale = container["scale"]
            bar_top = int(container["bar_y"][0] * scale)
            bar_bottom = int(container["bar_y"][1] * scale)
            slot_top = max(14, bar_top - int(72 * scale))
            slot_height = (bar_bottom - slot_top) + 12

            for x0, x1 in container["slots"]:
                sx = self.container_rect.left + int(x0 * scale)
                sw = int((x1 - x0) * scale)
                sy = self.container_rect.top + slot_top
                self.slot_rects.append(pygame.Rect(sx, sy, sw, slot_height))
        else:
            # Respaldo generico si se agrega una palabra de otra longitud
            slot_w, slot_h, gap = 58, 86, 12
            total_w = length * slot_w + (length - 1) * gap
            start_x = center_x - total_w // 2
            top_y = center_y - slot_h // 2
            self.container_rect = pygame.Rect(start_x - 24, top_y - 24, total_w + 48, slot_h + 48)
            for i in range(length):
                self.slot_rects.append(pygame.Rect(start_x + i * (slot_w + gap), top_y, slot_w, slot_h))

    def _preparar_cola_letras(self):
        faltantes = [
            self.current_word[i]
            for i, ch in enumerate(self.guesses)
            if ch == "_"
        ]
        # Agregar letras distractoras para llenar al menos las 6 jaulas
        pool_distractores = [c for c in string.ascii_uppercase if c not in self.current_word]
        num_distractores = max(2, len(CAGE_RECTS) - len(faltantes))
        num_distractores = min(num_distractores, len(pool_distractores))
        distractores = random.sample(pool_distractores, num_distractores)

        letras_cola = faltantes + distractores
        random.shuffle(letras_cola)
        self.cola_letras = Cola(letras_cola)

    def reset_puzzle(self):
        self.dragging = False
        self.drag_letter = None
        if len(self.words_guessed) < len(self.word_list):
            remaining_words = [word for word in self.word_list if word not in self.words_guessed]
            self.current_word = random.choice(remaining_words)
            self.guesses = ["_"] * len(self.current_word)
            self.reveal_letters()
            self.attempts = 6
            self._build_word_layout()
            self._preparar_cola_letras()
            self.set_feedback("Arrastra la letra del FRENTE (Jaula 1) a su espacio.", (255, 235, 140), 4000)
        else:
            self._marcar_victoria()

    def _marcar_victoria(self):
        if self.estado is not None and len(self.estado) > 8 and isinstance(self.estado[8], set):
            self.estado[8].add("palabras")
        self.final_message = True
        self.message = [
            "¡Has liberado y completado todas las palabras!",
            "Las palabras agradecen y te revelan el siguiente",
            "camino: un campo minado (Buscaminas) cercano.",
            "",
            "Presiona 1 para reiniciar el nivel",
            "Presiona 2 o ENTER para volver al mapa",
        ]
        self.waiting_for_key = True

    def reveal_letters(self):
        # Revelar aproximadamente la mitad de las letras dejando al menos 2 ocultas
        num_reveal = max(1, min(len(self.current_word) // 2, len(self.current_word) - 2))
        letters_to_reveal = random.sample(range(len(self.current_word)), num_reveal)
        for index in letters_to_reveal:
            self.guesses[index] = self.current_word[index]

    def _rotar_cola(self):
        if self.cola_letras.rotar_al_final():
            self.set_feedback("FIFO: letra del frente enviada al final de la cola.", (140, 220, 255))
        else:
            self.set_feedback("Solo queda una letra en la cola.", (255, 210, 140))

    def _intentar_colocar_en_slot(self, slot_idx, letter):
        if self.guesses[slot_idx] != "_":
            self.set_feedback("Ese espacio ya esta completo.", (255, 200, 120))
            return

        if self.current_word[slot_idx] == letter:
            # Desencolar del frente de la cola (FIFO) y colocar en la palabra
            self.cola_letras.desencolar()
            self.guesses[slot_idx] = letter
            self.set_feedback(f"¡Correcto! '{letter}' liberada del frente de la cola.", (130, 255, 150))

            if "_" not in self.guesses:
                self.words_guessed.append(self.current_word)
                if len(self.words_guessed) == len(self.word_list):
                    self._marcar_victoria()
                else:
                    self.message = [
                        f"¡Palabra '{self.current_word}' completada!",
                        "",
                        "Presiona cualquier tecla o haz clic para continuar.",
                    ]
                    self.waiting_for_key = True
        else:
            self.attempts -= 1
            self.set_feedback(
                f"'{letter}' no va en la posicion {slot_idx + 1}. (-1 intento)",
                (255, 120, 120),
            )
            if self.attempts <= 0:
                self.lives -= 1
                if self.lives <= 0:
                    self.message = [
                        "¡Has perdido todas tus vidas!",
                        "",
                        "Presiona cualquier tecla o haz clic para reiniciar.",
                    ]
                    self.lives = 3
                    self.words_guessed = []
                else:
                    self.message = [
                        f"¡Sin intentos! Vidas restantes: {self.lives}.",
                        "",
                        "Presiona cualquier tecla o haz clic para reintentar.",
                    ]
                self.waiting_for_key = True

    def is_hovering_interactive(self, mouse_pos):
        if self.waiting_for_key:
            return False
        if self.dragging:
            return True
        if not self.cola_letras.esta_vacia() and CAGE_RECTS[0].collidepoint(mouse_pos):
            return True
        if self.requeue_rect.collidepoint(mouse_pos):
            return True
        return False

    def handle_events(self, event):
        if self.waiting_for_key:
            if event.type == pygame.KEYDOWN:
                if self.final_message:
                    if event.key == pygame.K_1:
                        self.message = ""
                        self.final_message = False
                        self.waiting_for_key = False
                        self.words_guessed = []
                        self.lives = 3
                        self.reset_puzzle()
                    elif event.key in (pygame.K_2, pygame.K_RETURN):
                        return True
                else:
                    self.message = ""
                    self.waiting_for_key = False
                    self.reset_puzzle()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not self.final_message:
                self.message = ""
                self.waiting_for_key = False
                self.reset_puzzle()
            return False

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_SPACE, pygame.K_r) and not self.dragging:
                self._rotar_cola()

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if not self.cola_letras.esta_vacia() and CAGE_RECTS[0].collidepoint(pos):
                self.dragging = True
                self.drag_letter = self.cola_letras.frente()
                self.drag_pos = pos
            elif self.requeue_rect.collidepoint(pos):
                self._rotar_cola()
            else:
                visibles = min(len(self.cola_letras), len(CAGE_RECTS))
                for idx in range(1, visibles):
                    if CAGE_RECTS[idx].collidepoint(pos):
                        self.set_feedback(
                            "Regla FIFO: solo puedes liberar la letra del FRENTE (Jaula 1).",
                            (255, 175, 100),
                        )
                        break

        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                self.drag_pos = event.pos

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.dragging:
                pos = event.pos
                letter = self.drag_letter
                self.dragging = False
                self.drag_letter = None

                # Verificar si se solto en la zona de re-encolar al final
                if self.requeue_rect.collidepoint(pos):
                    self._rotar_cola()
                    return False

                # Verificar si se solto sobre algun espacio del contenedor de la palabra
                for idx, rect in enumerate(self.slot_rects):
                    if rect.inflate(10, 14).collidepoint(pos):
                        self._intentar_colocar_en_slot(idx, letter)
                        return False

        return False

    def _draw_cages(self, mouse_pos):
        elementos = self.cola_letras.elementos()
        visibles = elementos[:len(CAGE_RECTS)]

        for idx, cage_rect in enumerate(CAGE_RECTS):
            is_front = (idx == 0)
            has_letter = idx < len(visibles)
            being_dragged = is_front and self.dragging

            # Resaltar la jaula del FRENTE (unica que puede desencolarse en FIFO)
            if is_front and has_letter:
                glow_color = (255, 220, 80) if (cage_rect.collidepoint(mouse_pos) or self.dragging) else (100, 220, 255)
                pygame.draw.rect(self.screen, glow_color, cage_rect.inflate(10, 10), 4, border_radius=8)

            # Dibujar la letra atrapada dentro de la jaula
            if has_letter and not being_dragged:
                letter = visibles[idx]
                letter_color = (255, 240, 120) if is_front else (235, 235, 245)
                cx = cage_rect.centerx
                cy = cage_rect.centery + 12

                # Fondo circular oscuro sutil para alta legibilidad detras de los barrotes
                badge_surf = pygame.Surface((64, 64), pygame.SRCALPHA)
                pygame.draw.circle(badge_surf, (20, 18, 52, 200), (32, 32), 30)
                self.screen.blit(badge_surf, (cx - 32, cy - 32))

                letter_surf = self.letter_font.render(letter, True, letter_color)
                letter_rect = letter_surf.get_rect(center=(cx, cy))
                self.screen.blit(letter_surf, letter_rect)

                # Superponer los barrotes de jaula.png para efecto de letra encerrada
                self.screen.blit(self.jaula_imgs[idx], cage_rect.topleft)

            # Etiqueta de posicion en la cola debajo de cada jaula
            if is_front:
                tag_text = "1: FRENTE"
                tag_color = (255, 225, 95)
            elif idx == min(len(visibles) - 1, len(CAGE_RECTS) - 1) and len(elementos) <= len(CAGE_RECTS):
                tag_text = f"{idx + 1}: FINAL"
                tag_color = (170, 210, 255)
            else:
                tag_text = f"{idx + 1}"
                tag_color = (195, 195, 220)

            tag_surf = self.badge_font.render(tag_text, True, tag_color)
            tag_bg = pygame.Rect(0, 0, tag_surf.get_width() + 14, tag_surf.get_height() + 6)
            tag_bg.center = (cage_rect.centerx, cage_rect.bottom + 18)
            pygame.draw.rect(self.screen, (22, 20, 56), tag_bg, border_radius=5)
            pygame.draw.rect(self.screen, tag_color, tag_bg, 1, border_radius=5)
            self.screen.blit(tag_surf, tag_surf.get_rect(center=tag_bg.center))

        # Indicar si hay mas letras esperando en la cola (ej. LISTAENLAZADA)
        en_espera = max(0, len(elementos) - len(CAGE_RECTS))
        if en_espera > 0:
            extra_surf = self.badge_font.render(f"+{en_espera} en cola", True, (180, 235, 255))
            extra_rect = extra_surf.get_rect(topright=(self.screen.get_width() - 28, 192))
            bg_rect = extra_rect.inflate(16, 10)
            pygame.draw.rect(self.screen, (22, 20, 56), bg_rect, border_radius=6)
            pygame.draw.rect(self.screen, (120, 200, 255), bg_rect, 2, border_radius=6)
            self.screen.blit(extra_surf, extra_rect)

    def _draw_word_container(self, mouse_pos):
        length = len(self.current_word)
        container = self.containers.get(length)
        if container:
            self.screen.blit(container["image"], self.container_rect.topleft)
        else:
            pygame.draw.rect(self.screen, (25, 15, 95), self.container_rect, border_radius=8)
            pygame.draw.rect(self.screen, (175, 160, 180), self.container_rect, 5, border_radius=8)

        slot_font = self.slot_font_small if length > 6 else self.slot_font_large

        for idx, rect in enumerate(self.slot_rects):
            ch = self.guesses[idx]
            hovered = self.dragging and rect.inflate(10, 14).collidepoint(mouse_pos)

            if ch == "_" and hovered:
                highlight = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
                highlight.fill((255, 230, 100, 75))
                self.screen.blit(highlight, rect.topleft)
                pygame.draw.rect(self.screen, (255, 230, 100), rect, 3, border_radius=4)
            elif ch != "_":
                letter_surf = slot_font.render(ch, True, (255, 255, 255))
                letter_rect = letter_surf.get_rect(center=(rect.centerx, rect.centery - 4))
                self.screen.blit(letter_surf, letter_rect)

    def _draw_requeue_zone(self, mouse_pos):
        hovered = self.requeue_rect.collidepoint(mouse_pos)
        if self.dragging and hovered:
            bg_color = (55, 110, 150)
            border_color = (255, 230, 100)
        elif hovered:
            bg_color = (42, 62, 115)
            border_color = (150, 220, 255)
        else:
            bg_color = (28, 36, 78)
            border_color = (115, 165, 220)

        pygame.draw.rect(self.screen, bg_color, self.requeue_rect, border_radius=8)
        pygame.draw.rect(self.screen, border_color, self.requeue_rect, 2, border_radius=8)

        label = "Soltar aqui o clic: Enviar al final (ESPACIO)"
        label_surf = self.badge_font.render(label, True, (235, 245, 255))
        self.screen.blit(label_surf, label_surf.get_rect(center=self.requeue_rect.center))

    def _draw_hud(self):
        hud_rect = pygame.Rect(16, 14, 248, 102)
        hud_surf = pygame.Surface((hud_rect.width, hud_rect.height), pygame.SRCALPHA)
        pygame.draw.rect(hud_surf, (18, 16, 48, 210), hud_surf.get_rect(), border_radius=8)
        pygame.draw.rect(hud_surf, (130, 150, 210), hud_surf.get_rect(), 2, border_radius=8)
        self.screen.blit(hud_surf, hud_rect.topleft)

        attempts_text = self.small_font.render(f"Intentos: {self.attempts}", True, (255, 255, 255))
        lives_text = self.small_font.render(f"Vidas: {self.lives}", True, (255, 170, 170))
        progress_text = self.small_font.render(
            f"Palabras: {len(self.words_guessed)}/{len(self.word_list)}",
            True,
            (165, 235, 185),
        )
        self.screen.blit(attempts_text, (28, 22))
        self.screen.blit(lives_text, (28, 52))
        self.screen.blit(progress_text, (28, 82))

        # Barra de retroalimentacion en la zona media
        if self.feedback_text and (self.feedback_until == 0 or pygame.time.get_ticks() <= self.feedback_until):
            fb_surf = self.small_font.render(self.feedback_text, True, self.feedback_color)
            fb_rect = fb_surf.get_rect(center=(self.screen.get_width() // 2, 392))
            bg_rect = fb_rect.inflate(24, 12)
            bg_surf = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
            pygame.draw.rect(bg_surf, (18, 16, 48, 200), bg_surf.get_rect(), border_radius=6)
            self.screen.blit(bg_surf, bg_rect.topleft)
            self.screen.blit(fb_surf, fb_rect)

    def _draw_dragged_letter(self):
        if not self.dragging or not self.drag_letter:
            return
        x, y = self.drag_pos
        tile = pygame.Rect(0, 0, 70, 70)
        tile.center = (x, y)
        pygame.draw.rect(self.screen, (40, 32, 100), tile, border_radius=10)
        pygame.draw.rect(self.screen, (255, 225, 95), tile, 3, border_radius=10)
        letter_surf = self.letter_font.render(self.drag_letter, True, (255, 245, 140))
        self.screen.blit(letter_surf, letter_surf.get_rect(center=tile.center))

    def _draw_message_overlay(self):
        overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        overlay.fill((10, 10, 30, 210))
        self.screen.blit(overlay, (0, 0))

        lines = self.message if isinstance(self.message, list) else [self.message]
        panel_w = 840
        panel_h = max(220, len(lines) * 42 + 80)
        panel_rect = pygame.Rect(0, 0, panel_w, panel_h)
        panel_rect.center = (self.screen.get_width() // 2, self.screen.get_height() // 2)

        pygame.draw.rect(self.screen, (28, 24, 70), panel_rect, border_radius=12)
        pygame.draw.rect(self.screen, (255, 225, 110), panel_rect, 3, border_radius=12)

        y_offset = panel_rect.top + 42
        for line in lines:
            text_surf = self.ui_font.render(line, True, (255, 255, 255))
            self.screen.blit(text_surf, text_surf.get_rect(centerx=panel_rect.centerx, top=y_offset))
            y_offset += 42

    def draw(self):
        mouse_pos = pygame.mouse.get_pos()
        self._draw_cages(mouse_pos)
        self._draw_hud()
        self._draw_word_container(mouse_pos)
        self._draw_requeue_zone(mouse_pos)
        self._draw_dragged_letter()

        if self.message:
            self._draw_message_overlay()


async def main_palabras(screen, reloj, estado, dificultad):
    pygame.mixer.music.load(os.path.join(config.SOUNDTRACK_DIR, 'Contar Palabras - Words.ogg'))
    pygame.mixer.music.play(-1)

    fondo_img = pygame.image.load(os.path.join(config.FONDOS_DIR, 'palabrasHD.png')).convert()
    fondo_img = pygame.transform.scale(fondo_img, (screen.get_width(), screen.get_height()))

    juego = CompleteWordsPuzzle(screen, dificultad, estado)
    # Cargar imagen y rectangulo del boton pause y help
    img_boton_pausa, boton_pausa = cargar_boton_pausa()
    img_boton_book, boton_book = cargar_boton_help()
    estado[0] = config.SCREEN_PANEL_BOOK
    running = True
    while running:
        if estado[0] == config.SCREEN_GAME:
            for event in pygame.event.get():
                manejar_eventos_boton_pausa(event, estado, boton_pausa)
                manejar_eventos_boton_help(event, estado, boton_book)
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if juego.handle_events(event):
                    running = False

            screen.blit(fondo_img, (0, 0))
            juego.draw()
            # Dibujar boton pausa y help
            dibujar_boton_pausa(screen, img_boton_pausa)
            dibujar_boton_help(screen, img_boton_book)
            mouse_pos = pygame.mouse.get_pos()
            if boton_pausa.collidepoint(mouse_pos) or boton_book.collidepoint(mouse_pos) or juego.is_hovering_interactive(mouse_pos):
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)
            else:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
            pygame.display.flip()
        elif estado[0] == config.SCREEN_PANEL_PAUSE:
            await main_panel_pause(screen, reloj, estado)
        elif estado[0] == config.SCREEN_PANEL_BOOK:
            await main_panel_book(screen, reloj, estado)
        elif estado[0] == config.SCREEN_MAPA:
            running = False
        reloj.tick(config.FPS)
        await asyncio.sleep(0)

    estado[0] = config.SCREEN_MAPA


if __name__ == "__main__":
    pygame.init()
    asyncio.run(main_palabras(pygame.display.set_mode((1280, 720)), pygame.time.Clock(), [config.SCREEN_GAME], [1]))
