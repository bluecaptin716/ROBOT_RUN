from pathlib import Path
import sys
import tempfile
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from game import Game
from main import DesktopDisplay, run
from renderer import Renderer
from sound import Sound


def main():
    with tempfile.TemporaryDirectory() as temp:
        game = Game(save_path=Path(temp) / "record.json", seed=10)
        renderer = Renderer()
        window = DesktopDisplay(scale=2)
        sound = Sound(Path(temp))
        sound.play = Mock(wraps=sound.play)
        original_show = window.show
        frames = []
        sent = set()

        def show(image):
            original_show(image)
            assert image.mode == "RGB" and image.size == (240, 240)
            frames.append(game.state)
            if game.state == "START" and "menu" not in sent:
                window.root.event_generate("<KeyPress-Return>")
                sent.add("menu")
            if game.state == "PLAYING" and "move" not in sent:
                for key in ("Right", "w", "j"):
                    window.root.event_generate(f"<KeyPress-{key}>")
                sent.add("move")
            if game.state == "PLAYING" and not game.player.grounded and game.bullets:
                assert game.player.x > game.stage.start_x
                window.root.event_generate("<KeyPress-Escape>")
                sent.add("quit")

        window.show = show
        try:
            window.root.update()
            window.root.focus_force()
            window.root.update()
            assert (window.label.winfo_width(), window.label.winfo_height()) == (480, 480)
            window.root.after(5000, window.request_close)
            run(game, window, renderer, sound)
            assert window.running and sent == {"menu", "move", "quit"}, (frames, sent)
            for name in ("bgm", "jump", "shoot"):
                sound.play.assert_any_call(name)
            assert (Path(temp) / "record.json").exists()
            print(f"PASS: Tk window 480x480, {len(frames)} RGB frames, menu, move+jump+shoot, Escape.")
        finally:
            sound.close()
            window.close()


if __name__ == "__main__":
    main()
