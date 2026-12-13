import json
import tempfile
import unittest
from pathlib import Path

from motor3d import Camera3D, Vec3, VoxelInventory, VoxelPlayer, create_voxel_terrain
from savegame import SaveFormatError, load_game, save_game


class SaveGameTests(unittest.TestCase):
    def setUp(self):
        self.terrain = create_voxel_terrain(4, 4)
        self.player = VoxelPlayer(self.terrain)
        self.inventory = VoxelInventory()
        self.inventory.add("stone", 2)
        self.camera = Camera3D(yaw=0.7, pitch=-0.4)
        self.quality_index = 2
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "arxez_save.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_round_trip_restores_world_player_inventory_and_camera(self):
        self.player.position = Vec3(0.25, 1.5, -0.5)
        self.player.velocity_y = 0.75
        self.player.grounded = False
        self.player.yaw = 1.2
        self.terrain.remove_block((0, 0, 0))
        self.terrain.add_block((1, 3, 1), "dirt")
        self.terrain.add_block((2, 20, 2), "water")
        self.terrain.fluid_levels[(2, 20, 2)] = 2

        save_game(
            self.path,
            self.terrain,
            self.player,
            self.inventory,
            self.camera,
            self.quality_index,
        )
        loaded = load_game(self.path)

        self.assertEqual(loaded["terrain"]["blocks"], self.terrain.blocks)
        self.assertEqual(
            loaded["terrain"]["fluid_levels"],
            self.terrain.fluid_levels,
        )
        self.assertEqual(loaded["player"]["position"], [0.25, 1.5, -0.5])
        self.assertEqual(loaded["player"]["camera_yaw"], 0.7)
        self.assertEqual(loaded["player"]["camera_pitch"], -0.4)
        self.assertEqual(loaded["inventory"]["counts"]["stone"], 2)
        self.assertEqual(loaded["quality_index"], 2)

    def test_missing_save_returns_none(self):
        self.assertIsNone(load_game(self.path))

    def test_invalid_json_is_reported(self):
        self.path.write_text("{", encoding="utf-8")

        with self.assertRaises(SaveFormatError):
            load_game(self.path)

    def test_version_one_saves_migrate_to_the_expanded_material_list(self):
        save_game(
            self.path,
            self.terrain,
            self.player,
            self.inventory,
            self.camera,
            self.quality_index,
        )
        data = json.loads(self.path.read_text(encoding="utf-8"))
        data["version"] = 1
        data["terrain"].pop("fluid_levels")
        data["inventory"]["counts"] = {
            key: value
            for key, value in data["inventory"]["counts"].items()
            if key in ("grass", "dirt", "stone")
        }
        self.path.write_text(json.dumps(data), encoding="utf-8")

        loaded = load_game(self.path)

        self.assertEqual(loaded["inventory"]["counts"]["water"], 0)
        self.assertEqual(loaded["terrain"]["fluid_levels"], {})

    def test_out_of_bounds_block_is_rejected(self):
        save_game(
            self.path,
            self.terrain,
            self.player,
            self.inventory,
            self.camera,
            self.quality_index,
        )
        data = json.loads(self.path.read_text(encoding="utf-8"))
        data["terrain"]["blocks"][0][0] = data["terrain"]["width"]
        self.path.write_text(json.dumps(data), encoding="utf-8")

        with self.assertRaises(SaveFormatError):
            load_game(self.path)


if __name__ == "__main__":
    unittest.main()
