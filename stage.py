from enemy import Enemy


class Stage:

    width = 1408
    start_x = 24
    floor_y = 200
    ground = ((0, 200, 370, 40), (412, 200, 342, 40),
              (804, 200, 266, 40), (1122, 200, 286, 40))
    crates = ((190, 176, 24, 24), (558, 176, 24, 24),
              (922, 176, 24, 24), (1238, 176, 24, 24))
    platforms = ((258, 160, 60, 8), (656, 156, 58, 8), (996, 162, 42, 8))
    solids = ground + crates
    exit = (1354, 159, 30, 41)

    def __init__(self):
        self.lanes = []
        for x, floor_y, width, _ in self.ground:
            left = max(x + 5, 96)
            end = min(x + width - 5, self.exit[0] - 44)
            for cx, _, cw, _ in self.crates:
                if x <= cx < x + width:
                    self.add_lanes(left, cx - 5, floor_y)
                    left = cx + cw + 5
            self.add_lanes(left, end, floor_y)
        self.last_positions = ()

    def add_lanes(self, left, end, y):
        while end - left >= 160:
            self.lanes.append((left, left + 80 - Enemy.WIDTH, y))
            left += 84
        if end - left >= Enemy.WIDTH + 12:
            self.lanes.append((left, end - Enemy.WIDTH, y))

    def spawn_enemies(self, rng):
        enemies = []
        for left, right, y in sorted(rng.sample(self.lanes, 6)):
            x = rng.randint(left, right)
            enemies.append(Enemy(x, y, left, right))
        if tuple(enemy.x for enemy in enemies) == self.last_positions:
            first = enemies[0]
            first.x = first.left if first.x != first.left else first.right
        self.last_positions = tuple(enemy.x for enemy in enemies)
        return enemies
