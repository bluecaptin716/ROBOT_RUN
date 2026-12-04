KEYS = {
    "a": ("left",), "left": ("left",),
    "d": ("right",), "right": ("right",),
    "w": ("jump",), "up": ("jump",), "space": ("jump", "start"),
    "z": ("shoot",), "j": ("shoot",),
    "return": ("start",), "r": ("restart",), "escape": ("quit",),
}


class InputHandler:

    def __init__(self, mapping):
        self.mapping = mapping
        self.held = set()
        self.pressed = set()

    def change(self, key, down):
        if key not in self.mapping:
            return
        if down and key not in self.held:
            self.held.add(key)
            self.pressed.update(self.mapping[key])
        elif not down:
            self.held.discard(key)

    def read(self):
        actions = self.pressed.copy()
        self.pressed.clear()
        for key in self.held:
            for action in self.mapping[key]:
                if action in ("left", "right", "shoot"):
                    actions.add(action)
        return actions

    def clear(self):
        self.held.clear()
        self.pressed.clear()


class Keyboard(InputHandler):

    def __init__(self, root):
        super().__init__(KEYS)
        self.root = root
        self.releases = {}
        root.bind("<KeyPress>", self.press)
        root.bind("<KeyRelease>", self.release)
        root.bind("<FocusOut>", self.lose_focus)

    def press(self, event):
        key = event.keysym.lower()
        if key in self.releases:
            self.root.after_cancel(self.releases.pop(key))
        self.change(key, True)

    def release(self, event):
        key = event.keysym.lower()
        if key in self.held and key not in self.releases:
            self.releases[key] = self.root.after_idle(self.finish_release, key)

    def finish_release(self, key):
        self.releases.pop(key, None)
        self.change(key, False)

    def lose_focus(self, event):
        for callback in self.releases.values():
            self.root.after_cancel(callback)
        self.releases.clear()
        self.clear()
