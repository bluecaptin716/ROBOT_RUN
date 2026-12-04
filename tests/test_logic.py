import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bullet import Bullet
from enemy import Enemy
from game import Game
from game_object import overlaps
from record import load_best, save_best
from settings import INVINCIBLE_TICKS
from stage import Stage


class LogicTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "record.json"
        self.game = Game(self.path, seed=3)
        self.game.tick({"start"})
        self.player = self.game.player

    def advance(self, ticks, *actions):
        for _ in range(ticks):
            self.game.tick(actions)

    def test_walk_both_directions_and_stop(self):
        p = self.player
        start = p.x
        self.advance(6, "right")
        self.assertGreater(p.x, start)
        self.advance(6, "left")
        self.assertEqual((p.x, p.facing), (start, -1))
        self.advance(5)
        self.assertEqual((p.x, p.sprite), (start, "player_idle"))
        self.advance(70, "left")
        self.assertEqual(p.x, 0)

    def test_walk_frames_and_air_frames(self):
        p = self.player
        frames = set()
        for _ in range(20):
            self.game.tick({"right"})
            frames.add(p.sprite)
        self.assertEqual(frames, {f"player_walk_{i:02}" for i in (1, 2, 3)})
        start_x, start_y = p.x, p.y
        self.game.tick({"jump", "right"})
        self.assertEqual(p.sprite, "player_jump_start")
        self.assertGreater(p.x, start_x)
        self.assertLess(p.y, start_y)
        self.assertFalse(p.jump())
        self.advance(7)
        self.assertEqual(p.sprite, "player_jump_up")
        self.advance(15)
        self.assertEqual(p.sprite, "player_jump_down")
        self.advance(36)
        self.assertTrue(p.grounded)
        self.assertEqual(p.y, start_y)

    def test_shooting_facing_cooldown_and_frames(self):
        p = self.player
        self.game.tick({"shoot"})
        self.assertEqual(p.sprite, "player_shoot_idle")
        self.assertEqual(self.game.bullets[0].facing, 1)
        self.assertIsNone(p.shoot())
        frames = set()
        for _ in range(35):
            self.game.tick({"shoot", "right"})
            frames.add(p.sprite)
        self.assertIn("player_shoot_walk_01", frames)
        self.assertIn("player_shoot_walk_02", frames)
        self.advance(15)
        self.game.tick({"left", "jump", "shoot"})
        self.assertEqual(p.sprite, "player_shoot_jump")
        self.assertEqual(self.game.bullets[-1].facing, -1)
        self.assertLess(self.game.bullets[-1].x, p.x)

    def test_crate_sides_and_top(self):
        p = self.player
        self.game.enemies.clear()
        x, y, w, _ = self.game.stage.crates[0]
        p.x = x - p.width - 6
        self.advance(8, "right")
        self.assertEqual(p.x + p.width, x)
        self.game.tick({"jump", "right"})
        self.advance(12, "right")
        self.advance(45)
        self.assertEqual(p.y + p.height, y)
        self.assertTrue(p.grounded)
        p.place_at_start(self.game.stage)
        p.x = x + w + 2
        self.advance(5, "left")
        self.assertEqual(p.x, x + w)

    def test_platform_landing(self):
        p = self.player
        x, y, _, _ = self.game.stage.platforms[0]
        p.x = x + 8
        self.game.tick({"jump"})
        self.advance(60)
        self.assertEqual(p.y + p.height, y)
        self.assertTrue(p.grounded)

    def test_pits_crossable_and_lethal(self):
        p = self.player
        g = self.game
        g.enemies.clear()
        for ground, next_ground in zip(g.stage.ground, g.stage.ground[1:]):
            edge = ground[0] + ground[2]
            p.place_at_start(g.stage)
            p.x = edge - 14
            g.tick({"jump", "right"})
            self.advance(42, "right")
            self.assertGreater(p.x, next_ground[0])
            self.assertTrue(p.grounded)
        p.place_at_start(g.stage)
        p.x = g.stage.ground[0][2] + 4
        self.advance(80)
        self.assertEqual(g.state, "GAME_OVER")

    def test_spawn_and_patrol_500_layouts(self):
        stage = Stage()
        rng = random.Random(6402)
        prev = None
        for _ in range(500):
            enemies = stage.spawn_enemies(rng)
            self.assertEqual(len(enemies), 6)
            positions = tuple(e.x for e in enemies)
            self.assertNotEqual(positions, prev)
            prev = positions
            for idx, e in enumerate(enemies):
                self.assertEqual(e.hp, 2)
                self.assertLessEqual(e.left, e.x)
                self.assertLessEqual(e.x, e.right)
                self.assertTrue(any(x <= e.left <= e.right + e.width <= x + w
                                    and e.y + e.height == y for x, y, w, _ in stage.ground))
                lane = (e.left, e.y, e.right - e.left + e.width, e.height)
                self.assertTrue(all(not overlaps(lane, wall) for wall in stage.crates))
                self.assertGreater(e.left, stage.start_x + 32)
                self.assertLess(e.right + e.width, stage.exit[0] - 32)
                for other in enemies[idx+1:]:
                    self.assertLessEqual(e.right + e.width, other.left)

    def test_patrol_bounces_at_both_ends(self):
        e = Enemy(220, 200, 210, 230)
        directions = set()
        for _ in range(160):
            old = e.x
            e.update()
            self.assertGreaterEqual(e.x, e.left)
            self.assertLessEqual(e.x, e.right)
            directions.add(e.x > old)
        self.assertEqual(directions, {True, False})

    def test_contact_invulnerability_and_death(self):
        g = self.game
        p = self.player
        g.enemies = [Enemy(p.x, 200, p.x, p.x)]
        self.assertIn("hurt", g.tick())
        self.advance(INVINCIBLE_TICKS - 1)
        self.assertEqual(p.hp, 4)
        g.tick()
        self.assertEqual(p.hp, 3)
        self.advance(INVINCIBLE_TICKS * 3)
        self.assertEqual((p.hp, g.state), (0, "GAME_OVER"))

    def test_two_hits_remove_one_enemy_and_both_bullets(self):
        g = self.game
        e = Enemy(72, 200, 70, 75)
        g.enemies = [e]
        self.advance(14, "shoot")
        self.assertEqual((e.hp, len(g.bullets)), (1, 0))
        self.advance(14, "shoot")
        self.assertEqual((g.enemies, g.bullets), ([], []))

    def test_bullets_stop_at_wall_and_map_limits(self):
        stage = self.game.stage
        x, y, _, _ = stage.crates[0]
        e = Enemy(x + 30, 200, x + 30, x + 32)
        bullet = Bullet(x - 9, y + 2, 1)
        self.assertFalse(bullet.update(stage, [e]))
        self.assertEqual(e.hp, 2)
        self.assertFalse(Bullet(stage.width - 1, 60, 1).update(stage, []))
        self.assertFalse(Bullet(-6, 60, -1).update(stage, []))

    def test_transition_freeze_countdown_and_records_25_stages(self):
        g = self.game
        stage = g.stage
        self.player.hp = 3
        for number in range(1, 26):
            positions = tuple(e.x for e in g.enemies)
            g.bullets = [Bullet(40, 60, 1)]
            g.player.x = stage.exit[0]
            self.assertIn("clear", g.tick())
            self.assertEqual((g.state, g.best_stage), ("STAGE_CLEAR", number))
            frozen = [(e.x, e.y) for e in g.enemies]
            self.advance(30, "left", "shoot")
            for count in (3, 2, 1):
                self.assertEqual((g.state, g.countdown), ("COUNTDOWN", count))
                self.assertEqual(frozen, [(e.x, e.y) for e in g.enemies])
                self.advance(60, "left", "shoot")
            self.assertIs(g.stage, stage)
            self.assertEqual((g.state, g.stage_number, g.player.hp), ("PLAYING", number + 1, 3))
            self.assertEqual((g.player.x, len(g.enemies), len(g.bullets)), (stage.start_x, 6, 0))
            self.assertNotEqual(positions, tuple(e.x for e in g.enemies))
        g.player.hp = 0
        g.tick()
        self.assertEqual((g.state, g.stage_number, g.best_stage), ("GAME_OVER", 26, 26))
        g.tick({"restart"})
        self.assertEqual((g.stage_number, g.best_stage, g.player.hp), (1, 26, 5))
        self.assertEqual(json.loads(self.path.read_text())["best_stage"], 26)
        self.assertEqual(Game(self.path).best_stage, 26)

    def test_camera_tracks_center_and_stops_at_both_ends(self):
        self.assertEqual(self.game.camera_x, 0)
        self.player.x = 500
        self.assertEqual(self.game.camera_x, self.player.x + self.player.width // 2 - 120)
        self.player.x = self.game.stage.width - self.player.width
        self.assertEqual(self.game.camera_x + 240, self.game.stage.width)

    def test_missing_damaged_and_stale_records(self):
        path = self.path.with_name("other.json")
        self.assertEqual(load_best(path), 0)
        for data in ("{", "[]", '{"best_stage":true}', '{"best_stage":-2}'):
            path.write_text(data)
            self.assertEqual(load_best(path), 0)
        self.assertEqual(save_best(path, 7), 7)
        self.assertEqual(save_best(path, 3), 7)
        self.assertEqual(load_best(path), 7)

    def test_relaunch_loads_highest_reached_stage(self):
        folder = Path(__file__).resolve().parents[1]
        play = ("from game import Game; import sys; g=Game(sys.argv[1]); "
                "g.tick({'start'}); g.player.x=g.stage.exit[0]; g.tick(); "
                "[g.tick() for _ in range(210)]; print(g.stage_number)")
        reopen = "from game import Game; import sys; print(Game(sys.argv[1]).best_stage)"
        for script in (play, reopen):
            value = subprocess.check_output(
                [sys.executable, "-c", script, str(self.path)], cwd=folder, text=True)
            self.assertEqual(value.strip(), "2")
