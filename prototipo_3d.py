import math
import os

import pygame

from motor3d import (
    AdaptiveQualityController,
    Camera3D,
    Mat4,
    PygameRenderCore,
    Vec3,
    VoxelInventory,
    VoxelPlayer,
    BLOCK_NAMES,
    create_box_mesh,
    create_ellipsoid_mesh,
    create_voxel_terrain,
    VoxelTerrainMesh,
)
from savegame import load_game, save_game


QUALITY_LEVELS = (
    ("Baja", 160, 120),
    ("Media", 240, 180),
    ("Alta", 320, 240),
    ("Máxima", 480, 360),
)
INITIAL_QUALITY = 1
JOYSTICK_RADIUS = 62


def main():
    pygame.init()
    screen = pygame.display.set_mode((960, 640), pygame.RESIZABLE)
    scaled_surface = pygame.Surface(screen.get_size(), depth=24)
    pygame.display.set_caption("Arxez Engine - Prototipo 3D")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 24)

    save_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "arxez_save.json",
    )
    terrain = create_voxel_terrain(12, 12)
    inventory = VoxelInventory()
    camera = Camera3D()
    player = VoxelPlayer(terrain)
    quality_index = INITIAL_QUALITY
    action_message = ""
    try:
        saved_game = load_game(save_path)
        if saved_game is not None:
            terrain_data = saved_game["terrain"]
            terrain = VoxelTerrainMesh(
                terrain_data["width"],
                terrain_data["depth"],
                terrain_data["blocks"].keys(),
                terrain_data["offset_y"],
                block_types=terrain_data["blocks"],
                fluid_levels=terrain_data["fluid_levels"],
            )
            player_data = saved_game["player"]
            player.position = Vec3(*player_data["position"])
            player.velocity_y = player_data["velocity_y"]
            player.grounded = player_data["grounded"]
            player.yaw = player_data["yaw"]
            camera.yaw = player_data["camera_yaw"]
            camera.pitch = player_data["camera_pitch"]

            inventory_data = saved_game["inventory"]
            inventory.counts.update(inventory_data["counts"])
            inventory.selected_type = inventory_data["selected_type"]
            quality_index = saved_game["quality_index"]
            action_message = "Partida cargada"
    except (OSError, ValueError) as error:
        action_message = f"No se pudo cargar el guardado: {error}"

    camera.follow(player.position, distance=6.0, height=0.6, look_height=1.15)
    avatar_parts = (
        (create_ellipsoid_mesh(0.30, 0.42, 0.20, (40, 130, 220)), Vec3(0, 1.02, 0), 0),
        (create_ellipsoid_mesh(0.25, 0.32, 0.24, (235, 190, 145)), Vec3(0, 1.67, 0), 0),
        (create_ellipsoid_mesh(0.12, 0.15, 0.12, (220, 165, 125)), Vec3(0, 1.39, 0), 0),
        (create_ellipsoid_mesh(0.11, 0.34, 0.13, (35, 100, 185)), Vec3(-0.39, 1.00, 0), -1),
        (create_ellipsoid_mesh(0.11, 0.34, 0.13, (35, 100, 185)), Vec3(0.39, 1.00, 0), 1),
        (create_ellipsoid_mesh(0.12, 0.12, 0.12, (235, 190, 145)), Vec3(-0.40, 0.63, 0), -1),
        (create_ellipsoid_mesh(0.12, 0.12, 0.12, (235, 190, 145)), Vec3(0.40, 0.63, 0), 1),
        (create_ellipsoid_mesh(0.14, 0.35, 0.15, (45, 70, 120)), Vec3(-0.16, 0.37, 0), 1),
        (create_ellipsoid_mesh(0.14, 0.35, 0.15, (45, 70, 120)), Vec3(0.16, 0.37, 0), -1),
        (create_box_mesh(0.27, 0.13, 0.39, (40, 45, 55)), Vec3(-0.16, 0.07, -0.04), 0),
        (create_box_mesh(0.27, 0.13, 0.39, (40, 45, 55)), Vec3(0.16, 0.07, -0.04), 0),
        (create_box_mesh(0.075, 0.075, 0.035, (255, 255, 245)), Vec3(-0.085, 1.70, -0.22), 0),
        (create_box_mesh(0.075, 0.075, 0.035, (255, 255, 245)), Vec3(0.085, 1.70, -0.22), 0),
        (create_box_mesh(0.03, 0.04, 0.025, (45, 50, 60)), Vec3(-0.085, 1.70, -0.25), 0),
        (create_box_mesh(0.03, 0.04, 0.025, (45, 50, 60)), Vec3(0.085, 1.70, -0.25), 0),
        (create_box_mesh(0.075, 0.07, 0.075, (220, 165, 125)), Vec3(0, 1.59, -0.24), 0),
        (create_box_mesh(0.095, 0.025, 0.025, (135, 65, 65)), Vec3(0, 1.49, -0.235), 0),
    )
    quality_controller = AdaptiveQualityController(quality_index)
    render_quality_index = quality_controller.current_index
    _, frame_width, frame_height = QUALITY_LEVELS[render_quality_index]
    renderer = PygameRenderCore(frame_width, frame_height)
    projection = Mat4.perspective(60.0, frame_width / frame_height, 0.1, 80.0)

    joystick_finger = None
    look_finger = None
    quality_finger = None
    jump_finger = None
    action_finger = None
    inventory_finger = None
    save_finger = None
    mouse_joystick = False
    mouse_look = False
    joystick_x = 0.0
    joystick_y = 0.0
    jump_requested = False
    mine_requested = False
    place_requested = False
    inventory_cycle_requested = False
    save_requested = False
    world_changed = False
    environment_accumulator = 0.0
    last_place_block = None
    previous_look = None
    last_save_ticks = pygame.time.get_ticks()
    running = True

    def quality_button_rect(screen_width):
        width = max(1, min(210, screen_width - 24))
        return pygame.Rect(screen_width - width - 12, 14, width, 48)

    def jump_button_rect(screen_width, screen_height):
        return pygame.Rect(screen_width - 104, screen_height - 108, 68, 68)

    def inventory_button_rect(screen_width):
        return pygame.Rect(12, 14, min(270, screen_width - 24), 46)

    def save_button_rect(screen_width):
        width = max(1, min(138, screen_width - 24))
        return pygame.Rect(screen_width - width - 12, 72, width, 42)

    def action_button_centers(screen_width, screen_height):
        return {
            "mine": (screen_width - 178, screen_height - 74),
            "place": (screen_width - 82, screen_height - 170),
        }

    def action_button_at(x, y, screen_width, screen_height):
        for action, center in action_button_centers(
            screen_width, screen_height
        ).items():
            if math.hypot(x - center[0], y - center[1]) <= 36:
                return action
        return None

    def set_render_quality(index):
        nonlocal render_quality_index, renderer, projection
        render_quality_index = index
        _, width, height = QUALITY_LEVELS[render_quality_index]
        renderer = PygameRenderCore(width, height)
        projection = Mat4.perspective(60.0, width / height, 0.1, 80.0)

    def select_next_quality():
        nonlocal quality_index
        quality_index = (quality_index + 1) % len(QUALITY_LEVELS)
        quality_controller.select(quality_index)
        set_render_quality(quality_controller.current_index)

    def update_adaptive_quality(frame_time_ms):
        next_index = quality_controller.update(frame_time_ms)
        if next_index != render_quality_index:
            set_render_quality(next_index)

    def update_joystick(x, y, screen_width, screen_height):
        nonlocal joystick_x, joystick_y
        center_x = 90
        center_y = screen_height - 90
        dx = (x - center_x) / JOYSTICK_RADIUS
        dy = (y - center_y) / JOYSTICK_RADIUS
        length = max(1.0, (dx * dx + dy * dy) ** 0.5)
        joystick_x = dx / length
        joystick_y = dy / length

    while running:
        delta_time = min(clock.tick(30) / 1000.0, 0.1)
        update_adaptive_quality(clock.get_rawtime())
        screen_width, screen_height = screen.get_size()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_TAB:
                    inventory_cycle_requested = True
                elif event.key == pygame.K_F5:
                    save_requested = True
            elif event.type == pygame.FINGERDOWN:
                x = int(event.x * screen_width)
                y = int(event.y * screen_height)
                action = action_button_at(x, y, screen_width, screen_height)
                if action == "mine":
                    mine_requested = True
                    action_finger = event.finger_id
                elif action == "place":
                    place_requested = True
                    action_finger = event.finger_id
                elif inventory_button_rect(screen_width).collidepoint(x, y):
                    inventory_finger = event.finger_id
                    inventory.select_next_available()
                elif save_button_rect(screen_width).collidepoint(x, y):
                    save_finger = event.finger_id
                    save_requested = True
                elif jump_button_rect(screen_width, screen_height).collidepoint(x, y):
                    jump_finger = event.finger_id
                    jump_requested = True
                elif quality_button_rect(screen_width).collidepoint(x, y):
                    quality_finger = event.finger_id
                    select_next_quality()
                elif x < screen_width * 0.45 and y > screen_height * 0.45:
                    joystick_finger = event.finger_id
                    update_joystick(x, y, screen_width, screen_height)
                else:
                    look_finger = event.finger_id
                    previous_look = (x, y)
            elif event.type == pygame.FINGERMOTION:
                x = int(event.x * screen_width)
                y = int(event.y * screen_height)
                if event.finger_id == joystick_finger:
                    update_joystick(x, y, screen_width, screen_height)
                elif event.finger_id == jump_finger:
                    continue
                elif event.finger_id == quality_finger:
                    continue
                elif event.finger_id == inventory_finger:
                    continue
                elif event.finger_id == save_finger:
                    continue
                elif event.finger_id == look_finger and previous_look is not None:
                    camera.look(x - previous_look[0], y - previous_look[1])
                    previous_look = (x, y)
            elif event.type == pygame.FINGERUP:
                if event.finger_id == joystick_finger:
                    joystick_finger = None
                    joystick_x = joystick_y = 0.0
                if event.finger_id == look_finger:
                    look_finger = None
                    previous_look = None
                if event.finger_id == quality_finger:
                    quality_finger = None
                if event.finger_id == jump_finger:
                    jump_finger = None
                if event.finger_id == action_finger:
                    action_finger = None
                if event.finger_id == inventory_finger:
                    inventory_finger = None
                if event.finger_id == save_finger:
                    save_finger = None
            elif event.type == pygame.MOUSEBUTTONDOWN:
                action = action_button_at(
                    *event.pos, screen_width, screen_height
                )
                if event.button == 1 and action == "mine":
                    mine_requested = True
                elif event.button == 1 and action == "place":
                    place_requested = True
                elif event.button == 1 and save_button_rect(
                    screen_width
                ).collidepoint(event.pos):
                    save_requested = True
                elif event.button == 1 and inventory_button_rect(
                    screen_width
                ).collidepoint(event.pos):
                    inventory.select_next_available()
                elif event.button == 1 and jump_button_rect(
                    screen_width, screen_height
                ).collidepoint(event.pos):
                    jump_requested = True
                elif event.button == 1 and quality_button_rect(screen_width).collidepoint(event.pos):
                    select_next_quality()
                elif event.button == 1 and event.pos[0] < screen_width * 0.45:
                    mouse_joystick = True
                    update_joystick(*event.pos, screen_width, screen_height)
                elif event.button in (1, 3):
                    mouse_look = True
                    previous_look = event.pos
            elif event.type == pygame.MOUSEMOTION:
                if mouse_joystick:
                    update_joystick(*event.pos, screen_width, screen_height)
                elif mouse_look and previous_look is not None:
                    camera.look(
                        event.pos[0] - previous_look[0],
                        event.pos[1] - previous_look[1],
                    )
                    previous_look = event.pos
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    mouse_joystick = False
                    joystick_x = joystick_y = 0.0
                if event.button in (1, 3):
                    mouse_look = False
                    previous_look = None

        if inventory_cycle_requested:
            inventory.select_next_available()
            inventory_cycle_requested = False
        keys = pygame.key.get_pressed()
        move_forward = (
            float(keys[pygame.K_w] or keys[pygame.K_UP])
            - float(keys[pygame.K_s] or keys[pygame.K_DOWN])
            - joystick_y
        )
        move_right = (
            float(keys[pygame.K_d] or keys[pygame.K_RIGHT])
            - float(keys[pygame.K_a] or keys[pygame.K_LEFT])
            + joystick_x
        )
        player.update(
            terrain,
            move_forward,
            move_right,
            camera.yaw,
            delta_time,
            jump=jump_requested or keys[pygame.K_SPACE],
        )
        jump_requested = False
        camera.follow(player.position)

        if mine_requested or place_requested:
            target = terrain.raycast(
                camera.position,
                camera.screen_ray(
                    0.0,
                    -0.36,
                    60.0,
                    renderer.width / renderer.height,
                ),
                max_distance=8.0,
            )
            if mine_requested:
                if target is None:
                    action_message = "No hay bloques al alcance"
                else:
                    hit_block, place_hint = target
                    block_type = terrain.remove_block(hit_block)
                    if block_type is None:
                        action_message = "No se pudo minar"
                    else:
                        inventory.add(block_type)
                        world_changed = True
                        if (
                            place_hint is not None
                            and terrain.block_in_bounds(place_hint)
                        ):
                            last_place_block = place_hint
                        action_message = f"+1 {BLOCK_NAMES[block_type]}"
            elif place_requested:
                place_block = target[1] if target is not None else last_place_block
                if place_block is None:
                    action_message = "No hay espacio para colocar"
                elif not terrain.block_in_bounds(place_block):
                    action_message = "No hay espacio para colocar"
                elif player.intersects_block(terrain, place_block):
                    action_message = "No puedes colocarlo sobre el personaje"
                elif inventory.count(inventory.selected_type) <= 0:
                    action_message = "No tienes bloques de ese tipo"
                else:
                    if inventory.place_block(terrain, player, place_block):
                        last_place_block = None
                        world_changed = True
                        action_message = "Bloque colocado"
                    else:
                        action_message = "Ese espacio ya está ocupado"
        mine_requested = False
        place_requested = False

        environment_accumulator += delta_time
        if environment_accumulator >= 0.4:
            if terrain.flow_fluids(max_updates=12):
                world_changed = True
            environment_accumulator = 0.0

        current_ticks = pygame.time.get_ticks()
        if (
            save_requested
            or (
                world_changed
                and current_ticks - last_save_ticks >= 1_000
            )
            or current_ticks - last_save_ticks >= 15_000
        ):
            try:
                save_game(
                    save_path,
                    terrain,
                    player,
                    inventory,
                    camera,
                    quality_index,
                )
            except (OSError, ValueError) as error:
                action_message = f"No se pudo guardar: {error}"
            else:
                if save_requested:
                    action_message = "Partida guardada"
                last_save_ticks = current_ticks
                world_changed = False
        save_requested = False

        renderer.clear(8, 13, 22)
        view_projection = projection.multiply(camera.view_matrix())
        renderer.submit_batch(terrain, Mat4(), color=(90, 220, 160))
        leg_stride = (
            math.sin(player.walk_phase) * 0.16
            if abs(move_forward) + abs(move_right) > 0.1
            else 0.0
        )
        for mesh, offset, walk_sign in avatar_parts:
            animated_offset = Vec3(
                offset.x,
                offset.y,
                offset.z + leg_stride * walk_sign,
            )
            model_matrix = (
                Mat4.translation(
                    player.position.x,
                    player.position.y,
                    player.position.z,
                )
                .multiply(Mat4.rotation_y(-player.yaw))
                .multiply(Mat4.translation(
                    animated_offset.x,
                    animated_offset.y,
                    animated_offset.z,
                ))
            )
            renderer.submit_batch(mesh, model_matrix)
        renderer.flush(view_projection)
        if scaled_surface.get_size() != screen.get_size():
            scaled_surface = pygame.Surface(screen.get_size(), depth=24)
        pygame.transform.smoothscale(
            renderer.surface,
            screen.get_size(),
            scaled_surface,
        )
        screen.blit(scaled_surface, (0, 0))

        crosshair_x = screen_width // 2
        crosshair_y = int(screen_height * 0.68)
        pygame.draw.line(
            screen,
            (245, 245, 230),
            (crosshair_x - 7, crosshair_y),
            (crosshair_x + 7, crosshair_y),
            2,
        )
        pygame.draw.line(
            screen,
            (245, 245, 230),
            (crosshair_x, crosshair_y - 7),
            (crosshair_x, crosshair_y + 7),
            2,
        )

        jump_rect = jump_button_rect(screen_width, screen_height)
        pygame.draw.circle(
            screen,
            (180, 230, 210),
            jump_rect.center,
            jump_rect.width // 2,
            2,
        )
        jump_text = font.render("SALTO", True, (235, 245, 240))
        screen.blit(jump_text, jump_text.get_rect(center=jump_rect.center))

        for action, center in action_button_centers(screen_width, screen_height).items():
            pygame.draw.circle(screen, (24, 42, 48), center, 36)
            pygame.draw.circle(screen, (180, 230, 210), center, 36, 2)
            label = "MINAR" if action == "mine" else "PONER"
            label_surface = font.render(label, True, (235, 245, 240))
            screen.blit(label_surface, label_surface.get_rect(center=center))

        button_rect = quality_button_rect(screen_width)
        pygame.draw.rect(screen, (24, 42, 48), button_rect, border_radius=10)
        pygame.draw.rect(screen, (180, 230, 210), button_rect, 2, border_radius=10)
        quality_name = QUALITY_LEVELS[quality_index][0]
        render_quality_name = QUALITY_LEVELS[render_quality_index][0]
        quality_label = f"Calidad: {quality_name}"
        if render_quality_index != quality_index:
            quality_label += f" (auto {render_quality_name})"
        quality_text = font.render(
            quality_label,
            True,
            (235, 245, 240),
        )
        screen.blit(quality_text, quality_text.get_rect(center=button_rect.center))

        inventory_rect = inventory_button_rect(screen_width)
        pygame.draw.rect(screen, (24, 42, 48), inventory_rect, border_radius=10)
        pygame.draw.rect(
            screen,
            (180, 230, 210),
            inventory_rect,
            2,
            border_radius=10,
        )
        selected_name = BLOCK_NAMES[inventory.selected_type]
        inventory_text = font.render(
            f"{selected_name} x{inventory.count(inventory.selected_type)} "
            "| toca/Tab para cambiar",
            True,
            (235, 245, 240),
        )
        screen.blit(
            inventory_text,
            inventory_text.get_rect(center=inventory_rect.center),
        )

        save_rect = save_button_rect(screen_width)
        pygame.draw.rect(screen, (24, 42, 48), save_rect, border_radius=10)
        pygame.draw.rect(screen, (180, 230, 210), save_rect, 2, border_radius=10)
        save_text = font.render("GUARDAR", True, (235, 245, 240))
        screen.blit(save_text, save_text.get_rect(center=save_rect.center))

        pygame.draw.circle(
            screen,
            (180, 230, 210),
            (90, screen_height - 90),
            JOYSTICK_RADIUS,
            2,
        )
        pygame.draw.circle(
            screen,
            (80, 140, 120),
            (
                int(90 + joystick_x * JOYSTICK_RADIUS * 0.55),
                int(screen_height - 90 + joystick_y * JOYSTICK_RADIUS * 0.55),
            ),
            22,
        )
        help_text = font.render(
            "Joystick: mover | arrastra: mirar | SALTO: brincar",
            True,
            (235, 245, 240),
        )
        screen.blit(help_text, (16, 68))
        if action_message:
            message = font.render(action_message, True, (255, 235, 170))
            screen.blit(message, (16, 94))
        pygame.display.flip()

    try:
        save_game(
            save_path,
            terrain,
            player,
            inventory,
            camera,
            quality_index,
        )
    except (OSError, ValueError) as error:
        pygame.quit()
        raise RuntimeError(
            f"No se pudo guardar la partida al salir: {error}"
        ) from error
    pygame.quit()


if __name__ == "__main__":
    main()
