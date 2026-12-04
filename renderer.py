import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

W = H = 240
NEAREST = Image.Resampling.NEAREST
INK = "#0b1929"
PANEL = "#102b39"
EDGE = "#31515b"
MINT = "#80e8d2"
WHITE = "#f0f5dc"
GOLD = "#ffbb56"
RED = "#ff8079"
MUTED = "#a0bdbe"

PLAYER_NAMES = (
    "player_idle", "player_walk_01", "player_walk_02", "player_walk_03",
    "player_jump_start", "player_jump_up", "player_jump_down",
    "player_shoot_idle", "player_shoot_walk_01", "player_shoot_walk_02",
    "player_shoot_jump",
)


def stamp(image, sprite, x, y):
    image.paste(sprite, (round(x), round(y)), sprite)


class Renderer:

    def __init__(self, asset_dir=None):
        self.root = Path(asset_dir or Path(__file__).parent / "assets")
        self.player = {}
        self.enemy = {}
        for name in PLAYER_NAMES:
            sprite = self._robot("player", name)
            self.player[name, 1] = sprite
            self.player[name, -1] = ImageOps.mirror(sprite)
        self.enemy["enemy_red_idle"] = self._robot("enemy", "enemy_red_idle")
        for direction in ("left", "right"):
            for frame in range(1, 4):
                name = f"enemy_red_walk_{direction}_{frame:02}"
                self.enemy[name] = ImageOps.mirror(self._robot("enemy", name))

        shot = self._open("effects/bullet.png", (8, 5))
        self.shots = {1: shot, -1: ImageOps.mirror(shot)}
        self.floor = self._open("background/floor.png", (32, 40))
        self.platform = self._open("background/platform.png", (24, 12))
        self.crate = self._open("background/crate.png", (24, 24))
        self.font = self._open("background/font.png", (96, 48), font=True)
        factory = self._open("background/factory.png", (252, 252))
        gray = ImageOps.grayscale(factory.crop((0, 0, 252, 199)))
        self.factory = ImageOps.colorize(gray, "#12233a", "#4f7580").resize((252, 200), NEAREST)
        self.factory_mirror = ImageOps.mirror(self.factory)
        self.title_factory = ImageOps.colorize(gray, "#101d33", "#47717c").resize((240, 172), NEAREST)

    def _open(self, rel, size, font=False):
        try:
            with Image.open(self.root / rel) as source:
                return source.convert("L" if font else "RGBA").resize(size, NEAREST)
        except (OSError, ValueError):
            print(f"Missing or invalid image: {self.root / rel}", file=sys.stderr)
            if font:
                return None
            sprite = Image.new("RGBA", size)
            d = ImageDraw.Draw(sprite)
            w, h = size
            d.rectangle((1, 1, w-2, h-2), fill=PANEL, outline=GOLD)
            d.line((2, h-3, w-3, 2), fill=GOLD)
            return sprite

    def _robot(self, group, name):
        sprite = self._open(f"{group}/{name}.png", (32, 32))
        bounds = sprite.getchannel("A").getbbox()
        foot = bounds[3] if bounds else 32
        offset = 0
        if name in ("player_shoot_idle", "player_shoot_jump"):
            offset = 4
        elif name.startswith("player_shoot_walk"):
            offset = 2
        fixed = Image.new("RGBA", (40, 32))
        fixed.paste(sprite, (4+offset, 32-foot))
        return fixed

    @lru_cache(maxsize=128)
    def _mask(self, word, scale):
        if self.font is None:
            font = ImageFont.load_default()
            bbox = font.getbbox(word)
            mask = Image.new("L", (max(1, bbox[2]-bbox[0]), max(1, bbox[3]-bbox[1])))
            ImageDraw.Draw(mask).text((-bbox[0], -bbox[1]), word, font=font, fill=255)
            return mask.resize(((6*len(word)-1)*scale, 7*scale), NEAREST)
        mask = Image.new("L", (6 * len(word)-1, 7))
        for i, char in enumerate(word):
            index = ord(char)-32
            x = index % 16 * 6
            y = index // 16 * 8
            mask.paste(self.font.crop((x, y, x+5, y+7)), (6*i, 0))
        if scale > 1:
            mask = mask.resize((mask.width*scale, 7*scale), NEAREST)
        return mask

    def _text(self, im, x, y, word, color=WHITE, scale=1, center=False):
        mask = self._mask(word, scale)
        if center:
            x -= mask.width//2
        im.paste(color, (int(x), int(y), int(x)+mask.width, int(y)+mask.height), mask)

    def _logo(self, im, x, y, word, color):
        mask = self._mask(word, 5)
        tilt = Image.new("L", (mask.width+7, mask.height))
        for row in range(0, mask.height, 5):
            tilt.paste(mask.crop((0, row, mask.width, row+5)), (6-row//5, row))
        for dx, dy, ink in [(0, 4, INK), (0, 2, "#347284"), (0, 0, color)]:
            box = (x+dx, y+dy, x+dx+tilt.width, y+dy+tilt.height)
            im.paste(ink, box, tilt)

    def _button(self, im, y, label):
        d = ImageDraw.Draw(im)
        d.polygon([(20,y),(220,y),(225,y+5),(225,y+23),(15,y+23),(15,y+5)], fill=MINT)
        d.polygon([(29,y+7),(29,y+16),(36,y+11)], fill=INK)
        self._text(im, 123, y+8, label, INK, center=True)

    def _start(self, game, pi):
        im = Image.new("RGB", (W,H), INK)
        im.paste(self.title_factory, (0,0))
        d = ImageDraw.Draw(im)
        d.polygon([(0,0),(150,0),(117,34),(0,34)], fill=INK)
        self._text(im, 11, 13, f"BEST {game.best_stage:02}", MINT)
        self._logo(im, 10, 41, "ROBOT", WHITE)
        self._logo(im, 10, 85, "RUN", GOLD)
        for x in (104, 116):
            d.polygon([(x,107),(x+7,107),(x+2,119),(x-5,119)], fill=GOLD)
        hero = self.player["player_walk_03", 1].resize((120,96), NEAREST)
        stamp(im, hero, 113, 67)
        for x in range(0,W,self.floor.width):
            stamp(im, self.floor, x, 163)
        d.rectangle((0, 175, 239, 239), fill=INK)
        self._button(im, 182, "CENTER TO START" if pi else "ENTER TO START")
        for x, action, key in [(40,"MOVE","L/R" if pi else "A/D"),
                               (120,"JUMP","UP" if pi else "SPACE"),
                               (200,"FIRE","CENTER" if pi else "Z")]:
            self._text(im,x,214,action,MUTED,center=True)
            self._text(im,x,226,key,WHITE,center=True)
        return im

    def _tiles(self, im, block, sprite, camera):
        x, y, w, h = block
        if x >= camera+W or x+w <= camera:
            return
        tile_h = min(h, sprite.height)
        for row in range(0, h, tile_h):
            start = max(0, (camera-x)//sprite.width)*sprite.width
            for offset in range(start, min(w, camera+W-x), sprite.width):
                right = min(sprite.width, w-offset)
                bottom = min(sprite.height, h-row)
                tile = sprite
                if right != sprite.width or bottom != sprite.height:
                    tile = sprite.crop((0, 0, right, bottom))
                stamp(im, tile, x+offset-camera, y+row)

    def _door(self, im, block, camera):
        x, y, w, h = block
        x -= camera
        if x >= W or x+w <= 0:
            return
        d = ImageDraw.Draw(im)
        d.rectangle((x-3,y-2,x+w+2,y+h-1), fill=INK, outline=EDGE)
        d.rectangle((x,y,x+w-1,y+h-1), fill="#185358", outline=MINT)
        d.rectangle((x+4,y+3,x+w-5,y+h-1), fill=PANEL)
        d.line((x+w//2,y+4,x+w//2,y+h-2),fill=EDGE)
        mid = y+h//2
        for dx in (-5,2):
            xx=x+w//2+dx
            d.line([(xx-2,mid-4),(xx+2,mid),(xx-2,mid+4)],width=2,fill=MINT)
        cx = x+w//2
        d.rectangle((cx-15,y-15,cx+15,y-3),fill=INK)
        self._text(im,cx,y-12,"EXIT",MINT,center=True)

    def _hud(self, im, game):
        d = ImageDraw.Draw(im)
        d.rectangle((0,0,239,25),fill=INK)
        d.line((0,25,239,25),fill=EDGE)
        self._text(im,7,4,"HP",MUTED)
        for index in range(5):
            x = 7+10*index
            d.polygon([(x+1,14),(x+8,14),(x+7,20),(x,20)],
                      fill=MINT if index < game.player.hp else EDGE)
        for x, label, number in ((68, "STAGE", game.stage_number), (160, "BEST", game.best_stage)):
            self._text(im, x, 9, label, MUTED)
            digits = f"{number:02}"
            scale = 2 if len(digits) <= 3 else 1
            self._text(im, x + 34, 6 if scale == 2 else 9, digits,
                       WHITE if label == "STAGE" else GOLD, scale)

    def _panel(self, im, top, bottom, color):
        d=ImageDraw.Draw(im)
        d.rectangle((10,top+3,232,bottom+3),fill=INK)
        d.rectangle((8,top,230,bottom),fill=PANEL,outline=EDGE)
        d.rectangle((9,top+1,15,top+3),fill=color)
        d.rectangle((223,bottom-3,229,bottom-1),fill=color)

    def _overlay(self, im, game, pi):
        if game.state == "GAME_OVER":
            self._panel(im,51,205,RED)
            self._text(im,120,66,"GAME OVER",RED,3,True)
            self._text(im,120,104,"YOU DIED ON",MUTED,center=True)
            self._text(im,120,117,f"STAGE {game.stage_number}",WHITE,2,True)
            self._text(im,120,147,f"BEST STAGE  {game.best_stage}",GOLD,center=True)
            self._button(im,173,"CENTER TO RESTART" if pi else "PRESS R TO RESTART")
        elif game.state in ("STAGE_CLEAR", "COUNTDOWN"):
            self._panel(im,67,176,MINT)
            self._text(im,120,80,"STAGE CLEAR!",MINT,2,True)
            self._text(im,120,109,"NEXT STAGE",MUTED,center=True)
            if game.state == "COUNTDOWN":
                self._text(im,120,128,str(game.countdown),GOLD,5,True)
            else:
                self._text(im,120,132,f"{game.stage_number + 1:02}",WHITE,3,True)

    def render(self, game, pi=False):
        if game.state == "START":
            return self._start(game, pi)
        camera = int(game.camera_x)
        im = Image.new("RGB", (W,H), INK)
        offset = camera//3
        width = self.factory.width
        for tile in range(offset//width,(offset+W-1)//width+1):
            bg = self.factory_mirror if tile%2 else self.factory
            im.paste(bg,(tile*width-offset,0))
        for blocks, tile in ((game.stage.ground, self.floor),
                             (game.stage.platforms, self.platform),
                             (game.stage.crates, self.crate)):
            for block in blocks:
                self._tiles(im, block, tile, camera)
        self._door(im, game.stage.exit, camera)

        for enemy in game.enemies:
            if camera - 32 < enemy.x < camera + W + 16:
                self._draw_actor(im, enemy, self.enemy[enemy.sprite], camera)
        player = game.player
        blinking = player.invincible and (player.invincible // 4) % 2 == 1
        if not blinking or game.state != "PLAYING":
            self._draw_actor(im, player, self.player[player.sprite, player.facing], camera)

        for bullet in game.bullets:
            if camera - 8 <= bullet.x < camera + W:
                sprite = self.shots[bullet.facing]
                x = bullet.x + (bullet.width - sprite.width) / 2 - camera
                y = bullet.y + (bullet.height - sprite.height) / 2
                stamp(im, sprite, x, y)
        self._hud(im, game)
        self._overlay(im, game, pi)
        return im

    def _draw_actor(self, image, actor, sprite, camera):
        x = actor.x + (actor.width - sprite.width) / 2 - camera
        y = actor.y + actor.height - sprite.height
        stamp(image, sprite, x, y)
