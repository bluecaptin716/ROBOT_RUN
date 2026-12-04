import random
import sys
from pathlib import Path

from game_object import overlaps
from player import Player
from record import DEFAULT_PATH, load_best, save_best
from settings import HEIGHT, TICKS_PER_SECOND, WIDTH
from stage import Stage


class Game:

    def __init__(self, save_path=None, seed=None):
        self.save_path = Path(save_path) if save_path is not None else DEFAULT_PATH
        self.best_stage = load_best(self.save_path)
        self.rng = random.Random(seed)
        self.stage = Stage()
        self.player = Player(self.stage)
        self.enemies = []
        self.bullets = []
        self.state = "START"
        self.stage_number = 0
        self.ticks = 0
        self.remaining = 0

    def enter_stage(self, number):
        self.stage_number = number
        self.player.place_at_start(self.stage)
        self.enemies = self.stage.spawn_enemies(self.rng)
        self.bullets = []
        self.state = "PLAYING"
        if number > self.best_stage:
            self.best_stage = number
            try:
                self.best_stage = save_best(self.save_path, number)
            except OSError as error:
                print(f"최고 기록 저장 실패 ({self.save_path}): {error}", file=sys.stderr)

    @property
    def countdown(self):
        return (self.remaining + TICKS_PER_SECOND - 1) // TICKS_PER_SECOND

    @property
    def camera_x(self):
        center = self.player.x + self.player.width / 2
        return int(max(0, min(center - WIDTH / 2, self.stage.width - WIDTH)))

    def tick(self, actions=()):
        self.ticks += 1
        if self.state == "PLAYING":
            return self.play(actions)
        if self.state == "START" and "start" in actions:
            self.enter_stage(1)
        elif self.state == "GAME_OVER" and "restart" in actions:
            self.player = Player(self.stage)
            self.enter_stage(1)
        elif self.state in ("STAGE_CLEAR", "COUNTDOWN"):
            self.remaining -= 1
            if self.remaining == 0:
                if self.state == "STAGE_CLEAR":
                    self.state = "COUNTDOWN"
                    self.remaining = 3 * TICKS_PER_SECOND
                else:
                    self.enter_stage(self.stage_number + 1)
        return []

    def play(self, actions):
        sounds = []
        p = self.player
        p.cooldown = max(0, p.cooldown - 1)
        p.invincible = max(0, p.invincible - 1)
        p.move(("right" in actions) - ("left" in actions), self.stage)
        if "jump" in actions and p.jump():
            sounds.append("jump")
        p.fall(self.stage)
        if "shoot" in actions:
            bullet = p.shoot()
            if bullet is not None:
                self.bullets.append(bullet)
                sounds.append("shoot")

        for enemy in self.enemies:
            enemy.update()
        self.bullets = [b for b in self.bullets if b.update(self.stage, self.enemies)]
        self.enemies = [e for e in self.enemies if e.hp > 0]
        for enemy in self.enemies:
            if overlaps(p.bounds, enemy.bounds) and p.hurt():
                sounds.append("hurt")
        if p.y >= HEIGHT or p.hp <= 0:
            self.state = "GAME_OVER"
        elif overlaps(p.bounds, self.stage.exit):
            self.state = "STAGE_CLEAR"
            self.remaining = TICKS_PER_SECOND // 2
            sounds.append("clear")
        return sounds
