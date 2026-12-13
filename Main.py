import pygame
import random
from arxez_engine import MotorGrafico, BotonTactil, MenuInventario, Entidad, DEFINICION_BLOQUES, KEYS_MATERIALES


def seleccionar_modo():
    pygame.init()
    pantalla = pygame.display.set_mode((960, 640), pygame.RESIZABLE)
    pygame.display.set_caption("Arxez Engine")
    reloj = pygame.time.Clock()
    fuente_titulo = pygame.font.Font(None, 64)
    fuente_boton = pygame.font.Font(None, 40)

    while True:
        modo = None
        while modo is None:
            ancho, alto = pantalla.get_size()
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    pygame.quit()
                    return None
                if evento.type == pygame.KEYDOWN:
                    if evento.key == pygame.K_ESCAPE:
                        pygame.quit()
                        return None
                    if evento.key == pygame.K_1:
                        modo = "2d"
                    elif evento.key == pygame.K_2:
                        modo = "3d"
                    continue
                elif evento.type == pygame.MOUSEBUTTONDOWN:
                    x, y = evento.pos
                elif evento.type == pygame.FINGERDOWN:
                    x = int(evento.x * ancho)
                    y = int(evento.y * alto)
                else:
                    continue

                boton_2d = pygame.Rect(ancho // 2 - 180, alto // 2 - 35, 360, 76)
                boton_3d = pygame.Rect(ancho // 2 - 180, alto // 2 + 65, 360, 76)
                if boton_2d.collidepoint(x, y):
                    modo = "2d"
                elif boton_3d.collidepoint(x, y):
                    modo = "3d"

            pantalla.fill((17, 26, 38))
            titulo = fuente_titulo.render("ARXEZ ENGINE", True, (225, 242, 232))
            pantalla.blit(titulo, titulo.get_rect(center=(ancho // 2, alto // 3)))

            for texto, rect in (
                ("1  -  Juego 2D", pygame.Rect(ancho // 2 - 180, alto // 2 - 35, 360, 76)),
                ("2  -  Prototipo 3D", pygame.Rect(ancho // 2 - 180, alto // 2 + 65, 360, 76)),
            ):
                pygame.draw.rect(pantalla, (34, 65, 59), rect, border_radius=12)
                pygame.draw.rect(pantalla, (145, 210, 183), rect, 2, border_radius=12)
                etiqueta = fuente_boton.render(texto, True, (245, 248, 242))
                pantalla.blit(etiqueta, etiqueta.get_rect(center=rect.center))

            pygame.display.flip()
            reloj.tick(30)

        if modo == "2d":
            return modo

        from prototipo_3d import main as ejecutar_prototipo_3d

        ejecutar_prototipo_3d()
        pygame.init()
        pantalla = pygame.display.set_mode((960, 640), pygame.RESIZABLE)
        pygame.display.set_caption("Arxez Engine")
        reloj = pygame.time.Clock()
        fuente_titulo = pygame.font.Font(None, 64)
        fuente_boton = pygame.font.Font(None, 40)


# VARIABLES DE ESTADO DEL JUEGO
TAM_BLOQUE = 70
matriz_bloques = {}
bloques_activos = set() 
idx_material = 4  

jugador_moviendo_izq = False
jugador_moviendo_der = False

if __name__ == "__main__" and seleccionar_modo() == "2d":
    app = MotorGrafico()
    
    key_inicial = KEYS_MATERIALES[idx_material]
    meta_inicial = DEFINICION_BLOQUES[key_inicial]

    # Configuración de Botones de Interfaz
    btn_item = BotonTactil(app.ancho - 280, 20, 150, 65, meta_inicial['nombre'], meta_inicial['color'], (0, 0, 0) if key_inicial in ['lana', 'arena', 'semilla'] else (255, 255, 255))
    app.registrar_ui(btn_item)

    COLOR_UI = (235, 47, 6) 
    btn_izq = BotonTactil(30, app.alto - 250, 120, 85, "<<", COLOR_UI, (255, 255, 255))
    btn_der = BotonTactil(180, app.alto - 250, 120, 85, ">>", COLOR_UI, (255, 255, 255))
    btn_salto = BotonTactil(app.ancho - 250, app.alto - 250, 120, 85, "UP", COLOR_UI, (255, 255, 255))
    
    app.registrar_ui(btn_izq)
    app.registrar_ui(btn_der)
    app.registrar_ui(btn_salto)

    menu_inventario = MenuInventario(app.ancho // 2, app.alto // 2, DEFINICION_BLOQUES, KEYS_MATERIALES)

    # Generación de la matriz del mapa inicial
    Y_SUPERFICIE_MUNDO = 420 
    for x in range(120):
        capas = 6
        for y in range(capas):
            bx = x * TAM_BLOQUE
            by = Y_SUPERFICIE_MUNDO + (y * TAM_BLOQUE)
            b_id = 'pasto' if y == 0 else 'tierra'
            if y > 3: b_id = 'piedra'
            if x in [25, 45, 65] and y == 0:
                matriz_bloques[(bx, by - TAM_BLOQUE)] = {'id': 'piedra', 'nivel': 3}
            matriz_bloques[(bx, by)] = {'id': b_id, 'nivel': 3}

    # Creación de Personaje Principal
    jugador = Entidad(1400, 320, TAM_BLOQUE - 24, TAM_BLOQUE + 14, (231, 76, 60), tipo='jugador')
    app.registrar_entidad(jugador)
    app.objetivo_camara = jugador

    # Creación de Mobs Activos (Animales)
    for i in range(4):
        spawn_x = 500 + (i * 650)
        spawn_y = 200
        color_animal = random.choice([(245, 245, 245), (244, 143, 177)])
        mob = Entidad(spawn_x, spawn_y, TAM_BLOQUE + 12, TAM_BLOQUE - 12, color_animal, tipo='mob')
        app.registrar_entidad(mob)

    def actualizar_logica():
        global jugador_moviendo_izq, jugador_moviendo_der
        if menu_inventario.visible:
            for entidad in app.entidades:
                entidad.vx = 0.0
                entidad.recorrido_anim = 0.0
            return
            
        for entidad in app.entidades:
            if entidad.tipo == 'jugador':
                vel = 1.8 if entidad.en_lava else (3.5 if entidad.en_agua else (4.5 if entidad.en_lana else 7.5))
                if jugador_moviendo_izq: 
                    entidad.vx = -vel
                    entidad.direccion = 'izquierda'
                    entidad.recorrido_anim += 0.35
                elif jugador_moviendo_der: 
                    entidad.vx = vel
                    entidad.direccion = 'derecha'
                    entidad.recorrido_anim += 0.35
                else: 
                    entidad.vx = 0.0
                    entidad.recorrido_anim = 0.0

            elif entidad.tipo == 'mob':
                entidad.timer_ai -= 1
                if entidad.timer_ai <= 0:
                    entidad.estado_ai = random.choice(['quieto', 'izquierda', 'derecha'])
                    entidad.timer_ai = random.randint(40, 130)
                
                vel_base_mob = 1.0 if entidad.en_lava else (1.8 if entidad.en_agua else 2.6)
                if entidad.estado_ai == 'izquierda':
                    entidad.vx = -vel_base_mob
                    entidad.direccion = 'izquierda'
                    entidad.recorrido_anim += 0.18
                elif entidad.estado_ai == 'derecha':
                    entidad.vx = vel_base_mob
                    entidad.direccion = 'derecha'
                    entidad.recorrido_anim += 0.18
                else:
                    entidad.vx = 0.0
                
                if entidad.choco_x and entidad.en_suelo:
                    entidad.vy = -12.5 
                    entidad.choco_x = False 

    def ciclo_entorno():
        global matriz_bloques, bloques_activos
        nuevos_activos = set()

        for pos in list(bloques_activos):
            if pos not in matriz_bloques: continue
            chunk_bloque = (pos[0] // (TAM_BLOQUE * app.tam_chunk), pos[1] // (TAM_BLOQUE * app.tam_chunk))
            if chunk_bloque not in app.chunks_activos:
                nuevos_activos.add(pos)
                continue

            datos_curr = matriz_bloques[pos]
            meta = DEFINICION_BLOQUES[datos_curr['id']]
            tipo = meta['tipo']
            subtipo = meta['subtipo']
            
            bx, by = pos
            abajo = (bx, by + TAM_BLOQUE)
            izquierda = (bx - TAM_BLOQUE, by)
            derecha = (bx + TAM_BLOQUE, by)
            estado_inmovil = True 

            if tipo == 'flora':
                if datos_curr['id'] == 'semilla':
                    if abajo in matriz_bloques and matriz_bloques[abajo]['id'] in ['tierra', 'pasto']:
                        if random.random() < 0.07:  
                            espacio_libre = True
                            for h in range(1, 5):
                                if (bx, by - h * TAM_BLOQUE) in matriz_bloques:
                                    espacio_libre = False
                                    break
                            if espacio_libre:
                                del matriz_bloques[pos]
                                for h in range(0, 3):
                                    pos_tronco = (bx, by - h * TAM_BLOQUE)
                                    matriz_bloques[pos_tronco] = {'id': 'madera', 'nivel': 3}
                                h_centro = (bx, by - 3 * TAM_BLOQUE)
                                posiciones_hojas = [h_centro, (bx - TAM_BLOQUE, by - 3 * TAM_BLOQUE), (bx + TAM_BLOQUE, by - 3 * TAM_BLOQUE), (bx, by - 4 * TAM_BLOQUE)]
                                for pos_h in posiciones_hojas:
                                    if pos_h not in matriz_bloques:
                                        matriz_bloques[pos_h] = {'id': 'hojas', 'nivel': 3}
                                continue  
                    nuevos_activos.add(pos)
                continue

            if subtipo == 'inestable':
                if abajo not in matriz_bloques:
                    matriz_bloques[abajo] = datos_curr
                    del matriz_bloques[pos]
                    nuevos_activos.add(abajo)
                    estado_inmovil = False
                    arriba = (bx, by - TAM_BLOQUE)
                    if arriba in matriz_bloques: nuevos_activos.add(arriba)
                else:
                    abajo_meta = DEFINICION_BLOQUES[matriz_bloques[abajo]['id']]
                    if abajo_meta['tipo'] == 'fluido':
                        bloque_fluido = matriz_bloques[abajo]
                        matriz_bloques[abajo] = datos_curr
                        matriz_bloques[pos] = bloque_fluido
                        nuevos_activos.add(abajo)
                        nuevos_activos.add(pos)
                        estado_inmovil = False
                        for p in [pos, abajo]:
                            for ox, oy in [(0, -TAM_BLOQUE), (0, TAM_BLOQUE), (-TAM_BLOQUE, 0), (TAM_BLOQUE, 0)]:
                                v = (p[0] + ox, p[1] + oy)
                                if v in matriz_bloques: nuevos_activos.add(v)
                        arriba = (bx, by - TAM_BLOQUE)
                        if arriba in matriz_bloques: nuevos_activos.add(arriba)
                continue

            if tipo == 'fluido':
                max_nv = meta['nivel_max']
                if not datos_curr.get('es_fuente', False):
                    arriba = (bx, by - TAM_BLOQUE)
                    nivel_teorico = 0
                    if arriba in matriz_bloques and matriz_bloques[arriba]['id'] == datos_curr['id']:
                        nivel_teorico = max_nv
                    else:
                        max_vecino = 0
                        for lado in [izquierda, derecha]:
                            if lado in matriz_bloques and matriz_bloques[lado]['id'] == datos_curr['id']:
                                if matriz_bloques[lado]['nivel'] > max_vecino:
                                    max_vecino = matriz_bloques[lado]['nivel']
                        nivel_teorico = max_vecino - 1

                    if datos_curr['nivel'] > nivel_teorico:
                        datos_curr['nivel'] -= 1
                        estado_inmovil = False
                        if datos_curr['nivel'] <= 0: del matriz_bloques[pos]
                        else: nuevos_activos.add(pos)
                        for ox, oy in [(0, -TAM_BLOQUE), (0, TAM_BLOQUE), (-TAM_BLOQUE, 0), (TAM_BLOQUE, 0)]:
                            v = (bx + ox, by + oy)
                            if v in matriz_bloques: nuevos_activos.add(v)
                        continue

                nivel_actual = datos_curr.get('nivel', 0)
                if nivel_actual <= 0: continue
                movimiento = False

                for adyacente in [abajo, izquierda, derecha]:
                    if adyacente in matriz_bloques:
                        vecino_info = matriz_bloques[adyacente]
                        vecino_meta = DEFINICION_BLOQUES[vecino_info['id']]
                        if vecino_meta['tipo'] == 'fluido' and vecino_info['id'] != datos_curr['id']:
                            matriz_bloques[pos] = {'id': 'piedra', 'nivel': 3}
                            matriz_bloques[adyacente] = {'id': 'piedra', 'nivel': 3}
                            movimiento = True
                            estado_inmovil = False
                            for ox, oy in [(0, -TAM_BLOQUE), (0, TAM_BLOQUE), (-TAM_BLOQUE, 0), (TAM_BLOQUE, 0)]:
                                v = (bx+ox, by+oy)
                                if v in matriz_bloques: nuevos_activos.add(v)
                            ax, ay = adyacente
                            for ox, oy in [(0, -TAM_BLOQUE), (0, TAM_BLOQUE), (-TAM_BLOQUE, 0), (TAM_BLOQUE, 0)]:
                                v = (ax+ox, ay+oy)
                                if v in matriz_bloques: nuevos_activos.add(v)
                            break
                if movimiento: continue

                if abajo in matriz_bloques:
                    abajo_meta = DEFINICION_BLOQUES[matriz_bloques[abajo]['id']]
                    if abajo_meta['subtipo'] == 'lana':
                        if datos_curr['id'] == 'lava': 
                            del matriz_bloques[abajo]
                            nuevos_activos.add(pos)
                            estado_inmovil = False
                            ax, ay = abajo
                            for ox, oy in [(0, -TAM_BLOQUE), (0, TAM_BLOQUE), (-TAM_BLOQUE, 0), (TAM_BLOQUE, 0)]:
                                v = (ax+ox, ay+oy)
                                if v in matriz_bloques: nuevos_activos.add(v)
                else:
                    matriz_bloques[abajo] = {'id': datos_curr['id'], 'nivel': max_nv, 'es_fuente': False}
                    nuevos_activos.add(abajo)
                    nuevos_activos.add(pos) 
                    movimiento = True
                    estado_inmovil = False

                if not movimiento and abajo in matriz_bloques:
                    nivel_lateral = nivel_actual - 1
                    if nivel_lateral > 0:
                        for lado in [izquierda, derecha]:
                            if lado in matriz_bloques:
                                lado_meta = DEFINICION_BLOQUES[matriz_bloques[lado]['id']]
                                if lado_meta['subtipo'] == 'lana' and datos_curr['id'] == 'lava':
                                    del matriz_bloques[lado]
                                    nuevos_activos.add(pos)
                                    estado_inmovil = False
                                    lx, ly = lado
                                    for ox, oy in [(0, -TAM_BLOQUE), (0, TAM_BLOQUE), (-TAM_BLOQUE, 0), (TAM_BLOQUE, 0)]:
                                        v = (lx+ox, ly+oy)
                                        if v in matriz_bloques: nuevos_activos.add(v)
                                elif matriz_bloques[lado]['id'] == datos_curr['id'] and matriz_bloques[lado]['nivel'] < nivel_lateral:
                                    matriz_bloques[lado]['nivel'] = nivel_lateral
                                    nuevos_activos.add(lado)
                                    estado_inmovil = False
                            else:
                                matriz_bloques[lado] = {'id': datos_curr['id'], 'nivel': nivel_lateral, 'es_fuente': False}
                                nuevos_activos.add(lado)
                                estado_inmovil = False

                if not estado_inmovil and not movimiento: nuevos_activos.add(pos)
        bloques_activos = nuevos_activos

    def renderizar_mundo(pantalla, cx, cy):
        for pos, info in matriz_bloques.items():
            pantalla_x = pos[0] - cx
            pantalla_y = pos[1] - cy
            chunk_bloque = (pos[0] // (TAM_BLOQUE * app.tam_chunk), pos[1] // (TAM_BLOQUE * app.tam_chunk))
            if chunk_bloque not in app.chunks_activos: continue

            if -TAM_BLOQUE <= pantalla_x <= app.ancho and -TAM_BLOQUE <= pantalla_y <= app.alto:
                meta = DEFINICION_BLOQUES[info['id']]
                if meta['tipo'] == 'fluido':
                    max_nv = float(meta['nivel_max'])
                    bx, by = pos
                    abajo_pos = (bx, by + TAM_BLOQUE)
                    nivel_render = max_nv if (abajo_pos in matriz_bloques and matriz_bloques[abajo_pos]['id'] == info['id']) else info['nivel']
                    alto_liquido = int(TAM_BLOQUE * (nivel_render / max_nv))
                    offset_y = TAM_BLOQUE - alto_liquido
                    superficie_fluida = pygame.Surface((TAM_BLOQUE, alto_liquido), pygame.SRCALPHA)
                    if info['id'] == 'agua': superficie_fluida.fill((41, 128, 185, 195))
                    else: superficie_fluida.fill((230, 126, 34, 240)) 
                    pantalla.blit(superficie_fluida, (pantalla_x, pantalla_y + offset_y))
                elif meta['tipo'] == 'flora':
                    pygame.draw.rect(pantalla, meta['color'], (pantalla_x + 22, pantalla_y + 35, 26, 35), border_radius=3)
                    pygame.draw.line(pantalla, (46, 125, 50), (pantalla_x + 35, pantalla_y + 35), (pantalla_x + 20, pantalla_y + 20), 3)
                    pygame.draw.line(pantalla, (46, 125, 50), (pantalla_x + 35, pantalla_y + 45), (pantalla_x + 50, pantalla_y + 25), 3)
                else:
                    pygame.draw.rect(pantalla, meta['color'], (pantalla_x, pantalla_y, TAM_BLOQUE - 1, TAM_BLOQUE - 1))
                    if meta['subtipo'] == 'lana':
                        pygame.draw.rect(pantalla, (200, 200, 200), (pantalla_x + 4, pantalla_y + 4, TAM_BLOQUE - 9, TAM_BLOQUE - 9), 1)
                    elif meta['subtipo'] == 'inestable':
                        if meta.get('textura') == 'arena':
                            pygame.draw.circle(pantalla, (220, 160, 10), (pantalla_x + 20, pantalla_y + 20), 2)
                            pygame.draw.circle(pantalla, (220, 160, 10), (pantalla_x + 50, pantalla_y + 45), 2)
                        elif meta.get('textura') == 'grava':
                            pygame.draw.rect(pantalla, (80, 80, 80), (pantalla_x + 15, pantalla_y + 20, 5, 4))
                            pygame.draw.rect(pantalla, (90, 90, 90), (pantalla_x + 45, pantalla_y + 15, 4, 5))
                            pygame.draw.rect(pantalla, (70, 70, 70), (pantalla_x + 30, pantalla_y + 50, 6, 4))

    def control_toques(mundo_x_o_interfaz, mundo_y_o_presionado, interfaz, presionado):
        global idx_material, jugador_moviendo_izq, jugador_moviendo_der, bloques_activos
        if interfaz == menu_inventario:
            idx_recibido = presionado 
            if idx_recibido is not None:
                idx_material = idx_recibido
                key_sel = KEYS_MATERIALES[idx_material]
                meta_sel = DEFINICION_BLOQUES[key_sel]
                btn_item.color_base = meta_sel['color']
                btn_item.texto = meta_sel['nombre']
                btn_item.color_texto = (0, 0, 0) if key_sel in ['lana', 'arena', 'semilla'] else (255, 255, 255)
                menu_inventario.visible = False 
            return

        if interfaz:
            if interfaz == btn_item and presionado:
                menu_inventario.visible = not menu_inventario.visible
                jugador_moviendo_izq = False
                jugador_moviendo_der = False
            elif interfaz == btn_izq and not menu_inventario.visible: jugador_moviendo_izq = presionado
            elif interfaz == btn_der and not menu_inventario.visible: jugador_moviendo_der = presionado
            elif interfaz == btn_salto and presionado and not menu_inventario.visible:
                if jugador.en_suelo or jugador.en_agua or jugador.en_lana or jugador.en_lava:
                    jugador.vy = -5.0 if jugador.en_lava else (-7.5 if jugador.en_agua else -15.5)
            return

        if presionado and not menu_inventario.visible:
            gx = (int(mundo_x_o_interfaz) // TAM_BLOQUE) * TAM_BLOQUE
            gy = (int(mundo_y_o_presionado) // TAM_BLOQUE) * TAM_BLOQUE
            jugador_rect = pygame.Rect(jugador.x, jugador.y, jugador.ancho, jugador.alto)
            bloque_rect = pygame.Rect(gx, gy, TAM_BLOQUE, TAM_BLOQUE)
            
            if not jugador_rect.colliderect(bloque_rect):
                puede_colocar = (gx, gy) not in matriz_bloques or DEFINICION_BLOQUES[matriz_bloques[(gx, gy)]['id']]['tipo'] == 'fluido'
                if puede_colocar:
                    key_act = KEYS_MATERIALES[idx_material]
                    meta_act = DEFINICION_BLOQUES[key_act]
                    nuevo_bloque = {'id': key_act, 'nivel': meta_act['nivel_max'] if meta_act['tipo'] == 'fluido' else 3}
                    if meta_act['tipo'] == 'fluido': nuevo_bloque['es_fuente'] = True
                        
                    matriz_bloques[(gx, gy)] = nuevo_bloque
                    bloques_activos.add((gx, gy))
                    for ox, oy in [(0, -TAM_BLOQUE), (0, TAM_BLOQUE), (-TAM_BLOQUE, 0), (TAM_BLOQUE, 0)]:
                        vecino = (gx + ox, gy + oy)
                        if vecino in matriz_bloques: bloques_activos.add(vecino)

    def control_doble_toque(pantalla_x, pantalla_y):
        global bloques_activos
        if menu_inventario.visible: return 
        gx = (int(pantalla_x + app.camara_x) // TAM_BLOQUE) * TAM_BLOQUE
        gy = (int(pantalla_y + app.camara_y) // TAM_BLOQUE) * TAM_BLOQUE
        if (gx, gy) in matriz_bloques:
            del matriz_bloques[(gx, gy)]
            for ox, oy in [(0, -TAM_BLOQUE), (0, TAM_BLOQUE), (-TAM_BLOQUE, 0), (TAM_BLOQUE, 0)]:
                vecino = (gx + ox, gy + oy)
                if vecino in matriz_bloques: bloques_activos.add(vecino)

    app.ejecutar(actualizar_logica, renderizar_mundo, control_toques, control_doble_toque, ciclo_entorno, matriz_bloques, TAM_BLOQUE, menu_inventario)
