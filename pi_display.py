import time
from contextlib import ExitStack
from pathlib import Path
from queue import Empty, Queue
from threading import Thread

import numpy as np
from PIL import Image, ImageChops

from input_handler import GPIOJoystick
from settings import HEIGHT, WIDTH

DEFAULT_Y_OFFSET = 80
DEFAULT_ROTATION = 180
DEFAULT_SPI_HZ = 24_000_000
SPI0_CS_GPIOS = Path("/sys/bus/spi/devices/spi0.0/of_node/../cs-gpios")
TILE_SIZE = 40
EXTRA_PIXELS_PER_WINDOW = 384
MAX_WINDOWS = 6
TRANSPOSE = {90: Image.Transpose.ROTATE_90, 180: Image.Transpose.ROTATE_180,
             270: Image.Transpose.ROTATE_270}


def rgb565_bytes(image):
    red_image, green_image, blue_image = image.split()
    red = np.asarray(red_image) // 8
    green = np.asarray(green_image) // 4
    blue = np.asarray(blue_image) // 8
    red_part = red.astype(np.uint16) * (32 * 64)
    green_part = green.astype(np.uint16) * 32
    color = red_part + green_part + blue
    return color.astype(">u2").tobytes()


def address_bytes(first, last):
    return first.to_bytes(2, "big") + last.to_bytes(2, "big")


def pixel_count(box):
    left, top, right, bottom = box
    width = right - left
    height = bottom - top
    return width * height


def add_window(windows, box):
    if windows:
        previous_box = windows[-1]
        left, top, right, bottom = previous_box
        x1, y1, x2, y2 = box
        joined = (min(left, x1), min(top, y1), max(right, x2), max(bottom, y2))
        separate_pixels = pixel_count(previous_box) + pixel_count(box)
        extra = pixel_count(joined) - separate_pixels
        if extra <= EXTRA_PIXELS_PER_WINDOW:
            windows[-1] = joined
            return
    windows.append(box)


def find_tile_windows(difference, bounds):
    left, top, right, bottom = bounds
    first_column = left // TILE_SIZE * TILE_SIZE
    first_row = top // TILE_SIZE * TILE_SIZE
    windows = []
    for y in range(first_row, bottom, TILE_SIZE):
        row = []
        tile_bottom = min(y + TILE_SIZE, bottom)
        for x in range(first_column, right, TILE_SIZE):
            tile_right = min(x + TILE_SIZE, right)
            tile = difference.crop((x, y, tile_right, tile_bottom))
            changed = tile.getbbox()
            if changed is not None:
                x1, y1, x2, y2 = changed
                add_window(row, (x + x1, y + y1, x + x2, y + y2))
        for box in row:
            add_window(windows, box)
    return windows


def changed_windows(frame, previous):
    if previous is None:
        return [(0, 0, WIDTH, HEIGHT)]
    difference = ImageChops.difference(frame, previous)
    bounds = difference.getbbox()
    if bounds is None:
        return []
    if pixel_count(bounds) <= EXTRA_PIXELS_PER_WINDOW:
        return [bounds]

    windows = find_tile_windows(difference, bounds)
    if len(windows) > MAX_WINDOWS:
        return [bounds]
    split_pixels = 0
    for box in windows:
        split_pixels += pixel_count(box)
    saved_pixels = pixel_count(bounds) - split_pixels
    extra_windows = len(windows) - 1
    pixels_worth_splitting = extra_windows * EXTRA_PIXELS_PER_WINDOW
    if saved_pixels <= pixels_worth_splitting:
        return [bounds]
    return windows


