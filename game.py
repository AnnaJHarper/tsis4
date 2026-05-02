import pygame
import random
from config import *
import db

pygame.init()

font = pygame.font.SysFont("Verdana", 24)
small_font = pygame.font.SysFont("Verdana", 18)
big_font = pygame.font.SysFont("Verdana", 50)

def get_random_pos(exclude_lists):
    while True:
        x = random.randrange(CELL * 2, WIDTH - CELL * 2, CELL)
        y = random.randrange(CELL * 2, HEIGHT - CELL * 2, CELL)
        valid = True
        for lst in exclude_lists:
            if (x, y) in lst:
                valid = False
                break
        if valid:
            return (x, y)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Advanced Snake PostgreSQL")
        self.clock = pygame.time.Clock()
        self.settings = load_settings()
        self.state = "NAME_INPUT"
        self.username = ""
        self.pb = 0
        self.running = True

        # Game variables
        self.reset_game()
        db.init_db()

    def reset_game(self):
        self.snake = [(300, 300), (280, 300), (260, 300)]
        self.dx, self.dy = CELL, 0
        self.score = 0
        self.level = 1
        self.base_speed = 8
        self.speed_mod = 0
        self.food_count = 0
        
        self.obstacles = []
        self.shield_active = False
        self.powerup = None # dict: {'type': 'speed', 'pos': (x,y), 'spawn_time': ms}
        self.active_powerup = None # dict: {'type': 'speed', 'end_time': ms}
        
        self.spawn_food()
        self.spawn_poison()

    def spawn_food(self):
        self.food_pos = get_random_pos([self.snake, self.obstacles])
        self.food_weight = random.choice([1, 2, 3])
        self.food_spawn_time = pygame.time.get_ticks()

    def spawn_poison(self):
        self.poison_pos = get_random_pos([self.snake, self.obstacles, [self.food_pos]])

    def spawn_powerup(self):
        types = ['speed', 'slow', 'shield']
        self.powerup = {
            'type': random.choice(types),
            'pos': get_random_pos([self.snake, self.obstacles, [self.food_pos, self.poison_pos]]),
            'spawn_time': pygame.time.get_ticks()
        }

    def generate_obstacles(self):
        self.obstacles.clear()
        if self.level >= 3:
            num_blocks = (self.level - 2) * 5
            head_x, head_y = self.snake[0]
            for _ in range(num_blocks):
                while True:
                    pos = get_random_pos([self.snake, [self.food_pos, self.poison_pos]])
                    # Prevent spawn too close to head
                    if abs(pos[0] - head_x) > CELL*3 and abs(pos[1] - head_y) > CELL*3:
                        self.obstacles.append(pos)
                        break

    def draw_button(self, text, y_pos, color, hover_color):
        mouse_pos = pygame.mouse.get_pos()
        rect = pygame.Rect(WIDTH//2 - 100, y_pos, 200, 50)
        is_hover = rect.collidepoint(mouse_pos)
        
        pygame.draw.rect(self.screen, hover_color if is_hover else color, rect, border_radius=10)
        txt_surf = font.render(text, True, WHITE)
        self.screen.blit(txt_surf, txt_surf.get_rect(center=rect.center))
        return rect, is_hover

    def handle_menu(self):
        self.screen.fill(WHITE)
        title = big_font.render("SNAKE GAME", True, BLACK)
        self.screen.blit(title, title.get_rect(center=(WIDTH//2, 100)))

        user_text = font.render(f"Player: {self.username} | PB: {self.pb}", True, DARK_GRAY)
        self.screen.blit(user_text, user_text.get_rect(center=(WIDTH//2, 160)))

        play_rect, play_h = self.draw_button("Play", 250, GREEN, DARK_GRAY)
        lead_rect, lead_h = self.draw_button("Leaderboard", 320, ORANGE, DARK_GRAY)
        set_rect, set_h = self.draw_button("Settings", 390, GRAY, DARK_GRAY)
        quit_rect, quit_h = self.draw_button("Quit", 460, RED, DARK_RED)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                if play_h:
                    self.reset_game()
                    self.state = "PLAYING"
                if lead_h: self.state = "LEADERBOARD"
                if set_h: self.state = "SETTINGS"
                if quit_h: self.running = False

    def handle_playing(self):
        current_time = pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP and self.dy == 0:
                    self.dx, self.dy = 0, -CELL
                elif event.key == pygame.K_DOWN and self.dy == 0:
                    self.dx, self.dy = 0, CELL
                elif event.key == pygame.K_LEFT and self.dx == 0:
                    self.dx, self.dy = -CELL, 0
                elif event.key == pygame.K_RIGHT and self.dx == 0:
                    self.dx, self.dy = CELL, 0

        # Disappearing Food logic (5 seconds)
        if current_time - self.food_spawn_time >= 5000:
            self.spawn_food()

        # Powerup disappear logic (8 seconds)
        if self.powerup and current_time - self.powerup['spawn_time'] >= 8000:
            self.powerup = None

        # Active powerup expire logic (5 seconds)
        if self.active_powerup and current_time >= self.active_powerup['end_time']:
            self.speed_mod = 0
            self.active_powerup = None

        # Movement
        head_x, head_y = self.snake[0]
        new_head = (head_x + self.dx, head_y + self.dy)
        hit_wall = new_head[0] < CELL or new_head[0] >= WIDTH - CELL or new_head[1] < CELL or new_head[1] >= HEIGHT - CELL

        collision = hit_wall or new_head in self.snake or new_head in self.obstacles

        if collision:
            if self.shield_active:
                self.shield_active = False
                # Wrap around if hit wall, or just ignore self/obstacle once
                if hit_wall:
                    new_head = (new_head[0] % WIDTH, new_head[1] % HEIGHT)
                    if new_head[0] < CELL: new_head = (WIDTH - CELL*2, new_head[1])
                    if new_head[1] < CELL: new_head = (new_head[0], HEIGHT - CELL*2)
                self.snake.insert(0, new_head)
                self.snake.pop()
            else:
                db.save_session(self.username, self.score, self.level)
                self.pb = max(self.pb, self.score)
                self.state = "GAME_OVER"
                return
        else:
            self.snake.insert(0, new_head)
            
            # Eat normal food
            if new_head == self.food_pos:
                self.score += self.food_weight
                self.food_count += 1
                self.spawn_food()
                
                # 20% chance to spawn powerup
                if not self.powerup and random.random() < 0.2:
                    self.spawn_powerup()

                if self.food_count >= 3:
                    self.level += 1
                    self.base_speed += 1
                    self.food_count = 0
                    self.generate_obstacles()
            else:
                self.snake.pop()

            # Eat poison
            if new_head == self.poison_pos:
                if len(self.snake) > 2:
                    self.snake.pop()
                    self.snake.pop()
                    self.spawn_poison()
                else:
                    db.save_session(self.username, self.score, self.level)
                    self.pb = max(self.pb, self.score)
                    self.state = "GAME_OVER"
                    return

            # Eat PowerUp
            if self.powerup and new_head == self.powerup['pos']:
                ptype = self.powerup['type']
                if ptype == 'speed':
                    self.speed_mod = 5
                    self.active_powerup = {'type': 'speed', 'end_time': current_time + 5000}
                elif ptype == 'slow':
                    self.speed_mod = -4
                    self.active_powerup = {'type': 'slow', 'end_time': current_time + 5000}
                elif ptype == 'shield':
                    self.shield_active = True
                self.powerup = None

        self.render_game()

    def render_game(self):
        self.screen.fill(WHITE)
        
        # Grid Overlay
        if self.settings["grid"]:
            for x in range(CELL, WIDTH-CELL, CELL):
                pygame.draw.line(self.screen, GRAY, (x, CELL), (x, HEIGHT-CELL))
            for y in range(CELL, HEIGHT-CELL, CELL):
                pygame.draw.line(self.screen, GRAY, (CELL, y), (WIDTH-CELL, y))

        # Borders
        pygame.draw.rect(self.screen, BLACK, (0, 0, WIDTH, CELL))
        pygame.draw.rect(self.screen, BLACK, (0, HEIGHT-CELL, WIDTH, CELL))
        pygame.draw.rect(self.screen, BLACK, (0, 0, CELL, HEIGHT))
        pygame.draw.rect(self.screen, BLACK, (WIDTH-CELL, 0, CELL, HEIGHT))

        # Obstacles
        for obs in self.obstacles:
            pygame.draw.rect(self.screen, DARK_GRAY, (*obs, CELL, CELL))

        # Food
        color = RED if self.food_weight == 1 else ORANGE if self.food_weight == 2 else PURPLE
        size = CELL + (self.food_weight - 1)*4
        offset = (CELL - size) // 2
        pygame.draw.rect(self.screen, color, (self.food_pos[0]+offset, self.food_pos[1]+offset, size, size))

        # Poison
        pygame.draw.rect(self.screen, DARK_RED, (*self.poison_pos, CELL, CELL))
        pygame.draw.circle(self.screen, BLACK, (self.poison_pos[0]+CELL//2, self.poison_pos[1]+CELL//2), CELL//4)

        # Powerup
        if self.powerup:
            color = CYAN if self.powerup['type'] == 'speed' else YELLOW if self.powerup['type'] == 'slow' else BLUE
            pygame.draw.polygon(self.screen, color, [
                (self.powerup['pos'][0] + CELL//2, self.powerup['pos'][1]),
                (self.powerup['pos'][0], self.powerup['pos'][1] + CELL),
                (self.powerup['pos'][0] + CELL, self.powerup['pos'][1] + CELL)
            ])

        # Snake
        scolor = tuple(self.settings["snake_color"])
        for i, part in enumerate(self.snake):
            c = BLUE if (self.shield_active and i == 0) else scolor
            pygame.draw.rect(self.screen, c, (*part, CELL, CELL))

        # UI
        ui_text = font.render(f"Score: {self.score}  Level: {self.level}  PB: {self.pb}", True, BLACK)
        self.screen.blit(ui_text, (CELL + 5, CELL + 5))
        
        pygame.display.flip()
        
        current_speed = max(3, self.base_speed + self.speed_mod)
        self.clock.tick(current_speed)

    def handle_game_over(self):
        self.screen.fill(WHITE)
        txt = big_font.render("GAME OVER", True, RED)
        self.screen.blit(txt, txt.get_rect(center=(WIDTH//2, 150)))
        
        stats = font.render(f"Score: {self.score} | Level: {self.level}", True, BLACK)
        self.screen.blit(stats, stats.get_rect(center=(WIDTH//2, 230)))

        ret_rect, ret_h = self.draw_button("Retry", 320, GREEN, DARK_GRAY)
        menu_rect, menu_h = self.draw_button("Main Menu", 390, GRAY, DARK_GRAY)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                if ret_h:
                    self.reset_game()
                    self.state = "PLAYING"
                if menu_h:
                    self.state = "MENU"

    def handle_leaderboard(self):
        self.screen.fill(WHITE)
        title = big_font.render("TOP 10", True, BLACK)
        self.screen.blit(title, title.get_rect(center=(WIDTH//2, 50)))

        top_10 = db.get_top_10()
        y = 120
        for i, (usr, sc, lvl, dt) in enumerate(top_10):
            row = small_font.render(f"{i+1}. {usr[:10]:<10} | Score: {sc} | Lvl: {lvl} | {dt}", True, BLACK)
            self.screen.blit(row, (50, y))
            y += 35

        back_rect, back_h = self.draw_button("Back", 500, RED, DARK_RED)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                if back_h: self.state = "MENU"

    def handle_settings(self):
        self.screen.fill(WHITE)
        title = big_font.render("SETTINGS", True, BLACK)
        self.screen.blit(title, title.get_rect(center=(WIDTH//2, 50)))

        # Toggles
        grid_col = GREEN if self.settings["grid"] else RED
        sound_col = GREEN if self.settings["sound"] else RED

        grid_rect, grid_h = self.draw_button(f"Grid: {'ON' if self.settings['grid'] else 'OFF'}", 150, grid_col, DARK_GRAY)
        sound_rect, sound_h = self.draw_button(f"Sound: {'ON' if self.settings['sound'] else 'OFF'}", 220, sound_col, DARK_GRAY)
        
        color_text = font.render("Snake Color:", True, BLACK)
        self.screen.blit(color_text, (WIDTH//2 - 100, 300))
        
        c_green, h_g = self.draw_button("Green", 340, GREEN, DARK_GRAY)
        c_blue, h_b = self.draw_button("Blue", 410, BLUE, DARK_GRAY)

        back_rect, back_h = self.draw_button("Save & Back", 500, GRAY, DARK_GRAY)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                if grid_h: self.settings["grid"] = not self.settings["grid"]
                if sound_h: self.settings["sound"] = not self.settings["sound"]
                if h_g: self.settings["snake_color"] = list(GREEN)
                if h_b: self.settings["snake_color"] = list(BLUE)
                if back_h:
                    save_settings(self.settings)
                    self.state = "MENU"

    def handle_name_input(self):
        self.screen.fill(WHITE)
        title = big_font.render("Enter Username:", True, BLACK)
        self.screen.blit(title, title.get_rect(center=(WIDTH//2, 200)))

        name_surf = big_font.render(self.username + ("_" if pygame.time.get_ticks() % 1000 < 500 else ""), True, BLUE)
        self.screen.blit(name_surf, name_surf.get_rect(center=(WIDTH//2, 300)))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN and len(self.username) > 0:
                    self.pb = db.get_personal_best(self.username)
                    self.state = "MENU"
                elif event.key == pygame.K_BACKSPACE:
                    self.username = self.username[:-1]
                else:
                    if len(self.username) < 15 and event.unicode.isalnum():
                        self.username += event.unicode

    def run(self):
        while self.running:
            if self.state == "NAME_INPUT": self.handle_name_input()
            elif self.state == "MENU": self.handle_menu()
            elif self.state == "PLAYING": self.handle_playing()
            elif self.state == "GAME_OVER": self.handle_game_over()
            elif self.state == "LEADERBOARD": self.handle_leaderboard()
            elif self.state == "SETTINGS": self.handle_settings()
            
            if self.state != "PLAYING":
                pygame.display.flip()
                self.clock.tick(30)

        pygame.quit()