import math
import random

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.uix.widget import Widget
from kivy.uix.label import Label

RADIUS = 110
FPS = 60


class Game(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.hud = Label(text="", font_size="18sp", pos=(10, 0), size_hint=(None, None))
        self.add_widget(self.hud)
        self.msg = Label(text="", font_size="20sp", color=(1, 0.33, 0.33, 1),
                         size_hint=(None, None))
        self.add_widget(self.msg)
        self.bind(size=self._update_layout, pos=self._update_layout)
        self.reset_game()
        Clock.schedule_interval(self.update, 1 / FPS)
        self.bind(on_touch_down=self._on_touch)

    # ---------- layout ----------
    @property
    def cx(self):
        return self.x + self.width / 2

    @property
    def cy(self):
        return self.y + self.height * 0.6

    def _update_layout(self, *args):
        self.hud.pos = (10, self.top - 40)
        self.msg.center_x = self.center_x
        self.msg.y = self.y + 80

    # ---------- state ----------
    def reset_game(self):
        self.angle = 0.0
        self.speed = 2.0
        self.direction = 1
        self.stage = 1
        self.stuck = []        # angles of stuck knives (in log frame)
        self.apples = []       # angles of apples (in log frame)
        self.apples_collected = 0
        self.score = 0
        self.knife_y = 240     # distance from log center
        self.knife_flying = False
        self.alive = True
        self.shake = 0
        self.particles = []
        self.fall = None
        self.player_knife_angle = 90
        for _ in range(3):
            self.try_add_apple()

    def try_add_apple(self):
        if len(self.apples) >= 4:
            return
        for _ in range(30):
            k = random.uniform(0, 360)
            ok = all(abs((k - x + 180) % 360 - 180) > 25 for x in self.apples + self.stuck)
            if ok:
                self.apples.append(k)
                return

    def spawn_particles(self, x, y, color, count):
        for _ in range(count):
            ang = random.uniform(0, 2 * math.pi)
            sp = random.uniform(1, 4)
            self.particles.append({
                "x": x, "y": y,
                "vx": math.cos(ang) * sp,
                "vy": math.sin(ang) * sp - 1,
                "size": random.randint(2, 4),
                "color": color,
                "life": random.randint(20, 40),
            })

    # ---------- logic ----------
    def update(self, dt):
        self.angle = (self.angle + self.speed * self.direction) % 360

        for p in self.particles[:]:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vy"] += 0.4
            p["life"] -= 1
            if p["life"] <= 0:
                self.particles.remove(p)

        if self.shake > 0:
            self.shake -= 1

        if self.alive and self.knife_flying:
            self.knife_y -= 28
            if self.knife_y <= RADIUS:
                hit_angle = (90 - self.angle) % 360
                collided = any(abs((hit_angle - k + 180) % 360 - 180) < 13 for k in self.stuck)
                self.knife_flying = False
                self.knife_y = 240

                if collided:
                    self.alive = False
                    self.fall = [0, 0, 90]
                    self.fall_pos = [self.cx, self.cy + RADIUS]
                    self.spawn_particles(self.cx, self.cy + RADIUS, (1, 1, 1), 18)
                else:
                    self.shake = 4
                    self.spawn_particles(self.cx, self.cy + RADIUS, (0.82, 0.55, 0.27), 10)
                    for a in self.apples[:]:
                        if abs((hit_angle - a + 180) % 360 - 180) < 19:
                            self.apples.remove(a)
                            self.apples_collected += 1
                            self.score += 5
                            self.spawn_particles(self.cx, self.cy + RADIUS + 15,
                                                 (1, 0.2, 0.2), 16)
                    self.stuck.append(hit_angle)
                    self.score += 1
                    if len(self.stuck) % 7 == 0:
                        self.stage += 1
                        self.direction *= -1
                        self.speed += 0.7
                    self.try_add_apple()

        if not self.alive and self.fall:
            self.fall_pos[0] += 7
            self.fall_pos[1] -= 16
            self.fall[2] += 18
            if self.fall_pos[1] < -100:
                self.fall = None

        self.draw_all()

    # ---------- drawing ----------
    def draw_all(self):
        self.canvas.clear()
        cx, cy = self.cx, self.cy
        r = RADIUS
        ox = oy = 0
        if self.shake:
            ox = random.randint(-self.shake, self.shake)
            oy = random.randint(-self.shake, self.shake)

        with self.canvas:
            Color(0.12, 0.12, 0.12, 1)
            Rectangle(pos=self.pos, size=self.size)

            # apples
            for a in self.apples:
                rad = math.radians(a + self.angle)
                ax = cx + math.cos(rad) * (r + 16) + ox
                ay = cy + math.sin(rad) * (r + 16) + oy
                Color(0.5, 0, 0, 1)
                Ellipse(pos=(ax - 14, ay - 14), size=(28, 28))
                Color(0.9, 0.1, 0.1, 1)
                Ellipse(pos=(ax - 12, ay - 12), size=(24, 24))
                Color(0.2, 0.8, 0.2, 1)
                Ellipse(pos=(ax, ay + 8), size=(9, 7))

            # stuck knives
            for k in self.stuck:
                self._draw_knife(cx + ox, cy + oy, k + self.angle, r)

            # log
            Color(0.23, 0.11, 0.02, 1)
            Ellipse(pos=(cx - r + ox, cy - r + oy), size=(2 * r, 2 * r))
            Color(0.36, 0.18, 0.05, 1)
            Ellipse(pos=(cx - r + 4 + ox, cy - r + 4 + oy), size=(2 * r - 8, 2 * r - 8))
            Color(0.85, 0.6, 0.32, 1)
            Line(circle=(cx + ox, cy + oy, r - 9), width=2)
            Color(0.75, 0.46, 0.19, 1)
            Line(circle=(cx + ox, cy + oy, r - 11), width=2)
            Color(0.75, 0.5, 0.22, 1)
            Line(circle=(cx + ox, cy + oy, 45), width=2)
            Color(0.62, 0.38, 0.13, 1)
            for i in range(4):
                tr = math.radians(self.angle + i * 90)
                Line(points=[
                    cx + math.cos(tr) * 15 + ox, cy + math.sin(tr) * 15 + oy,
                    cx + math.cos(tr) * (r - 12) + ox, cy + math.sin(tr) * (r - 12) + oy,
                ], width=2)

            # player knife or fallen knife
            if self.alive:
                self._draw_knife(cx + ox, cy + self.knife_y + oy, 90, None, player=True)
            elif self.fall:
                self._draw_knife(self.fall_pos[0] + ox, self.fall_pos[1] + oy,
                                 self.fall[2], None, player=True)

            # particles
            for p in self.particles:
                Color(*p["color"], 1)
                Ellipse(pos=(p["x"] - p["size"] + ox, p["y"] - p["size"] + oy),
                        size=(p["size"] * 2, p["size"] * 2))

        self.hud.text = f"Очки: {self.score}   Яблука: {self.apples_collected}   Ступінь: {self.stage}"
        self.hud.pos = (10, self.top - 40)
        self.msg.text = "" if self.alive else "ПРОИГРЫШ! Тап или пробел - рестарт"

    def _draw_knife(self, x, y, angle, r, player=False):
        """Draws a knife: blade tip at (x, y), handle pointing away from the log.
        For stuck knives the tip sits on the log edge at the given angle."""
        if player:
            a = math.radians(angle)
            dx, dy = math.cos(a), math.sin(a)
            # player knife: tip at (x, y) pointing up to the log
            base_x, base_y = x - dx * 30, y - dy * 30
            handle_x, handle_y = x - dx * 50, y - dy * 50
            Color(0.62, 0.38, 0.13, 1)
            Line(points=[handle_x, handle_y, base_x, base_y], width=3.5)
            Color(0.86, 0.86, 0.9, 1)
            Line(points=[base_x, base_y, x, y], width=2)
        else:
            a = math.radians(angle)
            tip_x = x + math.cos(a) * r
            tip_y = y + math.sin(a) * r
            dx, dy = math.cos(a), math.sin(a)
            base_x, base_y = tip_x + dx * 30, tip_y + dy * 30
            handle_x, handle_y = tip_x + dx * 50, tip_y + dy * 50
            Color(0.62, 0.38, 0.13, 1)
            Line(points=[handle_x, handle_y, base_x, base_y], width=3.5)
            Color(0.86, 0.86, 0.9, 1)
            Line(points=[base_x, base_y, tip_x, tip_y], width=2)

    # ---------- input ----------
    def _on_touch(self, widget, touch):
        if self.collide_point(*touch.pos):
            self.on_action()
        return False

    def on_action(self):
        if self.alive:
            if not self.knife_flying:
                self.knife_flying = True
                self.knife_y = 240
        else:
            self.reset_game()


class KnivesApp(App):
    def build(self):
        self.title = "Ножи и бревно"
        game = Game()
        Window.bind(on_key_down=self._on_key)
        self.game = game
        return game

    def _on_key(self, window, key, *args):
        if key == 32:  # space
            self.game.on_action()
        return True


if __name__ == "__main__":
    KnivesApp().run()
