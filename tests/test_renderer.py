import io
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

from PIL import Image, ImageColor, ImageOps

from game import Game
from renderer import GOLD, MINT, WHITE, Renderer


class RendererTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.renderer = Renderer()

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.game = Game(self.folder / "record.json", seed=14)

    def test_resolution_and_distinct_state_screens(self):
        images = []
        for state in ("START", "PLAYING", "STAGE_CLEAR", "COUNTDOWN", "GAME_OVER"):
            self.game.state = state
            frame = self.renderer.render(self.game)
            self.assertEqual(frame.size, (240, 240))
            self.assertEqual(frame.mode, "RGB")
            images.append(frame.tobytes())
        self.assertEqual(len(set(images)), 5)

    def test_player_sprite_mirrors_and_feet_align(self):
        for (name, facing), right in self.renderer.player.items():
            if facing == 1:
                left = self.renderer.player[name, -1]
                self.assertEqual(left.tobytes(), ImageOps.mirror(right).tobytes())
                self.assertEqual(right.getchannel("A").getbbox()[3], right.height)
                self.assertEqual(right.getpixel((0, 0))[3], 0)
                source = self.renderer.root / "player" / f"{name}.png"
                with Image.open(source) as original:
                    palette = {color for _, color in original.convert("RGBA").getcolors(4096)}
                scaled = {color for _, color in right.getcolors(4096)}
                self.assertLessEqual(scaled, palette | {(0, 0, 0, 0)})

    def test_current_stage_and_best_pixels(self):
        self.game.tick({"start"})
        self.game.stage_number = 7
        self.game.best_stage = 10
        frame = self.renderer.render(self.game)
        for x, digits, color in ((102, "07", WHITE), (194, "10", GOLD)):
            mask = self.renderer._mask(digits, 2)
            area = frame.crop((x, 6, x + mask.width, 6 + mask.height))
            target = ImageColor.getrgb(color)
            actual = [255 if area.getpixel((i, j)) == target else 0
                      for j in range(area.height) for i in range(area.width)]
            self.assertEqual(bytes(actual), mask.tobytes())
        self.assertEqual(frame.getpixel((10, 16)), ImageColor.getrgb(MINT))
        self.game.player.hp = 0
        after = self.renderer.render(self.game)
        self.assertNotEqual(frame.getpixel((10, 16)), after.getpixel((10, 16)))

    def test_missing_png_still_renders_every_state(self):
        log = io.StringIO()
        with redirect_stderr(log):
            renderer = Renderer(self.folder)
        for filename in ("player_idle.png", "bullet.png", "factory.png", "font.png"):
            self.assertIn(filename, log.getvalue())
        self.assertEqual(renderer.render(self.game).size, (240, 240))
        self.game.tick({"start"})
        self.assertEqual(renderer.render(self.game).size, (240, 240))

    def test_camera_clamps_and_actor_is_centered(self):
        self.game.tick({"start"})
        self.game.enemies.clear()
        player = self.game.player
        for x, expected in ((0, 0), (500, 389), (1390, 1168)):
            player.x = x
            self.assertEqual(self.game.camera_x, expected)
            frame = self.renderer.render(self.game)
            sprite = self.renderer.player["player_idle", 1]
            sx, sy = next((i,j) for j in range(sprite.height) for i in range(sprite.width)
                          if sprite.getpixel((i,j))[2] > 160 and sprite.getpixel((i,j))[3] == 255)
            px = round(x + player.width/2 - sprite.width/2 - expected) + sx
            py = round(player.y + player.height - sprite.height) + sy
            self.assertEqual(frame.getpixel((px, py)), sprite.getpixel((sx, sy))[:3])

    def test_platform_prompts_and_death_record(self):
        self.game.state = "GAME_OVER"
        self.game.stage_number = 7
        self.game.best_stage = 10
        desktop = self.renderer.render(self.game)
        lcd = self.renderer.render(self.game, pi=True)
        self.assertNotEqual(desktop.crop((15, 173, 225, 197)).tobytes(),
                            lcd.crop((15, 173, 225, 197)).tobytes())
        self.game.stage_number = 6
        other = self.renderer.render(self.game)
        self.assertNotEqual(desktop.crop((20, 117, 220, 131)).tobytes(),
                            other.crop((20, 117, 220, 131)).tobytes())
        self.assertEqual(desktop.crop((20, 147, 220, 154)).tobytes(),
                         other.crop((20, 147, 220, 154)).tobytes())


if __name__ == "__main__":
    unittest.main()
