import time


JOYSTICK_ACTIONS = {
    27: ("left",),
    23: ("right",),
    17: ("jump",),
    22: ("shoot",),
    4: ("shoot", "start", "restart"),
    5: ("jump",),
    6: ("shoot",),
}
HELD_ACTIONS = {"left", "right", "shoot"}
RELEASE_DEBOUNCE = 0.012
QUIT_BUTTONS = {5, 6, 4}
QUIT_HOLD_SECONDS = 2.0


class GPIOJoystick:

    def __init__(self, open_input):
        self.buttons = {}
        for number in JOYSTICK_ACTIONS:
            self.buttons[number] = open_input(number)

        self.held_pins = set()
        self.new_actions = set()
        self.released_at = {}
        self.quit_started = None
        self.quit_sent = False

    def poll(self):
        now = time.monotonic()
        for number, button in self.buttons.items():
            is_down = button.is_active
            was_down = number in self.held_pins
            if is_down == was_down:
                continue

            if is_down:
                self.held_pins.add(number)
                if number in self.released_at:
                    time_since_release = now - self.released_at[number]
                    if time_since_release < RELEASE_DEBOUNCE:
                        continue
                self.new_actions.update(JOYSTICK_ACTIONS[number])
            else:
                self.held_pins.remove(number)
                self.released_at[number] = now
        self.check_quit_buttons(now)

    def check_quit_buttons(self, now):
        for number in QUIT_BUTTONS:
            if number not in self.held_pins:
                self.quit_started = None
                self.quit_sent = False
                return

        if self.quit_started is None:
            self.quit_started = now
            return
        held_seconds = now - self.quit_started
        if held_seconds >= QUIT_HOLD_SECONDS and not self.quit_sent:
            self.new_actions.add("quit")
            self.quit_sent = True

    def read(self):
        actions = self.new_actions.copy()
        self.new_actions.clear()
        for number in self.held_pins:
            for action in JOYSTICK_ACTIONS[number]:
                if action in HELD_ACTIONS:
                    actions.add(action)
        return actions
