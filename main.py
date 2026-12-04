import argparse
import sys
import time
from contextlib import closing

from game import Game
from pi_display import (
    DEFAULT_ROTATION, DEFAULT_SPI_HZ, DEFAULT_Y_OFFSET, FramePresenter, PiDisplay,
)
from renderer import Renderer
from settings import TICKS_PER_SECOND

SECONDS_PER_TICK = 1 / TICKS_PER_SECOND
BUTTON_CHECKS_PER_TICK = 2


def run(game, device, renderer):
    input_time = time.monotonic()
    with closing(FramePresenter(device)) as lcd:
        first_picture = renderer.render(game)
        lcd.submit(first_picture)
        last_screen = (game.state, game.countdown)

        while device.running:
            for _ in range(BUTTON_CHECKS_PER_TICK):
                input_time = wait_for_next_input(input_time)
                device.poll()
            actions = device.controls.read()
            if "quit" in actions:
                break

            game.tick(actions)

            screen = (game.state, game.countdown)
            screen_changed = screen != last_screen
            if should_draw(game, screen_changed, input_time):
                picture = renderer.render(game)
                lcd.submit(picture)
                last_screen = screen


def should_draw(game, screen_changed, input_time):
    if not screen_changed:
        if game.state != "PLAYING":
            return False
        if game.ticks % 2 == 1:
            return False
    delay = time.monotonic() - input_time
    return delay < SECONDS_PER_TICK


def wait_for_next_input(previous_time):
    input_interval = SECONDS_PER_TICK / BUTTON_CHECKS_PER_TICK
    next_time = previous_time + input_interval
    now = time.monotonic()
    if now < next_time:
        time.sleep(next_time - now)
    elif now - next_time > 0.05:
        next_time = now
    return next_time


def read_display_options():
    parser = argparse.ArgumentParser(description='ROBOT RUN의 시작 파일. 버튼을 읽고, 게임을 진행하고, 화면을 그린다.')
    parser.add_argument("--lcd-y-offset", type=int, default=DEFAULT_Y_OFFSET, metavar="0..80")
    parser.add_argument("--lcd-rotation", type=int, choices=(0, 90, 180, 270), default=DEFAULT_ROTATION)
    default_speed_mhz = DEFAULT_SPI_HZ // 1_000_000
    parser.add_argument("--spi-mhz", type=int, choices=(12, 24, 32, 48), default=default_speed_mhz)
    args = parser.parse_args()
    if not 0 <= args.lcd_y_offset <= 80:
        parser.error("--lcd-y-offset 범위는 0~80입니다.")
    return args


def main():
    options = read_display_options()
    try:
        speed_hz = options.spi_mhz * 1_000_000
        device = PiDisplay(
            y_offset=options.lcd_y_offset,
            rotation=options.lcd_rotation,
            baudrate=speed_hz,
        )
        with closing(device):
            game = Game()
            renderer = Renderer()
            run(game, device, renderer)
    except KeyboardInterrupt:
        pass
    except (ImportError, OSError, RuntimeError) as error:
        sys.exit(f"게임 실행 실패: {error}\n라즈베리파이의 라이브러리와 SPI/GPIO 설정을 확인하세요.")


if __name__ == "__main__":
    main()
