from bullet import Bullet
from game_object import GameObject, overlaps
from settings import GRAVITY, INVINCIBLE_TICKS, JUMP_SPEED, MAX_HP, SHOT_INTERVAL, WALK_SPEED


class Player(GameObject):

    def __init__(self, stage):
        super().__init__(0, 0, 18, 27)
        self.hp = MAX_HP
        self.facing = 1
        self.invincible = 0
        self.cooldown = 0
        self.place_at_start(stage)

    def place_at_start(self, stage):
        self.x = stage.start_x
        self.y = stage.floor_y - self.height
        self.vy = 0
        self.grounded = True
        self.moving = False
        self.walk_ticks = 0
        self.air_ticks = 0

    def move(self, direction, stage):
        previous = self.x
        if direction:
            self.facing = direction
        self.x += direction * WALK_SPEED
        for x, y, w, h in stage.solids:
            if overlaps(self.bounds, (x, y, w, h)):
                self.x = x - self.width if direction > 0 else x + w
        self.x = max(0, min(self.x, stage.width - self.width))
        self.moving = self.x != previous
        self.walk_ticks = self.walk_ticks + 1 if self.moving else 0

    def jump(self):
        if not self.grounded:
            return False
        self.vy = JUMP_SPEED
        self.grounded = False
        self.air_ticks = 0
        return True

    def fall(self, stage):
        previous_bottom = self.y + self.height
        self.vy = min(self.vy + GRAVITY, 8)
        self.y += self.vy
        self.grounded = False
        self.air_ticks += 1
        if self.vy >= 0:
            for x, top, w, _ in stage.solids + stage.platforms:
                if self.x < x + w and self.x + self.width > x:
                    if previous_bottom <= top <= self.y + self.height:
                        self.y = top - self.height
                        self.vy = 0
                        self.grounded = True
        else:
            for x, y, w, h in stage.solids:
                if overlaps(self.bounds, (x, y, w, h)):
                    self.y = y + h
                    self.vy = 0

    def shoot(self):
        if self.cooldown:
            return None
        self.cooldown = SHOT_INTERVAL
        x = self.x + self.width if self.facing == 1 else self.x - Bullet.WIDTH
        return Bullet(x, self.y + self.height - 14, self.facing)

    def hurt(self):
        if self.invincible or self.hp <= 0:
            return False
        self.hp -= 1
        self.invincible = INVINCIBLE_TICKS
        return True

    @property
    def sprite(self):
        shooting = self.cooldown > SHOT_INTERVAL - 10
        if not self.grounded:
            if shooting:
                return "player_shoot_jump"
            if self.vy < 0 and self.air_ticks <= 5:
                return "player_jump_start"
            return "player_jump_up" if self.vy < 0 else "player_jump_down"
        if self.moving:
            if shooting:
                return f"player_shoot_walk_{self.walk_ticks // 7 % 2 + 1:02}"
            return f"player_walk_{self.walk_ticks // 7 % 3 + 1:02}"
        return "player_shoot_idle" if shooting else "player_idle"
