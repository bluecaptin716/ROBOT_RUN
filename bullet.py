from game_object import GameObject, overlaps


class Bullet(GameObject):

    WIDTH, HEIGHT = 7, 4

    def __init__(self, x, y, facing):
        super().__init__(x, y, self.WIDTH, self.HEIGHT)
        self.facing = facing

    def update(self, stage, enemies):
        for step in range(6):
            if step:
                self.x += self.facing
            if self.x + self.width <= 0 or self.x >= stage.width:
                return False
            if any(overlaps(self.bounds, wall) for wall in stage.solids + stage.platforms):
                return False
            for enemy in enemies:
                if enemy.hp > 0 and overlaps(self.bounds, enemy.bounds):
                    enemy.hp -= 1
                    return False
        return True
