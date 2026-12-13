import unittest

try:
    import pygame
except ModuleNotFoundError:
    pygame = None

from motor3d import (
    Camera3D,
    Mat4,
    Mesh,
    PygameRenderCore,
    Vec3,
    create_voxel_terrain,
)


@unittest.skipIf(pygame is None, "Pygame is not installed")
class PygameRenderCoreTests(unittest.TestCase):
    def setUp(self):
        pygame.init()

    def tearDown(self):
        pygame.quit()

    def test_native_renderer_draws_near_triangles_over_far_triangles(self):
        renderer = PygameRenderCore(32, 32)
        far_triangle = Mesh(
            [
                Vec3(-0.8, -0.8, 0.5),
                Vec3(0.8, -0.8, 0.5),
                Vec3(0.0, 0.8, 0.5),
            ],
            [],
            [(0, 1, 2)],
            [(220, 20, 20)],
        )
        near_triangle = Mesh(
            [
                Vec3(-0.8, -0.8, -0.5),
                Vec3(0.8, -0.8, -0.5),
                Vec3(0.0, 0.8, -0.5),
            ],
            [],
            [(0, 1, 2)],
            [(20, 200, 30)],
        )
        renderer.submit_batch(far_triangle, Mat4())
        renderer.submit_batch(near_triangle, Mat4())

        renderer.flush(Mat4())

        self.assertEqual(renderer.surface.get_at((16, 16))[:3], (20, 200, 30))
        self.assertEqual(renderer.batch_queue, [])

    def test_native_renderer_keeps_voxel_terrain_face_colors(self):
        width, height = 160, 120
        renderer = PygameRenderCore(width, height)
        projection = Mat4.perspective(60, width / height, 0.1, 80)
        terrain = create_voxel_terrain(12, 12)
        renderer.submit_batch(terrain, Mat4())

        renderer.flush(projection.multiply(Camera3D().view_matrix()))

        rendered_colors = {
            renderer.surface.get_at((x, y))[:3]
            for x in range(width)
            for y in range(height)
        }
        self.assertIn((78, 165, 75), rendered_colors)


if __name__ == "__main__":
    unittest.main()
