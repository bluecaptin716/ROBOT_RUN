import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from enemy import Boss
from settings import HEIGHT, MAX_HP, WIDTH
from stage import is_boss_stage

NEAREST = Image.Resampling.NEAREST
INK = "#0b1929"
PANEL = "#102b39"
EDGE = "#31515b"
MINT = "#80e8d2"
WHITE = "#f0f5dc"
GOLD = "#ffbb56"
MUTED = "#a0bdbe"

PLAYER_NAMES = (
    "player_idle", "player_walk_01", "player_walk_02", "player_walk_03",
    "player_jump_start", "player_jump_up", "player_jump_down",
    "player_shoot_idle", "player_shoot_walk_01", "player_shoot_walk_02",
    "player_shoot_jump",
)


def stamp(screen, picture, x, y):
    screen.paste(picture, (round(x), round(y)), picture)


class Renderer:

    def __init__(self):
        self.root = Path(__file__).parent / "assets"
        self.prepare_robot_pictures()
        self.prepare_boss_attack_pictures()
        self.prepare_sky()

        shot = self.load_picture("effects/bullet.png", (8, 5))
        self.shots = {1: shot, -1: ImageOps.mirror(shot)}
        self.floor = self.load_picture("background/floor.png", (32, 40))
        self.platform = self.load_picture("background/platform.png", (24, 12))
        self.crate = self.load_picture("background/crate.png", (24, 24))
        self.font = self.load_picture("background/font.png", (96, 48), mode="L")
        self.title = self.load_picture("background/start_screen.png", (WIDTH, HEIGHT), mode="RGB")
        self.title_robot = self.player["player_walk_03", 1].resize((120, 96), NEAREST)
        self.door = self.load_picture("background/exit_sign.png", (36, 56))
        self.game_over_panel = self.load_picture("background/game_over_panel.png", (225, 158))
        self.clear_panel = self.load_picture("background/stage_clear_panel.png", (225, 113))

    def render(self, game):
        if game.state == "START":
            screen = self.title.copy()
            stamp(screen, self.title_robot, 113, 67)
            self.text(screen, 11, 7, f"BEST STAGE {game.best_stage:02}", MINT)
            self.text(screen, 11, 20, f"BEST KILLS {game.best_kills:02}", GOLD)
            return screen

        camera = game.camera_x
        screen = self.background(game.stage, camera).copy()
        self.draw_robots(screen, game, camera)
        self.draw_bullets(screen, game, camera)

        boss_hp = None
        if is_boss_stage(game.stage_number):
            boss_hp = 0
            if game.enemies:
                boss_hp = game.enemies[0].hp
        score = self.scoreboard(game.player.hp, game.stage_number, game.best_stage,
                                boss_hp=boss_hp, kills=game.kills)
        screen.paste(score, (0, 0))
        self.draw_message(screen, game)
        return screen

    def draw_robots(self, screen, game, camera):
        sprites = self.enemy
        if is_boss_stage(game.stage_number):
            sprites = self.boss
        for enemy in game.enemies:
            self.draw_robot(screen, enemy, sprites[enemy.sprite], camera)
            if isinstance(enemy, Boss) and enemy.charging:
                x = enemy.x - camera + (enemy.width - self.attack_warning.width) / 2
                stamp(screen, self.attack_warning, x, enemy.y - self.attack_warning.height - 2)

        player = game.player
        blink_step = player.invincible // 4
        hide_player = game.state == "PLAYING" and blink_step % 2 == 1
        if not hide_player:
            picture = self.player[player.sprite, player.facing]
            self.draw_robot(screen, player, picture, camera)

    def draw_robot(self, screen, robot, picture, camera):
        screen_x = robot.x - camera
        x = screen_x + (robot.width - picture.width) / 2
        feet_y = robot.y + robot.height
        y = feet_y - picture.height
        if x + picture.width > 0 and x < WIDTH:
            stamp(screen, picture, x, y)

    def draw_bullets(self, screen, game, camera):
        for bullet in game.bullets:
            picture = self.shots[bullet.facing]
            screen_x = bullet.x - camera
            if screen_x < -picture.width or screen_x >= WIDTH:
                continue
            x = screen_x + (bullet.width - picture.width) / 2
            y = bullet.y + (bullet.height - picture.height) / 2
            stamp(screen, picture, x, y)

        for bullet in game.boss_bullets:
            stamp(screen, self.boss_shot, bullet.x - camera, bullet.y)

    @lru_cache(maxsize=1)
    def terrain(self, stage):
        pieces = []
        terrain_tiles = [(stage.ground, self.floor),
                         (stage.platforms, self.platform),
                         (stage.crates, self.crate)]
        for rectangles, tile in terrain_tiles:
            for x, y, width, height in rectangles:
                block = self.tile_rectangle(tile, width, height)
                mask = block.getchannel("A")
                if mask.getextrema() == (255, 255):
                    mask = None
                pieces.append((x, y, block.convert("RGB"), mask))
        return pieces

    def tile_rectangle(self, tile, width, height):
        block = Image.new("RGBA", (width, height))
        for top in range(0, height, tile.height):
            for left in range(0, width, tile.width):
                block.paste(tile, (left, top))
        return block

    @lru_cache(maxsize=1)
    def background(self, stage, camera):
        sky_distance = camera // 3
        sky_left = sky_distance % self.sky_repeat_width
        screen = self.sky_strip.crop((sky_left, 0, sky_left + WIDTH, HEIGHT))

        camera_right = camera + WIDTH
        for x, y, picture, mask in self.terrain(stage):
            if x < camera_right and x + picture.width > camera:
                screen.paste(picture, (x - camera, y), mask)
        x, y, width, _ = stage.exit
        if x < camera_right and x + width > camera:
            stamp(screen, self.door, x - camera - 3, y - 15)
        return screen

    @lru_cache(maxsize=1)
    def scoreboard(self, hp, stage_number, best_stage, boss_hp=None, kills=0):
        height = 26
        if boss_hp is not None:
            height = 40
        bar = Image.new("RGB", (WIDTH, height), INK)
        draw = ImageDraw.Draw(bar)
        draw.line((0, 25, WIDTH - 1, 25), fill=EDGE)
        self.text(bar, 7, 2, "HP", MUTED)
        x = 7
        for heart_number in range(1, MAX_HP + 1):
            color = EDGE
            if heart_number <= hp:
                color = MINT
            draw.polygon([(x + 1, 14), (x + 8, 14), (x + 7, 20), (x, 20)], fill=color)
            x += 10
        self.draw_counter(bar, 68, "STAGE", stage_number, WHITE)
        self.draw_counter(bar, 125, "KILLS", kills, MINT)
        self.draw_counter(bar, 182, "BEST", best_stage, GOLD)
        if boss_hp is None:
            return bar

        self.text(bar, 7, 29, "BOSS", GOLD)
        bar.paste(EDGE, (40, 30, 140, 35))
        if boss_hp > 0:
            filled_width = 100 * boss_hp // Boss.HP
            bar.paste(GOLD, (40, 30, 40 + filled_width, 35))
            self.text(bar, 160, 29, "EXIT LOCKED", MUTED)
        else:
            self.text(bar, 160, 29, "EXIT OPEN", MINT)
        return bar

    def draw_counter(self, bar, x, label, number, color):
        self.text(bar, x, 2, label, MUTED)
        digits = f"{number:02}"
        if len(digits) <= 4:
            self.text(bar, x, 10, digits, color, scale=2)
        else:
            self.text(bar, x, 14, digits, color)

    def draw_message(self, screen, game):
        if game.state == "GAME_OVER":
            stamp(screen, self.game_over_panel, 8, 51)
            self.text(screen, 120, 117, f"STAGE {game.stage_number}", WHITE, 2, center=True)
            self.text(screen, 120, 142, f"BEST STAGE  {game.best_stage}", GOLD, center=True)
            self.text(screen, 120, 155, f"BEST KILLS  {game.best_kills}", GOLD, center=True)
        elif game.state in ("STAGE_CLEAR", "COUNTDOWN"):
            stamp(screen, self.clear_panel, 8, 67)
            if game.state == "COUNTDOWN":
                self.text(screen, 120, 128, str(game.countdown), GOLD, 5, center=True)
            else:
                self.text(screen, 120, 132, f"{game.stage_number + 1:02}", WHITE, 3, center=True)

    def prepare_boss_attack_pictures(self):
        self.attack_warning = Image.new("RGBA", (15, 14))
        draw = ImageDraw.Draw(self.attack_warning)
        draw.polygon([(7, 0), (14, 13), (0, 13)], fill=GOLD, outline=INK)
        draw.rectangle((6, 5, 8, 8), fill=INK)
        draw.rectangle((6, 10, 8, 11), fill=INK)

        self.boss_shot = Image.new("RGBA", (8, 6))
        draw = ImageDraw.Draw(self.boss_shot)
        draw.ellipse((0, 0, 7, 5), fill="#ff6688", outline=INK)
        draw.rectangle((3, 2, 4, 3), fill=WHITE)

    def prepare_robot_pictures(self):
        self.player = {}
        for name in PLAYER_NAMES:
            picture = self.robot_picture("player", name)
            self.player[name, 1] = picture
            self.player[name, -1] = ImageOps.mirror(picture)

        self.enemy = {}
        self.enemy["enemy_red_idle"] = self.robot_picture("enemy", "enemy_red_idle")
        for direction in ("left", "right"):
            for number in range(1, 4):
                name = f"enemy_red_walk_{direction}_{number:02}"
                picture = self.robot_picture("enemy", name)
                self.enemy[name] = ImageOps.mirror(picture)

        self.boss = {}
        for name, picture in self.enemy.items():
            double_size = (picture.width * 2, picture.height * 2)
            self.boss[name] = picture.resize(double_size, NEAREST)

    def prepare_sky(self):
        factory = self.load_picture("background/factory.png", (252, 252))
        sky = factory.crop((0, 0, 252, 199))
        sky = ImageOps.grayscale(sky)
        sky = ImageOps.colorize(sky, "#12233a", "#4f7580")
        sky = sky.resize((252, 200), NEAREST)

        self.sky_repeat_width = 2 * sky.width
        self.sky_strip = Image.new("RGB", (self.sky_repeat_width + WIDTH, HEIGHT), INK)
        self.sky_strip.paste(sky, (0, 0))
        self.sky_strip.paste(ImageOps.mirror(sky), (sky.width, 0))
        self.sky_strip.paste(sky, (self.sky_repeat_width, 0))

    def load_picture(self, filename, size, mode="RGBA"):
        try:
            with Image.open(self.root / filename) as source:
                picture = source.convert(mode)
                return picture.resize(size, NEAREST)
        except (OSError, ValueError):
            print(f"그림 파일을 읽을 수 없습니다: {self.root / filename}", file=sys.stderr)
            if mode == "L":
                return None
            picture = Image.new(mode, size)
            draw = ImageDraw.Draw(picture)
            width, height = size
            draw.rectangle((1, 1, width - 2, height - 2), fill=PANEL, outline=GOLD)
            draw.line((2, height - 3, width - 3, 2), fill=GOLD)
            return picture

    def robot_picture(self, group, name):
        picture = self.load_picture(f"{group}/{name}.png", (32, 32))
        bounds = picture.getchannel("A").getbbox()
        feet = picture.height
        if bounds is not None:
            feet = bounds[3]
        x = 4
        if name in ("player_shoot_idle", "player_shoot_jump"):
            x += 4
        elif name.startswith("player_shoot_walk"):
            x += 2
        result = Image.new("RGBA", (40, 32))
        result.paste(picture, (x, 32 - feet))
        return result

    def text(self, screen, x, y, word, color, scale=1, center=False):
        mask = self._mask(word, scale)
        if center:
            x -= mask.width // 2
        screen.paste(color, (x, y), mask)

    def _mask(self, word, scale):
        width = 6 * len(word) - 1
        if self.font is None:
            font = ImageFont.load_default()
            left, top, right, bottom = font.getbbox(word)
            mask = Image.new("L", (max(1, right - left), max(1, bottom - top)))
            ImageDraw.Draw(mask).text((-left, -top), word, font=font, fill=255)
        else:
            mask = Image.new("L", (width, 7))
            next_x = 0
            for letter in word:
                number = ord(letter) - ord(" ")
                column = number % 16
                row = number // 16
                x = column * 6
                y = row * 8
                glyph = self.font.crop((x, y, x + 5, y + 7))
                mask.paste(glyph, (next_x, 0))
                next_x += 6
        return mask.resize((width * scale, 7 * scale), NEAREST)
