import pygame
import sys
import random
import math

# REGISTRO CENTRALIZADO DE PROPIEDADES DE BLOQUES
DEFINICION_BLOQUES = {
    'pasto':  {'tipo': 'solido', 'subtipo': 'normal',    'color': (46, 125, 50),   'nombre': 'PASTO'},
    'tierra': {'tipo': 'solido', 'subtipo': 'normal',    'color': (109, 76, 65),   'nombre': 'TIERRA'},
    'piedra': {'tipo': 'solido', 'subtipo': 'normal',    'color': (75, 75, 75),    'nombre': 'PIEDRA'},
    'madera': {'tipo': 'solido', 'subtipo': 'normal',    'color': (141, 110, 99),  'nombre': 'MADERA'},
    'hojas':  {'tipo': 'solido', 'subtipo': 'normal',    'color': (56, 142, 60),   'nombre': 'HOJAS'},
    'lana':   {'tipo': 'solido', 'subtipo': 'lana',      'color': (236, 240, 241), 'nombre': 'LANA'},
    'arena':  {'tipo': 'solido', 'subtipo': 'inestable', 'color': (241, 196, 15),  'nombre': 'ARENA', 'textura': 'arena'},
    'grava':  {'tipo': 'solido', 'subtipo': 'inestable', 'color': (125, 125, 125), 'nombre': 'GRAVA', 'textura': 'grava'},
    'agua':   {'tipo': 'fluido', 'subtipo': 'fluido',    'color': (41, 128, 185),  'nombre': 'AGUA',  'nivel_max': 3},
    'lava':   {'tipo': 'fluido', 'subtipo': 'fluido',    'color': (230, 126, 34),  'nombre': 'LAVA',  'nivel_max': 2},
    'semilla':{'tipo': 'flora',  'subtipo': 'planta',    'color': (139, 195, 74),  'nombre': 'SEMILLA'}
}

KEYS_MATERIALES = list(DEFINICION_BLOQUES.keys())


class ElementoUI:
    def __init__(self, x, y, ancho, alto):
        self.x = x
        self.y = y
        self.ancho = ancho
        self.alto = alto
        self.visible = True

    def verificar_toque(self, tx, ty):
        if not self.visible:
            return False
        return self.x <= tx <= self.x + self.ancho and self.y <= ty <= self.y + self.alto


