from game_object import GameObject


class Enemy(GameObject):

    WIDTH, HEIGHT = 20, 23
    SPEED = 0.55

    def __init__(self, x, floor_y, left, right):
        super().__init__(x, floor_y - self.HEIGHT, self.WIDTH, self.HEIGHT)
        self.left, self.right = left, right
        self.facing = 1
        self.hp = 2
        self.walk_ticks = 0

    def update(self):
        self.x += self.SPEED * self.facing
        self.walk_ticks += 1
        if self.x >= self.right:
            self.x = self.right
            self.facing = -1
        elif self.x <= self.left:
            self.x = self.left
            self.facing = 1

    @property
    def sprite(self):
        if self.walk_ticks == 0:
            return "enemy_red_idle"
        direction = "right" if self.facing == 1 else "left"
        frame = self.walk_ticks // 9 % 3 + 1
        return f"enemy_red_walk_{direction}_{frame:02}"
