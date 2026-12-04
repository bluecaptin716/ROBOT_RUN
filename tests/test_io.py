from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, Mock, patch

from input_handler import InputHandler, KEYS
from pi_display import PiDisplay
from sound import Sound


class InputTests(unittest.TestCase):
    def test_simultaneous_keys_and_press_edges(self):
        controls = InputHandler(KEYS)
        for key in ("d", "w", "j"):
            controls.change(key, True)
        self.assertEqual(controls.read(), {"right", "jump", "shoot"})
        controls.change("w", True)
        self.assertEqual(controls.read(), {"right", "shoot"})
        controls.change("right", True)
        controls.change("d", False)
        self.assertEqual(controls.read(), {"right", "shoot"})
        controls.clear()
        self.assertFalse(controls.read())

    def test_quick_taps_and_aliases(self):
        controls = InputHandler(KEYS)
        for key, actions in KEYS.items():
            controls.change(key, True)
            controls.change(key, False)
            self.assertEqual(controls.read(), set(actions))
            self.assertFalse(controls.read())


class PiTests(unittest.TestCase):
    def setUp(self):
        self.board = MagicMock()
        self.digital = MagicMock()
        self.driver = MagicMock()
        self.pins = {}

        def allocate(pin):
            self.pins[pin] = Mock(value=True)
            return self.pins[pin]

        self.digital.DigitalInOut.side_effect = allocate
        modules = {"board": self.board, "digitalio": self.digital,
                   "adafruit_rgb_display": self.driver}
        self.patch = patch.dict(sys.modules, modules)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def test_example_lcd_wiring_buttons_and_cleanup(self):
        display = PiDisplay()
        board = self.board
        self.driver.st7789.ST7789.assert_called_once_with(
            board.SPI(), width=240, height=240, rotation=0, cs=self.pins[board.CE0],
            dc=self.pins[board.D25], rst=self.pins[board.D24], baudrate=24000000)
        self.pins[board.D26].switch_to_output.assert_called_once_with(value=True)
        self.assertEqual(set(display.buttons.values()), {self.pins[pin] for pin in
                         (board.D17, board.D22, board.D27, board.D23, board.D4)})
        for pin, actions in [(board.D23, {"left"}), (board.D27, {"right"}),
                             (board.D17, {"jump"}), (board.D22, {"shoot"}),
                             (board.D4, {"shoot", "start", "restart"})]:
            self.pins[pin].switch_to_input.assert_called_once_with(pull=self.digital.Pull.UP)
            self.pins[pin].value = False
            display.poll()
            self.assertEqual(display.controls.read(), actions)
            self.pins[pin].value = True
            display.poll()
            self.assertFalse(display.controls.read())
        frame = Mock()
        display.show(frame)
        display.lcd.image.assert_called_once_with(frame)
        display.close()
        self.assertFalse(self.pins[board.D26].value)
        board.SPI().deinit.assert_called_once()
        for pin in self.pins.values():
            pin.deinit.assert_called_once()

    def test_partial_startup_releases_pins(self):
        self.driver.st7789.ST7789.side_effect = OSError("SPI unavailable")
        with self.assertRaises(OSError):
            PiDisplay()
        for pin in self.pins.values():
            pin.deinit.assert_called_once()


class SoundTests(unittest.TestCase):
    def test_empty_folder_needs_no_player(self):
        with tempfile.TemporaryDirectory() as temp, patch("sound.subprocess.Popen") as popen:
            sound = Sound(Path(temp))
            sound.play("bgm")
            sound.close()
            popen.assert_not_called()

    def test_bgm_loops_effect_plays_once_and_processes_stop(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for name in ("bgm.ogg", "bgm.wav", "shoot.wav"):
                (folder / name).touch()
            music = Mock()
            effect = Mock()
            music.poll.return_value = effect.poll.return_value = None
            with patch("sound.shutil.which", return_value="ffplay"), \
                    patch("sound.subprocess.Popen", side_effect=[music, effect]) as popen:
                sound = Sound(folder)
                sound.play("bgm")
                sound.play("shoot")
                sound.play("shoot")
                self.assertEqual(popen.call_count, 2)
                bgm_args = popen.call_args_list[0].args[0]
                self.assertEqual(bgm_args[bgm_args.index("-loop") + 1], "0")
                self.assertEqual(bgm_args[-1], str(folder / "bgm.ogg"))
                self.assertNotIn("-loop", popen.call_args_list[1].args[0])
                sound.close()
                for process in (music, effect):
                    process.terminate.assert_called_once()
                    process.wait.assert_called_once()