class PiDisplay:

    def __init__(self, *, y_offset=DEFAULT_Y_OFFSET, rotation=DEFAULT_ROTATION,
                 baudrate=DEFAULT_SPI_HZ):
        if not 0 <= y_offset <= 320 - HEIGHT:
            raise ValueError("LCD의 세로 시작 위치는 0~80이어야 합니다.")
        if rotation not in (0, 90, 180, 270) or baudrate <= 0:
            raise ValueError("LCD 회전 각도 또는 SPI 속도를 확인하세요.")

        self.resources = ExitStack()
        self.running = True
        self.rotation = rotation
        self.y_offset = y_offset
        self.previous = None

        try:
            self.start_lcd(baudrate)
            self.controls = GPIOJoystick(self.open_button)
        except BaseException:
            self.close()
            raise

    def open_button(self, number):
        from gpiozero import DigitalInputDevice

        button = DigitalInputDevice(number, pull_up=True)
        self.resources.callback(button.close)
        return button

    def open_output(self, number, *, active_high=True):
        from gpiozero import DigitalOutputDevice

        pin = DigitalOutputDevice(number, active_high=active_high, initial_value=False)
        self.resources.callback(pin.close)
        return pin

    def start_lcd(self, baudrate):
        import spidev

        self.chip_select = None
        try:
            no_kernel_cs = SPI0_CS_GPIOS.read_bytes() == b""
        except FileNotFoundError:
            no_kernel_cs = False
        if no_kernel_cs:
            self.chip_select = self.open_output(8, active_high=False)
        self.backlight = self.open_output(26)
        self.resources.callback(self.backlight.off)
        self.dc = self.open_output(25)
        reset = self.open_output(24)
        time.sleep(0.02)
        reset.on()
        time.sleep(0.12)

        self.spi = spidev.SpiDev()
        self.resources.callback(self.spi.close)
        self.spi.open(0, 0)
        self.spi.mode = 0
        self.spi.max_speed_hz = baudrate

        self._command(0x01)
        time.sleep(0.15)
        self._command(0x11)
        time.sleep(0.12)
        self._command(0x3A, b"\x55")
        self._command(0x36, b"\xc0")
        self._command(0x21)
        self._command(0x13)
        self._command(0x29)

    def _command(self, command, data=None):
        chip_select = self.chip_select
        if chip_select is not None:
            chip_select.on()
        try:
            self.dc.value = False
            self.spi.writebytes([command])
            if data is not None:
                self.dc.value = True
                self.spi.writebytes2(data)
        finally:
            if chip_select is not None:
                chip_select.off()

    def poll(self):
        self.controls.poll()

    def write_window(self, frame, box):
        left, top, right, bottom = box
        last_x = right - 1
        first_y = self.y_offset + top
        last_y = self.y_offset + bottom - 1
        self._command(0x2A, address_bytes(left, last_x))
        self._command(0x2B, address_bytes(first_y, last_y))
        if box != (0, 0, WIDTH, HEIGHT):
            frame = frame.crop(box)
        self._command(0x2C, rgb565_bytes(frame))

    def show(self, image):
        if self.rotation == 0:
            frame = image.copy()
        else:
            frame = image.transpose(TRANSPOSE[self.rotation])

        windows = changed_windows(frame, self.previous)
        if not windows:
            return
        for box in windows:
            self.write_window(frame, box)
        if self.previous is None:
            self.backlight.value = True
        self.previous = frame

    def close(self):
        self.running = False
        self.resources.close()


class FramePresenter:

    def __init__(self, device):
        self.device = device
        self.frames = Queue(maxsize=1)
        self.error = None
        self.worker = Thread(target=self.send_frames, name="lcd")
        self.worker.start()

    def submit(self, picture):
        try:
            self.frames.get_nowait()
        except Empty:
            pass
        self.frames.put_nowait(picture)

    def send_frames(self):
        try:
            while True:
                picture = self.frames.get()
                if picture is None:
                    return
                self.device.show(picture)
        except Exception as error:
            self.error = error
            self.device.running = False

    def close(self):
        self.submit(None)
        self.worker.join()
        if self.error is not None:
            raise RuntimeError(f"LCD 전송 실패: {self.error}") from self.error
