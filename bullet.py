from game_object import GameObject, overlaps


class Bullet(GameObject):

    WIDTH, HEIGHT = 7, 4
    SPEED = 5

    def __init__(self, x, y, facing):
        super().__init__(x, y, self.WIDTH, self.HEIGHT)
        self.facing = facing

    def update(self, stage, enemies):
        end_x = self.x + self.SPEED * self.facing
        if self.path_is_clear(end_x, stage, enemies):
            self.x = end_x
            return True

        return self.move_pixel_by_pixel(stage.width, stage.surfaces, enemies)

    def path_is_clear(self, end_x, stage, targets):
        left = min(self.x, end_x)
        right = max(self.x, end_x) + self.width
        if left < 0 or right > stage.width:
            return False

        path = (left, self.y, right - left, self.height)
        for wall in stage.surfaces:
            if overlaps(path, wall):
                return False
        for target in targets:
            if target.hp > 0 and overlaps(path, target.bounds):
                return False
        return True

    def move_pixel_by_pixel(self, stage_width, walls, targets):
        for step in range(self.SPEED + 1):
            if step > 0:
                self.x += self.facing
            if self.x + self.width <= 0 or self.x >= stage_width:
                return False
            bullet_body = self.bounds
            for wall in walls:
                if overlaps(bullet_body, wall):
                    return False
            for target in targets:
                if target.hp > 0 and overlaps(bullet_body, target.bounds):
                    self.hit(target)
                    return False
        return True

    def hit(self, enemy):
        enemy.hp -= 1


class BossBullet(Bullet):

    WIDTH, HEIGHT = 8, 6
    SPEED = 3

    def update(self, stage, player):
        return super().update(stage, [player])

    def hit(self, player):
        player.hurt()
