def overlaps(a, b):
    left_a, top_a, width_a, height_a = a
    left_b, top_b, width_b, height_b = b
    right_a = left_a + width_a
    right_b = left_b + width_b
    if right_a <= left_b or right_b <= left_a:
        return False

    bottom_a = top_a + height_a
    bottom_b = top_b + height_b
    if bottom_a <= top_b or bottom_b <= top_a:
        return False

    return True


class GameObject:

    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def bounds(self):
        return self.x, self.y, self.width, self.height