class BotonTactil(ElementoUI):
    def __init__(self, x, y, ancho, alto, texto, color_base, color_texto):
        super().__init__(x, y, ancho, alto)
        self.texto = texto
        self.color_base = color_base
        self.color_texto = color_texto
        # USAMOS FUENTE POR DEFECTO PARA EVITAR CRASHES
        pygame.font.init()
        self.fuente = pygame.font.Font(None, 28)

    def dibujar(self, superficie):
        if not self.visible:
            return
        pygame.draw.rect(superficie, self.color_base, (self.x, self.y, self.ancho, self.alto), border_radius=12)
        pygame.draw.rect(superficie, (255, 255, 255), (self.x, self.y, self.ancho, self.alto), 3, border_radius=12)
        
        txt_surface = self.fuente.render(self.texto, True, self.color_texto)
        txt_rect = txt_surface.get_rect(center=(self.x + self.ancho // 2, self.y + self.alto // 2))
        superficie.blit(txt_surface, txt_rect)


class MenuInventario(ElementoUI):
    def __init__(self, centro_x, centro_y, definiciones, llaves):
        self.columnas = 4
        self.tam_casilla = 85
        self.margen = 15
        self.definiciones = definiciones
        self.llaves = llaves
        
        filas = (len(llaves) + self.columnas - 1) // self.columnas
        ancho_panel = (self.columnas * (self.tam_casilla + self.margen)) + self.margen
        alto_panel = (filas * (self.tam_casilla + self.margen)) + self.margen + 40
        
        super().__init__(centro_x - ancho_panel // 2, centro_y - alto_panel // 2, ancho_panel, alto_panel)
        
        self.visible = False
        pygame.font.init()
        self.fuente_titulo = pygame.font.Font(None, 26)
        self.fuente_item = pygame.font.Font(None, 16)

    def dibujar(self, superficie):
        if not self.visible:
            return
        
        panel_superficie = pygame.Surface((self.ancho, self.alto), pygame.SRCALPHA)
        panel_superficie.fill((30, 30, 30, 240)) 
        superficie.blit(panel_superficie, (self.x, self.y))
        
        pygame.draw.rect(superficie, (255, 255, 255), (self.x, self.y, self.ancho, self.alto), 3, border_radius=14)
        
        txt_titulo = self.fuente_titulo.render("INVENTARIO", True, (255, 255, 255))
        superficie.blit(txt_titulo, (self.x + self.margen, self.y + 12))
        
        for idx, key in enumerate(self.llaves):
            meta = self.definiciones[key]
            f = idx // self.columnas
            c = idx % self.columnas
            
            cx = self.x + self.margen + c * (self.tam_casilla + self.margen)
            cy = self.y + 50 + f * (self.tam_casilla + self.margen)
            
            pygame.draw.rect(superficie, (50, 50, 50), (cx, cy, self.tam_casilla, self.tam_casilla), border_radius=8)
            pygame.draw.rect(superficie, meta['color'], (cx + 8, cy + 8, self.tam_casilla - 16, self.tam_casilla - 16), border_radius=4)
            pygame.draw.rect(superficie, (255, 255, 255), (cx + 8, cy + 8, self.tam_casilla - 16, self.tam_casilla - 16), 1, border_radius=4)
            
            color_txt = (0, 0, 0) if key in ['lana', 'arena', 'semilla'] else (255, 255, 255)
            txt_item = self.fuente_item.render(meta['nombre'][:6], True, color_txt)
            rect_txt = txt_item.get_rect(center=(cx + self.tam_casilla // 2, cy + self.tam_casilla - 18))
            superficie.blit(txt_item, rect_txt)

    def obtener_indice_seleccionado(self, tx, ty):
        if not self.visible or not self.verificar_toque(tx, ty):
            return None
            
        for idx in range(len(self.llaves)):
            f = idx // self.columnas
            c = idx % self.columnas
            
            cx = self.x + self.margen + c * (self.tam_casilla + self.margen)
            cy = self.y + 50 + f * (self.tam_casilla + self.margen)
            
            if cx <= tx <= cx + self.tam_casilla and cy <= ty <= cy + self.tam_casilla:
                return idx
        return None


class Entidad:
    def __init__(self, x, y, ancho, alto, color, tipo='jugador'):
        self.x = float(x)
        self.y = float(y)
        self.ancho = ancho
        self.alto = alto
        self.color = color
        self.tipo = tipo  
        self.vx = 0.0
        self.vy = 0.0
        self.en_suelo = False
        self.en_agua = False
        self.en_lana = False
        self.en_lava = False
        self.choco_x = False 
        self.direccion = 'derecha'
        self.recorrido_anim = 0.0
        self.estado_ai = 'quieto'
        self.timer_ai = random.randint(30, 90)

    def dibujar(self, superficie, cx, cy):
        px = int(self.x - cx)
        py = int(self.y - cy)
        
        if not (-self.ancho <= px <= superficie.get_width() and -self.alto <= py <= superficie.get_height()):
            return

        if self.tipo == 'jugador':
            alto_cuerpo = self.alto - 12
            pygame.draw.rect(superficie, self.color, (px, py, self.ancho, alto_cuerpo), border_radius=8)
            
            col_esclerotica = (255, 255, 255)
            col_pupila = (44, 62, 80)
            if self.direccion == 'derecha':
                pygame.draw.rect(superficie, col_esclerotica, (px + self.ancho - 14, py + 12, 10, 10), border_radius=2)
                pygame.draw.rect(superficie, col_pupila, (px + self.ancho - 9, py + 14, 5, 5), border_radius=1)
            else:
                pygame.draw.rect(superficie, col_esclerotica, (px + 4, py + 12, 10, 10), border_radius=2)
                pygame.draw.rect(superficie, col_pupila, (px + 4, py + 14, 5, 5), border_radius=1)

            desplazamiento_pierna = math.sin(self.recorrido_anim) * 7
            alto_p_izq = 12 + int(desplazamiento_pierna) if desplazamiento_pierna > 0 else 12
            pygame.draw.rect(superficie, (44, 62, 80), (px + 6, py + alto_cuerpo, 8, alto_p_izq), border_radius=2)
            
            alto_p_der = 12 - int(desplazamiento_pierna) if desplazamiento_pierna < 0 else 12
            pygame.draw.rect(superficie, (44, 62, 80), (px + self.ancho - 14, py + alto_cuerpo, 8, alto_p_der), border_radius=2)

        elif self.tipo == 'mob':
            alto_torso = self.alto - 14
            pygame.draw.rect(superficie, self.color, (px, py + 6, self.ancho, alto_torso), border_radius=10)
            pygame.draw.rect(superficie, (0, 0, 0), (px, py + 6, self.ancho, alto_torso), 1, border_radius=10)
            
            col_hocico = (255, 182, 193) if self.color == (244, 143, 177) else (210, 210, 210)
            if self.direccion == 'derecha':
                pygame.draw.rect(superficie, self.color, (px + self.ancho - 16, py - 6, 20, 20), border_radius=4)
                pygame.draw.rect(superficie, (44, 62, 80), (px + self.ancho - 4, py, 4, 4))
                pygame.draw.rect(superficie, col_hocico, (px + self.ancho - 10, py + 8, 14, 6), border_radius=1)
            else:
                pygame.draw.rect(superficie, self.color, (px - 4, py - 6, 20, 20), border_radius=4)
                pygame.draw.rect(superficie, (44, 62, 80), (px, py, 4, 4))
                pygame.draw.rect(superficie, col_hocico, (px - 4, py + 8, 14, 6), border_radius=1)

            oscilacion = math.sin(self.recorrido_anim) * 6
            pata_a = 14 + int(oscilacion)
            pata_b = 14 - int(oscilacion)
            
            color_patas = (60, 60, 60)
            pygame.draw.rect(superficie, color_patas, (px + 4, py + 6 + alto_torso, 7, pata_a), border_radius=2)
            pygame.draw.rect(superficie, color_patas, (px + 14, py + 6 + alto_torso, 7, pata_b), border_radius=2)
            pygame.draw.rect(superficie, color_patas, (px + self.ancho - 22, py + 6 + alto_torso, 7, pata_b), border_radius=2)
            pygame.draw.rect(superficie, color_patas, (px + self.ancho - 12, py + 6 + alto_torso, 7, pata_a), border_radius=2)


class MotorGrafico:
    def __init__(self, titulo="ArxezEngine v1.9.1"):
        pygame.init()
        self.ancho = 1280
        self.alto = 720
        self.pantalla = pygame.display.set_mode((self.ancho, self.alto))
        pygame.display.set_caption(titulo)
        
        self.reloj = pygame.time.Clock()
        self.elementos_ui = []
        self.entidades = []
        self.corriendo = True
        
        self.camara_x = 0
        self.camara_y = 0
        self.objetivo_camara = None
        
        self.ultimo_toque_tiempo = 0
        self.intervalo_doble_toque = 250
        
        self.ultimo_update_entorno = 0
        self.delay_entorno = 70  
        self.tam_chunk = 16
        self.chunks_activos = set()
        self.elemento_tactil_presionado = None

    def registrar_ui(self, elemento):
        self.elementos_ui.append(elemento)
        
    def registrar_entidad(self, entidad):
        self.entidades.append(entidad)

    def ejecutar(self, actualizar_logica_cb, dibujar_mundo_cb, al_dar_toque_cb, al_dar_doble_toque_cb, ciclo_entorno_cb, matriz_bloques, tam_bloque, menu_ref):
        while self.corriendo:
            tiempo_actual = pygame.time.get_ticks()
            
            centro_chunk_x = int(self.camara_x // (tam_bloque * self.tam_chunk))
            centro_chunk_y = int(self.camara_y // (tam_bloque * self.tam_chunk))
            self.chunks_activos.clear()
            for cx in range(centro_chunk_x - 1, centro_chunk_x + 2):
                for cy in range(centro_chunk_y - 1, centro_chunk_y + 2):
                    self.chunks_activos.add((cx, cy))

            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    self.corriendo = False
                elif evento.type == pygame.KEYDOWN:
                    if evento.key == pygame.K_ESCAPE:
                        self.corriendo = False
                elif evento.type == pygame.MOUSEBUTTONDOWN:
                    tx, ty = evento.pos
                    toque_interfaz = False
                    
                    if menu_ref.visible:
                        idx_seleccionado = menu_ref.obtener_indice_seleccionado(tx, ty)
                        if idx_seleccionado is not None:
                            al_dar_toque_cb(tx, ty, interfaz=menu_ref, presionado=idx_seleccionado)
                            toque_interfaz = True
                        elif menu_ref.verificar_toque(tx, ty):
                            toque_interfaz = True
                    
                    if not toque_interfaz:
                        for elemento in self.elementos_ui:
                            if elemento.verificar_toque(tx, ty):
                                al_dar_toque_cb(tx, ty, interfaz=elemento, presionado=True)
                                toque_interfaz = True
                                self.elemento_tactil_presionado = elemento
                                break
                                
                    if not toque_interfaz and not menu_ref.visible:
                        if tiempo_actual - self.ultimo_toque_tiempo < self.intervalo_doble_toque:
                            al_dar_doble_toque_cb(tx, ty)
                        else:
                            mundo_x = tx + self.camara_x
                            mundo_y = ty + self.camara_y
                            al_dar_toque_cb(mundo_x, mundo_y, interfaz=None, presionado=True)
                        self.ultimo_toque_tiempo = tiempo_actual
                        
                elif evento.type == pygame.MOUSEBUTTONUP:
                    tx, ty = evento.pos
                    if self.elemento_tactil_presionado is not None:
                        al_dar_toque_cb(
                            tx,
                            ty,
                            interfaz=self.elemento_tactil_presionado,
                            presionado=False
                        )
                        self.elemento_tactil_presionado = None

            actualizar_logica_cb()
            
            if tiempo_actual - self.ultimo_update_entorno > self.delay_entorno:
                ciclo_entorno_cb()
                self.ultimo_update_entorno = tiempo_actual
            
            if not menu_ref.visible:
                for entidad in self.entidades:
                    centro_x = entidad.x + entidad.ancho // 2
                    base_y = entidad.y + entidad.alto - 8 
                    b_coord = ((int(centro_x) // tam_bloque) * tam_bloque, (int(base_y) // tam_bloque) * tam_bloque)
                    
                    entidad.en_agua = False
                    entidad.en_lava = False
                    
                    if b_coord in matriz_bloques:
                        b_info = matriz_bloques[b_coord]
                        b_meta = DEFINICION_BLOQUES[b_info['id']]
                        entidad.en_lana = (b_meta['subtipo'] == 'lana')
                        
                        if b_meta['tipo'] == 'fluido':
                            max_nv = b_meta['nivel_max']
                            bx_f, by_f = b_coord
                            abajo_f = (bx_f, by_f + tam_bloque)
                            
                            if abajo_f in matriz_bloques and matriz_bloques[abajo_f]['id'] == b_info['id']:
                                nv_efectivo = max_nv
                            else:
                                nv_efectivo = b_info['nivel']
                                
                            alto_liquido = int(tam_bloque * (nv_efectivo / max_nv))
                            linea_superficie = by_f + (tam_bloque - alto_liquido)
                            
                            if entidad.y + entidad.alto >= linea_superficie:
                                if b_info['id'] == 'agua': entidad.en_agua = True
                                elif b_info['id'] == 'lava': entidad.en_lava = True
                    else:
                        entidad.en_lana = False
                    
                    if entidad.en_lava:
                        GRAVEDAD, MAX_CAIDA = 0.08, 1.0
                        if random.random() < 0.15: entidad.vy = -3.5
                    elif entidad.en_agua:
                        GRAVEDAD, MAX_CAIDA = 0.12, 2.0
                    elif entidad.en_lana:
                        GRAVEDAD, MAX_CAIDA = 0.4, 6.0
                    else:
                        GRAVEDAD, MAX_CAIDA = 0.6, 12.0
                    
                    if not entidad.en_suelo:
                        entidad.vy = min(entidad.vy + GRAVEDAD, MAX_CAIDA)
                    
                    def obtener_interseccion(px, py, ancho, alto):
                        inicio_x = (int(px) // tam_bloque) * tam_bloque
                        inicio_y = (int(py) // tam_bloque) * tam_bloque
                        for ox in range(-tam_bloque, tam_bloque * 2, tam_bloque):
                            for oy in range(-tam_bloque, tam_bloque * 3, tam_bloque):
                                bx = inicio_x + ox
                                by = inicio_y + oy
                                if (bx, by) in matriz_bloques:
                                    b_meta_col = DEFINICION_BLOQUES[matriz_bloques[(bx, by)]['id']]
                                    if b_meta_col['tipo'] not in ['fluido', 'flora']:
                                        if px < bx + tam_bloque and px + ancho > bx and \
                                           py < by + tam_bloque and py + alto > by:
                                            return (bx, by)
                        return None

                    entidad.x += entidad.vx
                    bloque_chocado_x = obtener_interseccion(entidad.x, entidad.y, entidad.ancho, entidad.alto)
                    if bloque_chocado_x:
                        bx, _ = bloque_chocado_x
                        if entidad.vx > 0: entidad.x = bx - entidad.ancho
                        elif entidad.vx < 0: entidad.x = bx + tam_bloque
                        entidad.vx = 0.0
                        entidad.choco_x = True 
                    else:
                        entidad.choco_x = False

                    entidad.y += entidad.vy
                    entidad.en_suelo = False
                    bloque_chocado_y = obtener_interseccion(entidad.x, entidad.y, entidad.ancho, entidad.alto)
                    if bloque_chocado_y:
                        _, by = bloque_chocado_y
                        if entidad.vy > 0:
                            entidad.y = by - entidad.alto
                            entidad.vy = 0.0
                            entidad.en_suelo = True
                        elif entidad.vy < 0:
                            entidad.y = by + tam_bloque
                            entidad.vy = 0.0

            if self.objetivo_camara:
                target_x = int(self.objetivo_camara.x - self.ancho // 2 + self.objetivo_camara.ancho // 2)
                target_y = int(self.objetivo_camara.y - self.alto // 2 + self.objetivo_camara.alto // 2)
                self.camara_x += (target_x - self.camara_x) * 0.12
                self.camara_y += (target_y - self.camara_y) * 0.12

            # RENDERS
            self.pantalla.fill((135, 206, 235)) 
            dibujar_mundo_cb(self.pantalla, self.camara_x, self.camara_y)
            for entidad in self.entidades:
                entidad.dibujar(self.pantalla, self.camara_x, self.camara_y)
            for elemento in self.elementos_ui:
                elemento.dibujar(self.pantalla)
            menu_ref.dibujar(self.pantalla)

            pygame.display.flip()
            self.reloj.tick(45) 
        pygame.quit()
        sys.exit()
