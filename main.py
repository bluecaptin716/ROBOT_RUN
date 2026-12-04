import argparse
import sys
import time

from game import Game
from input_handler import Keyboard
from renderer import Renderer
from settings import HEIGHT, TICKS_PER_SECOND, WIDTH
from sound import Sound


class DesktopDisplay:

    def __init__(self, scale=2):
        import tkinter as tk
        from PIL import Image, ImageTk

        self.root = tk.Tk()
        self.root.title("ROBOT RUN")
        self.root.resizable(False, False)
        self.size = (WIDTH * scale, HEIGHT * scale)
        self.running = True
        self.controls = Keyboard(self.root)
        self.photo = ImageTk.PhotoImage(Image.new("RGB", self.size), master=self.root)
        self.label = tk.Label(self.root, image=self.photo, borderwidth=0, highlightthickness=0)
        self.label.pack()
        self.root.protocol("WM_DELETE_WINDOW", self.request_close)
        self.root.focus_set()

    def request_close(self):
        self.running = False

    def poll(self):
        self.root.update()

    def show(self, image):
        from PIL import Image

        if image.size != self.size:
            image = image.resize(self.size, Image.Resampling.NEAREST)
        self.photo.paste(image)

    def close(self):
        self.running = False
        self.root.destroy()


def run(game, device, renderer, sound, pi=False):
    step = 1 / TICKS_PER_SECOND
    frame_interval = 1 / 20
    previous = next_frame = time.monotonic()
    accumulated = 0
    sound.play("bgm")
    while device.running:
        device.poll()
        if not device.running:
            break
        now = time.monotonic()
        accumulated += min(now - previous, 0.25)
        previous = now
        while accumulated >= step:
            actions = device.controls.read()
            if "quit" in actions:
                return
            for event in game.tick(actions):
                sound.play(event)
            accumulated -= step
        if now >= next_frame:
            device.show(renderer.render(game, pi=pi))
            next_frame += frame_interval
            if next_frame < now:
                next_frame = now + frame_interval
        wake = min(now + step - accumulated, next_frame)
        time.sleep(max(0, wake - time.monotonic()))


def main():
    parser = argparse.ArgumentParser(description='ROBOT RUN 실행. 기본값은 PC 창이며 --pi는 예시 ST7789 배선을 사용한다.')
    parser.add_argument("--pi", action="store_true", help="use the supplied ST7789/GPIO wiring")
    parser.add_argument("--scale", type=int, choices=(1, 2, 3, 4), default=2,
                        help="desktop window scale (default: 2)")
    args = parser.parse_args()
    if args.pi:
        from pi_display import PiDisplay
        try:
            device = PiDisplay()
        except (ImportError, OSError, RuntimeError, NotImplementedError) as error:
            sys.exit(f"ST7789/GPIO: {error}\nCheck requirements-pi.txt, SPI and the example wiring.")
    else:
        device = DesktopDisplay(args.scale)
    try:
        sound = Sound()
        try:
            run(Game(), device, Renderer(), sound, pi=args.pi)
        except KeyboardInterrupt:
            pass
        finally:
            sound.close()
    finally:
        device.close()


if __name__ == "__main__":
    main()
