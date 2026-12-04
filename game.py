import sys
from math import ceil

from enemy import Boss
from game_object import overlaps
from player import Player
from record import DEFAULT_PATH, load_records, save_records
from settings import BOSS_HEAL_HP, HEIGHT, MAX_HP, TICKS_PER_SECOND, WIDTH
from stage import Stage, is_boss_stage


class Game:

    def __init__(self):
        self.best_stage, self.best_kills = load_records(DEFAULT_PATH)
        self.stage = Stage()
        self.player = Player(self.stage)
        self.enemies = []
        self.bullets = []
        self.boss_bullets = []
        self.state = "START"
        self.stage_number = 0
        self.kills = 0
        self.ticks = 0
        self.remaining = 0

    def tick(self, actions=()):
        self.ticks += 1
        if self.state == "START":
            if "start" in actions:
                self.enter_stage(1)
        elif self.state == "PLAYING":
            self.play(actions)
        elif self.state in ("STAGE_CLEAR", "COUNTDOWN"):
            self.advance_stage_timer()

        if self.state == "GAME_OVER" and "restart" in actions:
            self.player = Player(self.stage)
            self.kills = 0
            self.enter_stage(1)

    def advance_stage_timer(self):
        self.remaining -= 1
        if self.remaining != 0:
            return
        if self.state == "STAGE_CLEAR":
            self.state = "COUNTDOWN"
            self.remaining = 3 * TICKS_PER_SECOND
        else:
            self.enter_stage(self.stage_number + 1)

    def play(self, actions):
        self.control_player(actions)
        for enemy in self.enemies:
            if isinstance(enemy, Boss):
                shot = enemy.patrol_and_attack(self.player)
                if shot is not None:
                    self.boss_bullets.append(shot)
            else:
                enemy.update()
        self.move_bullets()
        self.check_enemy_contact()
        self.move_boss_bullets()
        self.check_stage_result()

    def control_player(self, actions):
        player = self.player
        player.advance_timers()

        direction = 0
        if "left" in actions:
            direction -= 1
        if "right" in actions:
            direction += 1
        player.move(direction, self.stage)

        if "jump" in actions:
            player.jump()
        player.fall(self.stage)
        if "shoot" in actions:
            bullet = player.shoot()
            if bullet is not None:
                self.bullets.append(bullet)

    def move_bullets(self):
        flying_bullets = []
        for bullet in self.bullets:
            still_flying = bullet.update(self.stage, self.enemies)
            if still_flying:
                flying_bullets.append(bullet)
        self.bullets = flying_bullets

    def move_boss_bullets(self):
        if not self.boss_bullets:
            return
        flying_bullets = []
        for shot in self.boss_bullets:
            if shot.update(self.stage, self.player):
                flying_bullets.append(shot)
        self.boss_bullets = flying_bullets

    def check_enemy_contact(self):
        player_body = self.player.bounds
        living_enemies = []
        for enemy in self.enemies:
            if enemy.hp <= 0:
                self.on_enemy_defeated(enemy)
                continue

            living_enemies.append(enemy)
            if overlaps(player_body, enemy.bounds):
                self.player.hurt()
        self.enemies = living_enemies
        if self.kills > self.best_kills:
            self.update_records()

    def on_enemy_defeated(self, enemy):
        self.kills += 1
        if isinstance(enemy, Boss):
            self.boss_bullets.clear()
            self.player.hp += BOSS_HEAL_HP
            if self.player.hp > MAX_HP:
                self.player.hp = MAX_HP

    def check_stage_result(self):
        fell_in_pit = self.player.y >= HEIGHT
        if fell_in_pit or self.player.hp <= 0:
            self.state = "GAME_OVER"
            return

        if is_boss_stage(self.stage_number) and len(self.enemies) > 0:
            return
        if overlaps(self.player.bounds, self.stage.exit):
            self.state = "STAGE_CLEAR"
            self.remaining = TICKS_PER_SECOND // 2

    def enter_stage(self, number):
        self.stage_number = number
        self.player.place_at_start(self.stage)
        self.enemies = self.stage.spawn_enemies(number)
        self.bullets = []
        self.boss_bullets = []
        self.state = "PLAYING"
        self.update_records()

    def update_records(self):
        self.best_stage = max(self.best_stage, self.stage_number)
        self.best_kills = max(self.best_kills, self.kills)
        try:
            self.best_stage, self.best_kills = save_records(DEFAULT_PATH, self.best_stage, self.best_kills)
        except OSError as error:
            print(f"최고 기록 저장 실패 ({DEFAULT_PATH}): {error}", file=sys.stderr)

    @property
    def countdown(self):
        seconds_left = self.remaining / TICKS_PER_SECOND
        return ceil(seconds_left)

    @property
    def camera_x(self):
        player_center = self.player.x + self.player.width / 2
        left = player_center - WIDTH / 2
        right_limit = self.stage.width - WIDTH
        if left < 0:
            left = 0
        if left > right_limit:
            left = right_limit
        return int(left)
