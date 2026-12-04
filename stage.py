import random

from enemy import Boss, Enemy


BOSS_STAGE_INTERVAL = 5
NORMAL_ENEMY_COUNT = 6


def is_boss_stage(number):
    if number <= 0:
        return False
    remainder = number % BOSS_STAGE_INTERVAL
    return remainder == 0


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
    surfaces = solids + platforms
    exit = (1354, 159, 30, 41)

    def __init__(self):
        self.lanes = []
        for floor_x, floor_y, width, _ in self.ground:
            floor_end = floor_x + width
            left = max(floor_x + 5, 96)
            end = min(floor_end - 5, self.exit[0] - 44)
            for crate_x, _, crate_width, _ in self.crates:
                if floor_x <= crate_x < floor_end:
                    self.add_lanes(left, crate_x - 5, floor_y)
                    left = crate_x + crate_width + 5
            self.add_lanes(left, end, floor_y)
        self.last_positions = ()

    def add_lanes(self, left, end, y):
        lane_width = 80
        while end - left >= 2 * lane_width:
            right = left + lane_width - Enemy.WIDTH
            self.lanes.append((left, right, y))
            left += lane_width + 4
        if end - left >= Enemy.WIDTH + 12:
            self.lanes.append((left, end - Enemy.WIDTH, y))

    def spawn_enemies(self, number=1):
        if is_boss_stage(number):
            boss = self.create_boss()
            return [boss]

        previous_stages = number - 1
        cleared_bosses = previous_stages // BOSS_STAGE_INTERVAL
        chosen_lanes = random.sample(self.lanes, NORMAL_ENEMY_COUNT)
        chosen_lanes.sort()
        enemies = []
        positions = []
        for left, right, floor_y in chosen_lanes:
            x = random.randint(left, right)
            enemy = Enemy(x, floor_y, left, right, bonus_hp=cleared_bosses)
            enemies.append(enemy)
            positions.append(x)
        if tuple(positions) == self.last_positions:
            first = enemies[0]
            if first.x == first.left:
                first.x = first.right
            else:
                first.x = first.left
            positions[0] = first.x
        self.last_positions = tuple(positions)
        return enemies

    def create_boss(self):
        last_crate = self.crates[-1]
        crate_x, _, crate_width, _ = last_crate
        left = crate_x + crate_width + 5
        exit_x = self.exit[0]
        right = exit_x - Boss.WIDTH
        middle = (left + right) // 2
        return Boss(middle, self.floor_y, left, right)
