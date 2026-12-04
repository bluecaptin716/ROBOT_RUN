from contextlib import ExitStack

from input_handler import InputHandler


class PiDisplay:

    def __init__(self):
        import board
        import digitalio
        from adafruit_rgb_display import st7789

        self.resources = ExitStack()
        self.running = True
        self.controls = InputHandler({
            "left": ("left",), "right": ("right",), "up": ("jump",),
            "down": ("shoot",), "center": ("shoot", "start", "restart"),
        })

        def open_pin(pin):
            signal = digitalio.DigitalInOut(pin)
            self.resources.callback(signal.deinit)
            return signal

        try:
            cs = open_pin(board.CE0)
            dc = open_pin(board.D25)
            rst = open_pin(board.D24)
            backlight = open_pin(board.D26)
            backlight.switch_to_output(value=True)
            self.resources.callback(setattr, backlight, "value", False)
            spi = board.SPI()
            self.resources.callback(spi.deinit)
            self.lcd = st7789.ST7789(spi, width=240, height=240, rotation=0,
                                     cs=cs, dc=dc, rst=rst, baudrate=24000000)
            pins = {"up": board.D17, "down": board.D22, "right": board.D27,
                    "left": board.D23, "center": board.D4}
            self.buttons = {}
            for name, pin in pins.items():
                signal = open_pin(pin)
                signal.switch_to_input(pull=digitalio.Pull.UP)
                self.buttons[name] = signal
        except BaseException:
            self.close()
            raise

    def poll(self):
        for name, signal in self.buttons.items():
            self.controls.change(name, not signal.value)

    def show(self, image):
        self.lcd.image(image)

    def close(self):
        self.running = False
        self.resources.close()
