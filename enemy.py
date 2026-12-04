from bullet import BossBullet
from game_object import GameObject
from settings import TICKS_PER_SECOND


class Enemy(GameObject):

    WIDTH, HEIGHT = 20, 23
    SPEED = 0.55
    HP = 2

    def __init__(self, x, floor_y, left, right, bonus_hp=0):
        top = floor_y - self.HEIGHT
        super().__init__(x, top, self.WIDTH, self.HEIGHT)
        self.left = left
        self.right = right
        self.facing = 1
        self.hp = self.HP + bonus_hp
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
        if self.facing == 1:
            direction = "right"
        else:
            direction = "left"
        step = self.walk_ticks // 9
        frame = step % 3 + 1
        return f"enemy_red_walk_{direction}_0{frame}"


class Boss(Enemy):

    WIDTH, HEIGHT = 2 * Enemy.WIDTH, 2 * Enemy.HEIGHT
    HP = 10
    ATTACK_RANGE = 108
    CHARGE_TICKS = TICKS_PER_SECOND // 2
    COOLDOWN_TICKS = 2 * TICKS_PER_SECOND - CHARGE_TICKS

    def __init__(self, x, floor_y, left, right, bonus_hp=0):
        super().__init__(x, floor_y, left, right, bonus_hp)
        self.charge_left = 0
        self.cooldown = 0

    @property
    def charging(self):
        return self.charge_left > 0

    def patrol_and_attack(self, player):
        if self.charging:
            self.charge_left -= 1
            if self.charging:
                return None

            self.cooldown = self.COOLDOWN_TICKS
            if self.facing == 1:
                shot_x = self.x + self.width
            else:
                shot_x = self.x - BossBullet.WIDTH
            shot_y = self.y + self.height - 30
            return BossBullet(shot_x, shot_y, self.facing)

        self.update()
        if self.cooldown > 0:
            self.cooldown -= 1
        player_center = player.x + player.width / 2
        boss_center = self.x + self.width / 2
        distance = player_center - boss_center
        if self.cooldown == 0 and abs(distance) <= self.ATTACK_RANGE:
            self.facing = 1
            if distance < 0:
                self.facing = -1
            self.charge_left = self.CHARGE_TICKS
        return None
