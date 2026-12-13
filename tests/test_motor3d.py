import unittest

from motor3d import (
    AdaptiveQualityController,
    Camera3D,
    Mat4,
    Mesh,
    RenderCore,
    Vec3,
    VoxelInventory,
    VoxelPlayer,
    VoxelTerrainMesh,
    create_box_mesh,
    create_cube_mesh,
    create_ellipsoid_mesh,
    create_voxel_terrain,
)


class Motor3DTests(unittest.TestCase):
    def test_matrix_composition_rotates_then_translates(self):
        model = Mat4.translation(4, 2, -3).multiply(
            Mat4.rotation_y(3.141592653589793 / 2)
        )
        transformed, _ = model.transform_vec3(Vec3(1, 0, 0))

        self.assertAlmostEqual(transformed.x, 4)
        self.assertAlmostEqual(transformed.y, 2)
        self.assertAlmostEqual(transformed.z, -2)

    def test_wireframe_cube_renders_into_framebuffer(self):
        renderer = RenderCore(64, 64)
        projection = Mat4.perspective(60, 1, 0.1, 100)
        renderer.submit_batch(
            create_cube_mesh(1),
            Mat4.translation(0, 0, -3),
        )

        renderer.flush(projection)

        self.assertEqual(len(renderer.framebuffer), 64 * 64 * 3)
        self.assertTrue(any(renderer.framebuffer))
        self.assertEqual(renderer.batch_queue, [])

    def test_line_far_outside_frame_is_clipped(self):
        renderer = RenderCore(8, 8)

        renderer.draw_line(-1000000, 3, 1000000, 3, (20, 40, 60))

        self.assertEqual(renderer.framebuffer[3 * 8 * 3:4 * 8 * 3],
                         bytes((20, 40, 60)) * 8)
        self.assertEqual(sum(value != 0 for value in renderer.framebuffer), 8 * 3)

    def test_invalid_framebuffer_dimensions_are_rejected(self):
        with self.assertRaises(ValueError):
            RenderCore(0, 8)

    def test_adaptive_quality_lowers_under_load_and_recovers_with_headroom(self):
        quality = AdaptiveQualityController(3)

        for _ in range(4):
            self.assertEqual(quality.update(32), 3)
        self.assertEqual(quality.update(32), 2)

        for _ in range(89):
            self.assertEqual(quality.update(12), 2)
        self.assertEqual(quality.update(12), 3)

    def test_manual_quality_selection_sets_a_new_adaptive_limit(self):
        quality = AdaptiveQualityController(3)
        quality.select(1)

        for _ in range(120):
            quality.update(5)

        self.assertEqual(quality.current_index, 1)

    def test_look_at_places_target_in_front_of_camera(self):
        view = Mat4.look_at(Vec3(0, 0, 5), Vec3(0, 0, 0))
        target_in_camera_space, _ = view.transform_vec3(Vec3(0, 0, 0))

        self.assertAlmostEqual(target_in_camera_space.x, 0)
        self.assertAlmostEqual(target_in_camera_space.y, 0)
        self.assertAlmostEqual(target_in_camera_space.z, -5)

    def test_camera_moves_forward_and_clamps_look_angle(self):
        camera = Camera3D(position=Vec3())
        camera.move(forward=1, right=0, vertical=0, delta_time=1, speed=2)
        camera.look(0, 100000)

        self.assertAlmostEqual(camera.position.z, -2)
        self.assertGreaterEqual(camera.pitch, -1.45)

    def test_follow_camera_tracks_the_latest_target_position(self):
        camera = Camera3D()
        camera.follow(Vec3(0, 0, 0), distance=6, height=0.6)
        first_x = camera.position.x
        camera.follow(Vec3(2, 0, 0))

        self.assertAlmostEqual(camera.position.x, first_x + 2)

    def test_follow_camera_screen_ray_can_reach_terrain(self):
        terrain = create_voxel_terrain(12, 12)
        player = VoxelPlayer(terrain)
        camera = Camera3D()
        camera.follow(player.position, distance=6, height=0.6, look_height=1.15)
        direction = camera.screen_ray(0, -0.36, 60, 4 / 3)

        self.assertIsNotNone(terrain.raycast(camera.position, direction, 8))

    def test_voxel_player_moves_jumps_and_lands_on_terrain(self):
        terrain = create_voxel_terrain(12, 12)
        player = VoxelPlayer(terrain)
        start_z = player.position.z
        start_y = player.position.y

        player.update(terrain, 1, 0, 0, 0.1)
        self.assertLess(player.position.z, start_z)
        player.update(terrain, 0, 0, 0, 0.05, jump=True)
        self.assertGreater(player.position.y, start_y)
        self.assertFalse(player.grounded)

        for _ in range(40):
            player.update(terrain, 0, 0, 0, 0.05)

        self.assertTrue(player.grounded)
        self.assertAlmostEqual(
            player.position.y,
            player._floor_at(terrain, player.position.x, player.position.z),
        )

    def test_voxel_player_cannot_walk_outside_terrain(self):
        terrain = create_voxel_terrain(12, 12)
        player = VoxelPlayer(terrain)
        player.position = Vec3(0, terrain.surface_height(0, 5.5), 5.5)

        player.update(terrain, -1, 0, 0, 0.1)

        self.assertAlmostEqual(player.position.z, 5.5)

    def test_voxel_terrain_raycast_and_block_editing(self):
        terrain = VoxelTerrainMesh(8, 8, {(4, 0, 4)})
        hit = terrain.raycast(
            Vec3(0, -1, 3.5),
            Vec3(0, 0, -1),
            max_distance=6,
        )

        self.assertEqual(hit, ((4, 0, 4), (4, 0, 5)))
        self.assertEqual(terrain.block_type(hit[0]), "grass")
        self.assertTrue(terrain.add_block(hit[1]))
        self.assertEqual(terrain.block_type(hit[1]), "dirt")
        self.assertFalse(terrain.add_block(hit[1]))
        self.assertEqual(terrain.remove_block(hit[0]), "grass")
        self.assertFalse(terrain.remove_block(hit[0]))
        self.assertIsNone(terrain.surface_height(0, 0))

    def test_water_flows_down_and_does_not_raise_the_ground(self):
        ground = {(x, 0, z) for x in range(3) for z in range(3)}
        terrain = VoxelTerrainMesh(3, 3, ground, offset_y=0)
        terrain.add_block((1, 3, 1), "water")

        self.assertTrue(terrain.flow_fluids(max_updates=1))

        self.assertIsNone(terrain.block_type((1, 3, 1)))
        self.assertEqual(terrain.block_type((1, 2, 1)), "water")
        self.assertEqual(terrain.surface_height(0, 0), 1)

    def test_water_spreads_sideways_with_a_finite_level(self):
        ground = {(x, 0, z) for x in range(3) for z in range(3)}
        terrain = VoxelTerrainMesh(3, 3, ground, offset_y=0)
        terrain.add_block((1, 1, 1), "water")

        self.assertTrue(terrain.flow_fluids(max_updates=1))

        self.assertEqual(terrain.fluid_levels[(1, 1, 1)], 3)
        self.assertEqual(terrain.fluid_levels[(0, 1, 1)], 1)

    def test_water_does_not_block_player_collision(self):
        ground = {(x, 0, z) for x in range(3) for z in range(3)}
        terrain = VoxelTerrainMesh(3, 3, ground, offset_y=0)
        terrain.add_block((1, 1, 1), "water")
        player = VoxelPlayer(terrain)

        self.assertFalse(player.intersects_block(terrain, (1, 1, 1)))

    def test_inventory_collects_selects_and_consumes_blocks(self):
        inventory = VoxelInventory()

        self.assertEqual(inventory.total(), 0)
        self.assertFalse(inventory.consume_selected())
        inventory.add("stone")
        self.assertEqual(inventory.selected_type, "stone")
        inventory.add("dirt", 2)
        self.assertEqual(inventory.total(), 3)
        self.assertEqual(inventory.select_next_available(), "dirt")
        self.assertTrue(inventory.consume_selected())
        self.assertEqual(inventory.count("dirt"), 1)
        self.assertTrue(inventory.consume_selected())
        self.assertEqual(inventory.selected_type, "stone")

    def test_mined_block_can_be_placed_back_and_spends_inventory(self):
        terrain = create_voxel_terrain(12, 12)
        player = VoxelPlayer(terrain)
        inventory = VoxelInventory()
        camera = Camera3D()
        camera.follow(
            player.position,
            distance=6,
            height=0.6,
            look_height=1.15,
        )
        ray = camera.screen_ray(0, -0.36, 60, 4 / 3)
        target = terrain.raycast(camera.position, ray, 8)
        self.assertIsNotNone(target)

        hit_block, adjacent_block = target
        mined_type = terrain.remove_block(hit_block)
        inventory.add(mined_type)
        self.assertIsNone(terrain.raycast(camera.position, ray, 8))

        self.assertTrue(inventory.place_block(terrain, player, adjacent_block))
        self.assertEqual(terrain.block_type(adjacent_block), mined_type)
        self.assertEqual(inventory.count(mined_type), 0)

    def test_player_prevents_placing_blocks_inside_its_body(self):
        terrain = VoxelTerrainMesh(
            8,
            8,
            {(x, 0, z) for x in (3, 4) for z in (3, 4)},
        )
        player = VoxelPlayer(terrain, Vec3(0.5, 0, 0.5))

        self.assertTrue(player.intersects_block(terrain, (4, 1, 4)))
        self.assertFalse(player.intersects_block(terrain, (0, 0, 0)))

    def test_box_mesh_has_solid_faces_for_avatar_parts(self):
        box = create_box_mesh(0.5, 1.0, 0.5, (100, 150, 200))

        self.assertEqual(len(box.faces), 12)
        self.assertEqual(len(box.face_colors), len(box.faces))
        self.assertTrue(box.cull_backfaces)

    def test_ellipsoid_mesh_has_solid_low_poly_faces(self):
        head = create_ellipsoid_mesh(0.25, 0.3, 0.24, (235, 190, 145))

        self.assertGreater(len(head.faces), 0)
        self.assertEqual(len(head.faces), len(head.face_colors))
        self.assertTrue(head.cull_backfaces)

    def test_voxel_terrain_builds_one_connected_mesh(self):
        terrain = create_voxel_terrain(5, 5)

        self.assertGreater(len(terrain.vertices), 0)
        self.assertGreater(len(terrain.faces), 0)
        self.assertEqual(len(terrain.faces), len(terrain.face_colors))
        self.assertTrue(all(
            0 <= vertex_index < len(terrain.vertices)
            for face in terrain.faces
            for vertex_index in face
        ))

    def test_voxel_terrain_renders_colored_solid_faces(self):
        width, height = 160, 120
        renderer = RenderCore(width, height)
        terrain = create_voxel_terrain(12, 12)
        projection = Mat4.perspective(60, width / height, 0.1, 80)
        renderer.submit_batch(terrain, Mat4())

        renderer.flush(projection.multiply(Camera3D().view_matrix()))

        rendered_colors = {
            tuple(renderer.framebuffer[index:index + 3])
            for index in range(0, len(renderer.framebuffer), 3)
        }
        self.assertIn((78, 165, 75), rendered_colors)

    def test_solid_faces_use_depth_buffer(self):
        vertices = [
            Vec3(-0.8, -0.8, 0.5),
            Vec3(0.8, -0.8, 0.5),
            Vec3(0.0, 0.8, 0.5),
            Vec3(-0.8, -0.8, -0.5),
            Vec3(0.8, -0.8, -0.5),
            Vec3(0.0, 0.8, -0.5),
        ]
        mesh = Mesh(
            vertices,
            [],
            [(0, 1, 2), (3, 4, 5)],
            [(220, 20, 20), (20, 200, 30)],
        )
        renderer = RenderCore(32, 32)
        renderer.submit_batch(mesh, Mat4())

        renderer.flush(Mat4())

        center = (16 * 32 + 16) * 3
        self.assertEqual(
            renderer.framebuffer[center:center + 3],
            bytes((20, 200, 30)),
        )


if __name__ == "__main__":
    unittest.main()
