import math
import sys
import time
from pathlib import Path

import pygame

from motor3d import (
    Camera3D,
    Mat4,
    PygameRenderCore,
    Vec3,
    create_box_mesh,
    create_ellipsoid_mesh,
    create_voxel_terrain,
)


QUALITY_LEVELS = (
    ("Baja", 160, 120),
    ("Media", 240, 180),
    ("Alta", 320, 240),
    ("Máxima", 480, 360),
)
WARMUP_SECONDS = 1.0
MEASURE_SECONDS = 3.0


def main():
    pygame.init()
    screen = pygame.display.set_mode((800, 600), pygame.RESIZABLE)
    pygame.display.set_caption("Prueba de rendimiento - Arxez 3D")
    font = pygame.font.Font(None, 30)
    small_font = pygame.font.Font(None, 23)
    display_surface = pygame.Surface(screen.get_size(), depth=24)
    terrain = create_voxel_terrain(12, 12)
    camera = Camera3D()
    camera.follow(Vec3(), distance=6.0, height=0.6, look_height=1.15)
    avatar_parts = (
        (create_ellipsoid_mesh(0.30, 0.42, 0.20, (40, 130, 220)),
         Vec3(0, 1.02, 0)),
        (create_ellipsoid_mesh(0.25, 0.32, 0.24, (235, 190, 145)),
         Vec3(0, 1.67, 0)),
        (create_box_mesh(0.27, 0.13, 0.39, (40, 45, 55)),
         Vec3(0, 0.07, -0.04)),
    )
    results = []
    running = True
    aborted = False

    def draw_status(title, detail, result_lines):
        screen.fill((12, 20, 28))
        screen.blit(font.render(title, True, (235, 245, 240)), (24, 24))
        screen.blit(small_font.render(detail, True, (180, 210, 200)), (24, 64))
        for index, line in enumerate(result_lines):
            screen.blit(
                small_font.render(line, True, (230, 235, 225)),
                (24, 112 + index * 34),
            )
        pygame.display.flip()

    def copy_report_to_clipboard(report_text):
        report_path = Path(__file__).with_name("resultados_rendimiento.txt")
        try:
            report_path.write_text(report_text, encoding="utf-8")
        except OSError:
            report_saved = False
        else:
            report_saved = True

        try:
            pygame.scrap.init()
            pygame.scrap.put(pygame.SCRAP_TEXT, report_text.encode("utf-8"))
        except (AttributeError, OSError, pygame.error):
            if report_saved:
                return f"Portapapeles no disponible. Respaldo: {report_path}"
            return "No se pudo copiar ni guardar el reporte"

        if report_saved:
            return f"Copiado. Respaldo guardado: {report_path.name}"
        return "Resultados copiados al portapapeles"

    try:
        for quality_name, width, height in QUALITY_LEVELS:
            renderer = PygameRenderCore(width, height)
            projection = Mat4.perspective(60.0, width / height, 0.1, 80.0)
            started = time.perf_counter()
            measurement_started = None
            frame_count = 0
            phase = "Preparando"
            while running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                        aborted = True
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        running = False
                        aborted = True
                if not running:
                    break

                frame_started = time.perf_counter()
                elapsed = frame_started - started
                if measurement_started is None and elapsed < WARMUP_SECONDS:
                    phase = "Calentando"
                elif measurement_started is None:
                    measurement_started = frame_started
                    phase = "Midiendo"
                elif frame_started - measurement_started >= MEASURE_SECONDS:
                    break
                else:
                    phase = "Midiendo"

                camera.yaw = math.sin(elapsed * 0.6) * 0.12
                camera.follow(Vec3(), distance=6.0, height=0.6, look_height=1.15)
                renderer.clear(8, 13, 22)
                view_projection = projection.multiply(camera.view_matrix())
                renderer.submit_batch(terrain, Mat4())
                for mesh, offset in avatar_parts:
                    model = Mat4.translation(offset.x, offset.y, offset.z)
                    renderer.submit_batch(mesh, model)
                renderer.flush(view_projection)

                if display_surface.get_size() != screen.get_size():
                    display_surface = pygame.Surface(screen.get_size(), depth=24)
                pygame.transform.smoothscale(
                    renderer.surface,
                    screen.get_size(),
                    display_surface,
                )
                screen.blit(display_surface, (0, 0))
                lines = [
                    f"{name}: {fps:.1f} FPS | {frame_ms:.1f} ms"
                    for name, fps, frame_ms in results
                ]
                remaining = max(
                    0.0,
                    WARMUP_SECONDS + MEASURE_SECONDS - elapsed,
                )
                draw_status(
                    f"Probando calidad {quality_name} ({width}x{height})",
                    f"{phase} - {remaining:.0f} segundos restantes. ESC cancela.",
                    lines,
                )
                if measurement_started is not None:
                    frame_count += 1

            if not running:
                break
            measured_seconds = time.perf_counter() - measurement_started
            fps = frame_count / measured_seconds if measured_seconds > 0 else 0.0
            frame_ms = 1000.0 / fps if fps else 0.0
            results.append((quality_name, fps, frame_ms))

        if not aborted:
            lines = [
                f"{name}: {fps:.1f} FPS | {frame_ms:.1f} ms por cuadro"
                for name, fps, frame_ms in results
            ]
            if results:
                lowest = min(results, key=lambda result: result[1])
                lines.append(f"Más exigente: {lowest[0]}")
            report_lines = [
                "Prueba de rendimiento Arxez 3D",
                f"Plataforma: {sys.platform}",
                f"Pygame: {pygame.version.ver}",
                *[
                    f"{name}: {fps:.1f} FPS, {frame_ms:.1f} ms/cuadro"
                    for name, fps, frame_ms in results
                ],
            ]
            report_text = "\n".join(report_lines)
            copy_button = pygame.Rect(24, 420, 230, 56)
            copy_status = ""

            def draw_results():
                detail = copy_status or "Toca COPIAR o pulsa C. ESC cierra."
                draw_status("Resultados de rendimiento", detail, lines)
                pygame.draw.rect(
                    screen,
                    (24, 95, 74),
                    copy_button,
                    border_radius=10,
                )
                pygame.draw.rect(
                    screen,
                    (180, 230, 210),
                    copy_button,
                    2,
                    border_radius=10,
                )
                button_text = font.render("COPIAR RESULTADOS", True, (245, 250, 245))
                screen.blit(
                    button_text,
                    button_text.get_rect(center=copy_button.center),
                )
                pygame.display.flip()

            draw_results()
            waiting = True
            while waiting:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        waiting = False
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            waiting = False
                        elif event.key == pygame.K_c:
                            copy_status = copy_report_to_clipboard(report_text)
                            draw_results()
                    elif event.type == pygame.MOUSEBUTTONDOWN:
                        if event.button == 1 and copy_button.collidepoint(event.pos):
                            copy_status = copy_report_to_clipboard(report_text)
                            draw_results()
                    elif event.type == pygame.FINGERDOWN:
                        position = (
                            int(event.x * screen.get_width()),
                            int(event.y * screen.get_height()),
                        )
                        if copy_button.collidepoint(position):
                            copy_status = copy_report_to_clipboard(report_text)
                            draw_results()
                pygame.time.wait(30)
    finally:
        pygame.quit()

    if results:
        print("Resultados de rendimiento")
        for name, fps, frame_ms in results:
            print(f"{name}: {fps:.1f} FPS, {frame_ms:.1f} ms/cuadro")
    return 0


if __name__ == "__main__":
    sys.exit(main())
