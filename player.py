from bullet import Bullet
from game_object import GameObject, overlaps
from settings import GRAVITY, INVINCIBLE_TICKS, JUMP_SPEED, MAX_HP, SHOT_INTERVAL, WALK_SPEED


class Player(GameObject):

    def __init__(self, stage):
        super().__init__(x=0, y=0, width=18, height=27)
        self.hp = MAX_HP
        self.facing = 1
        self.invincible = 0
        self.cooldown = 0
        self.place_at_start(stage)

    def advance_timers(self):
        if self.cooldown > 0:
            self.cooldown -= 1
        if self.invincible > 0:
            self.invincible -= 1

    def place_at_start(self, stage):
        self.x = stage.start_x
        self.y = stage.floor_y - self.height
        self.vy = 0
        self.grounded = True
        self.moving = False
        self.walk_ticks = 0
        self.air_ticks = 0

    def move(self, direction, stage):
        previous_x = self.x
        if direction != 0:
            self.facing = direction
        self.x += direction * WALK_SPEED
        for wall in stage.solids:
            if overlaps(self.bounds, wall):
                wall_x, _, wall_width, _ = wall
                if direction > 0:
                    self.x = wall_x - self.width
                else:
                    self.x = wall_x + wall_width
        last_x = max(0, stage.width - self.width)
        if self.x < 0:
            self.x = 0
        elif self.x > last_x:
            self.x = last_x
        self.moving = self.x != previous_x
        if self.moving:
            self.walk_ticks += 1
        else:
            self.walk_ticks = 0

    def jump(self):
        if not self.grounded:
            return False
        self.vy = JUMP_SPEED
        self.grounded = False
        self.air_ticks = 0
        return True

    def fall(self, stage):
        previous_feet_y = self.y + self.height
        self.vy += GRAVITY
        if self.vy > 8:
            self.vy = 8
        self.y += self.vy
        self.grounded = False
        self.air_ticks += 1
        if self.vy >= 0:
            self.land_on_surface(stage, previous_feet_y)
        else:
            for wall in stage.solids:
                if overlaps(self.bounds, wall):
                    _, wall_y, _, wall_height = wall
                    self.y = wall_y + wall_height
                    self.vy = 0

    def land_on_surface(self, stage, previous_feet_y):
        for left, top, width, _ in stage.surfaces:
            overlaps_x = self.x < left + width and self.x + self.width > left
            feet_y = self.y + self.height
            crossed_top = previous_feet_y <= top <= feet_y
            if overlaps_x and crossed_top:
                self.y = top - self.height
                self.vy = 0
                self.grounded = True

    def shoot(self):
        if self.cooldown > 0:
            return None
        self.cooldown = SHOT_INTERVAL
        if self.facing == 1:
            bullet_x = self.x + self.width
        else:
            bullet_x = self.x - Bullet.WIDTH
        feet_y = self.y + self.height
        bullet_y = feet_y - 14
        return Bullet(bullet_x, bullet_y, self.facing)

    def hurt(self):
        if self.invincible or self.hp <= 0:
            return False
        self.hp -= 1
        self.invincible = INVINCIBLE_TICKS
        return True

    @property
    def sprite(self):
        ticks_since_shot = SHOT_INTERVAL - self.cooldown
        shooting = ticks_since_shot < 10
        if not self.grounded:
            if shooting:
                return "player_shoot_jump"
            if self.vy < 0 and self.air_ticks <= 5:
                return "player_jump_start"
            if self.vy < 0:
                return "player_jump_up"
            return "player_jump_down"
        if self.moving:
            step = self.walk_ticks // 7
            if shooting:
                frame = step % 2 + 1
                return f"player_shoot_walk_0{frame}"
            frame = step % 3 + 1
            return f"player_walk_0{frame}"
        if shooting:
            return "player_shoot_idle"
        return "player_idle"
