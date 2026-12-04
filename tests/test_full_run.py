import tempfile
import unittest
from pathlib import Path

from game import Game


JUMP_AT = (133, 209, 355, 501, 577, 739, 865, 941, 1055, 1181, 1257)
WAITS = (
    {300: 91}, {1010: 21}, {}, {300: 98, 690: 147},
    {1010: 42, 1156: 7}, {1010: 98, 1156: 7}, {1010: 140, 1156: 7},
    {690: 161}, {1010: 140}, {300: 105}, {1010: 147, 1156: 7},
    {}, {690: 168}, {1010: 112}, {300: 154}, {300: 91},
    {1010: 49}, {1010: 21}, {}, {1010: 63}, {1010: 35},
)


class FullRunTest(unittest.TestCase):
    def test_replay_reaches_stage_22_through_normal_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            game = Game(Path(directory) / "score.json", seed=89)
            game.tick({"start"})
            for stage_number, pauses in enumerate(WAITS, 1):
                self.assertEqual(game.stage_number, stage_number)
                self.assertEqual(len(game.enemies), 6)
                for _ in range(850):
                    player = game.player
                    for _ in range(pauses.get(player.x, 0)):
                        game.tick({"shoot"})
                    actions = {"right", "shoot"}
                    for x, y, w, _ in game.stage.platforms:
                        if player.grounded and player.y + player.height == y:
                            if x + w - 5 <= player.x < x + w:
                                actions.add("jump")
                    if any(x <= player.x < x + 2 for x in JUMP_AT):
                        actions.add("jump")
                    game.tick(actions)
                    if game.state != "PLAYING":
                        break
                self.assertEqual(game.state, "STAGE_CLEAR", f"stage {stage_number}")
                for _ in range(210):
                    game.tick()
                self.assertEqual(game.state, "PLAYING")
            self.assertEqual(game.stage_number, 22)
            self.assertEqual(Game(game.save_path).best_stage, 22)
