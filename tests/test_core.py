import unittest

from game.core import World, create_world


class WorldTests(unittest.TestCase):
    def test_campaign_world_contains_player_and_enemies(self):
        world = create_world("campaign", mission=0)

        self.assertEqual(world.mode, "campaign")
        self.assertEqual(world.mission, 0)
        self.assertGreaterEqual(len(world.enemies), 2)
        self.assertEqual(world.player.health, 100)

    def test_player_cannot_move_through_a_wall(self):
        world = create_world("campaign", mission=0)
        start = (world.player.x, world.player.y)

        # The first mission starts against the left wall; a large strafe left
        # must not put the player inside it.
        world.move_player(strafe=-10.0)

        self.assertFalse(world.map.is_wall(world.player.x, world.player.y))
        self.assertNotEqual((world.player.x, world.player.y), start)

    def test_firing_consumes_ammo_and_defeats_a_visible_enemy(self):
        world = create_world("campaign", mission=0)
        target = world.enemies[0]
        world.player.x = target.x - 1.0
        world.player.y = target.y
        world.player.angle = 0.0
        world.enemies = [target]
        before = world.player.magazines["pistol"]

        world.fire()

        self.assertEqual(world.player.magazines["pistol"], before - 1)
        self.assertEqual(world.status, "won")
        self.assertEqual(world.score, 100)

    def test_reload_moves_ammo_from_reserve_to_magazine(self):
        world = create_world("campaign", mission=0)
        world.player.magazines["pistol"] = 2
        reserve_before = world.player.reserves["pistol"]

        world.reload()

        self.assertEqual(world.player.magazines["pistol"], 12)
        self.assertEqual(world.player.reserves["pistol"], reserve_before - 10)

    def test_all_campaign_enemies_start_in_open_cells(self):
        for mission in (0, 1):
            with self.subTest(mission=mission):
                world = create_world("campaign", mission=mission)

                self.assertTrue(all(not world.map.is_wall(enemy.x, enemy.y) for enemy in world.enemies))

    def test_sandbox_spawns_a_wave(self):
        world = create_world("sandbox")
        world.spawn_wave()

        self.assertEqual(world.mode, "sandbox")
        self.assertEqual(world.wave, 1)
        self.assertGreaterEqual(len(world.enemies), 2)

    def test_all_sandbox_wave_enemies_start_in_open_cells(self):
        world = create_world("sandbox")

        for _ in range(6):
            world.spawn_wave()
            with self.subTest(wave=world.wave):
                self.assertTrue(all(not world.map.is_wall(enemy.x, enemy.y) for enemy in world.enemies))

    def test_spawn_wave_resumes_play_after_a_cleared_wave(self):
        world = create_world("sandbox")
        world.spawn_wave()
        world.enemies = []
        world.status = "won"

        world.spawn_wave()

        self.assertEqual(world.status, "playing")
        self.assertEqual(world.wave, 2)
        self.assertEqual(len(world.enemies), 4)


if __name__ == "__main__":
    unittest.main()
