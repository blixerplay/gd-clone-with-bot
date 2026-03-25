#!/usr/bin/env python3
"""
Geometry Dash Clone with Bot, Level Editor, and Main Menu
Built with Pygame
"""

import pygame
import sys
import json
import random

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
GRAVITY = 0.8
JUMP_STRENGTH = -15
PLAYER_SIZE = 40
GROUND_HEIGHT = 100
TILE_SIZE = 40

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
BLUE = (0, 100, 255)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
PURPLE = (128, 0, 128)
CYAN = (0, 255, 255)
GRAY = (128, 128, 128)
DARK_GRAY = (50, 50, 50)
LIGHT_GRAY = (200, 200, 200)

# Game States
STATE_MENU = "menu"
STATE_GAME = "game"
STATE_EDITOR = "editor"
STATE_LEVEL_SELECT = "level_select"


class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.velocity_y = 0
        self.on_ground = False
        self.rotation = 0
        self.dead = False
        
    def jump(self):
        if self.on_ground:
            self.velocity_y = JUMP_STRENGTH
            self.on_ground = False
            self.rotation = 0
            
    def update(self, platforms, spikes):
        # Apply gravity
        self.velocity_y += GRAVITY
        self.y += self.velocity_y
        
        # Rotate player when in air
        if not self.on_ground:
            self.rotation += 5
            if self.rotation >= 360:
                self.rotation = 0
        
        # Check ground collision
        self.on_ground = False
        ground_y = SCREEN_HEIGHT - GROUND_HEIGHT - PLAYER_SIZE
        
        if self.y >= ground_y:
            self.y = ground_y
            self.velocity_y = 0
            self.on_ground = True
            # Snap rotation to nearest 90 degrees when landing
            self.rotation = round(self.rotation / 90) * 90
        
        # Check platform collisions
        for platform in platforms:
            if self.check_platform_collision(platform):
                if self.velocity_y > 0:  # Falling
                    self.y = platform['y'] - PLAYER_SIZE
                    self.velocity_y = 0
                    self.on_ground = True
                    self.rotation = round(self.rotation / 90) * 90
        
        # Check spike collisions
        for spike in spikes:
            if self.check_spike_collision(spike):
                self.dead = True
    
    def check_platform_collision(self, platform):
        player_rect = pygame.Rect(self.x, self.y, PLAYER_SIZE, PLAYER_SIZE)
        plat_rect = pygame.Rect(platform['x'], platform['y'], platform['width'], platform['height'])
        return player_rect.colliderect(plat_rect)
    
    def check_spike_collision(self, spike):
        player_rect = pygame.Rect(self.x + 5, self.y + 5, PLAYER_SIZE - 10, PLAYER_SIZE - 10)
        spike_rect = pygame.Rect(spike['x'], spike['y'], TILE_SIZE, TILE_SIZE)
        return player_rect.colliderect(spike_rect)
    
    def draw(self, screen):
        # Create a surface for the rotating player
        player_surface = pygame.Surface((PLAYER_SIZE, PLAYER_SIZE), pygame.SRCALPHA)
        
        # Draw player body (square)
        pygame.draw.rect(player_surface, BLUE, (0, 0, PLAYER_SIZE, PLAYER_SIZE))
        pygame.draw.rect(player_surface, WHITE, (0, 0, PLAYER_SIZE, PLAYER_SIZE), 3)
        
        # Draw face
        eye_offset = 10
        pygame.draw.circle(player_surface, WHITE, (eye_offset, 12), 6)
        pygame.draw.circle(player_surface, WHITE, (PLAYER_SIZE - eye_offset, 12), 6)
        pygame.draw.circle(player_surface, BLACK, (eye_offset - 2, 12), 3)
        pygame.draw.circle(player_surface, BLACK, (PLAYER_SIZE - eye_offset - 2, 12), 3)
        
        # Rotate the surface
        rotated_surface = pygame.transform.rotate(player_surface, -self.rotation)
        rect = rotated_surface.get_rect(center=(self.x + PLAYER_SIZE // 2, self.y + PLAYER_SIZE // 2))
        screen.blit(rotated_surface, rect)


class Bot:
    def __init__(self, player):
        self.player = player
        self.jump_distance = 150  # Distance at which bot jumps before obstacle
        
    def update(self, platforms, spikes):
        """Bot logic to automatically complete the level"""
        # Find the nearest spike or obstacle
        nearest_obstacle = None
        min_distance = float('inf')
        
        for spike in spikes:
            distance = spike['x'] - self.player.x
            if 0 < distance < min_distance:
                min_distance = distance
                nearest_obstacle = spike
        
        # Also consider platform edges
        for platform in platforms:
            if platform['x'] > self.player.x:
                distance = platform['x'] - self.player.x
                if distance < min_distance and platform['y'] < self.player.y - 50:
                    min_distance = distance
                    nearest_obstacle = platform
        
        # Jump if obstacle is within range and player is on ground
        if nearest_obstacle and min_distance < self.jump_distance:
            if self.player.on_ground:
                self.player.jump()
        
        # Auto-jump over gaps
        if self.player.on_ground:
            ground_y = SCREEN_HEIGHT - GROUND_HEIGHT - PLAYER_SIZE
            # Check if there's a gap ahead
            ahead_x = self.player.x + PLAYER_SIZE + 50
            has_ground = False
            
            for platform in platforms:
                if (platform['x'] <= ahead_x <= platform['x'] + platform['width'] and
                    platform['y'] + platform['height'] >= ground_y + PLAYER_SIZE):
                    has_ground = True
                    break
            
            if not has_ground and ahead_x < SCREEN_WIDTH:
                self.player.jump()


class Camera:
    def __init__(self):
        self.x = 0
        self.speed = 5
        
    def update(self, player_x):
        # Camera follows player
        target_x = player_x - SCREEN_WIDTH // 3
        self.x += (target_x - self.x) * 0.1
        
    def apply(self, x):
        return x - self.x


class Level:
    def __init__(self, name="Custom Level"):
        self.name = name
        self.platforms = []
        self.spikes = []
        self.player_start = (100, SCREEN_HEIGHT - GROUND_HEIGHT - PLAYER_SIZE)
        self.length = 5000  # Level length in pixels
        
    def add_platform(self, x, y, width=None, height=None):
        if width is None:
            width = TILE_SIZE
        if height is None:
            height = TILE_SIZE
        self.platforms.append({'x': x, 'y': y, 'width': width, 'height': height})
    
    def add_spike(self, x, y):
        self.spikes.append({'x': x, 'y': y})
    
    def reset(self):
        self.platforms = []
        self.spikes = []
    
    def save(self, filename):
        data = {
            'name': self.name,
            'platforms': self.platforms,
            'spikes': self.spikes,
            'player_start': self.player_start,
            'length': self.length
        }
        with open(filename, 'w') as f:
            json.dump(data, f)
    
    @classmethod
    def load(cls, filename):
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            level = cls(data.get('name', 'Loaded Level'))
            level.platforms = data.get('platforms', [])
            level.spikes = data.get('spikes', [])
            level.player_start = tuple(data.get('player_start', (100, SCREEN_HEIGHT - GROUND_HEIGHT - PLAYER_SIZE)))
            level.length = data.get('length', 5000)
            return level
        except FileNotFoundError:
            return None
    
    def draw(self, screen, camera):
        # Draw ground
        ground_y = SCREEN_HEIGHT - GROUND_HEIGHT
        pygame.draw.rect(screen, GRAY, (0, ground_y, SCREEN_WIDTH, GROUND_HEIGHT))
        pygame.draw.line(screen, WHITE, (0, ground_y), (SCREEN_WIDTH, ground_y), 2)
        
        # Draw platforms
        for platform in self.platforms:
            screen_x = platform['x'] - camera.x
            screen_y = platform['y']
            if -TILE_SIZE <= screen_x <= SCREEN_WIDTH:
                pygame.draw.rect(screen, GREEN, (screen_x, screen_y, platform['width'], platform['height']))
                pygame.draw.rect(screen, WHITE, (screen_x, screen_y, platform['width'], platform['height']), 2)
        
        # Draw spikes
        for spike in self.spikes:
            screen_x = spike['x'] - camera.x
            screen_y = spike['y']
            if -TILE_SIZE <= screen_x <= SCREEN_WIDTH + TILE_SIZE:
                # Draw triangle spike
                points = [
                    (screen_x, screen_y + TILE_SIZE),
                    (screen_x + TILE_SIZE // 2, screen_y),
                    (screen_x + TILE_SIZE, screen_y + TILE_SIZE)
                ]
                pygame.draw.polygon(screen, RED, points)
                pygame.draw.polygon(screen, WHITE, points, 2)


class LevelEditor:
    def __init__(self, level):
        self.level = level
        self.selected_tool = "platform"  # platform, spike, erase
        self.camera_x = 0
        self.grid_size = TILE_SIZE
        self.snap_to_grid = True
        
    def handle_click(self, pos):
        x, y = pos
        world_x = x + self.camera_x
        
        if self.snap_to_grid:
            world_x = (world_x // self.grid_size) * self.grid_size
            y = (y // self.grid_size) * self.grid_size
        
        if self.selected_tool == "platform":
            self.level.add_platform(world_x, y, TILE_SIZE, TILE_SIZE)
        elif self.selected_tool == "spike":
            self.level.add_spike(world_x, y)
        elif self.selected_tool == "erase":
            # Remove objects at position
            self.level.platforms = [p for p in self.level.platforms 
                                   if not (p['x'] <= world_x < p['x'] + p['width'] and 
                                          p['y'] <= y < p['y'] + p['height'])]
            self.level.spikes = [s for s in self.level.spikes 
                                if not (s['x'] <= world_x < s['x'] + TILE_SIZE and 
                                       s['y'] <= y < s['y'] + TILE_SIZE)]
    
    def draw(self, screen):
        # Draw background grid
        for x in range(0, SCREEN_WIDTH, self.grid_size):
            pygame.draw.line(screen, DARK_GRAY, (x, 0), (x, SCREEN_HEIGHT))
        for y in range(0, SCREEN_HEIGHT, self.grid_size):
            pygame.draw.line(screen, DARK_GRAY, (0, y), (SCREEN_WIDTH, y))
        
        # Draw level objects
        camera = Camera()
        camera.x = self.camera_x
        self.level.draw(screen, camera)
        
        # Draw UI
        self.draw_ui(screen)
    
    def draw_ui(self, screen):
        # Tool selection panel
        ui_y = 10
        tools = ["platform", "spike", "erase"]
        colors = [GREEN, RED, BLACK]
        
        for i, tool in enumerate(tools):
            x = 10 + i * 120
            color = colors[i] if self.selected_tool == tool else GRAY
            pygame.draw.rect(screen, color, (x, ui_y, 110, 40))
            pygame.draw.rect(screen, WHITE, (x, ui_y, 110, 40), 2)
            
            font = pygame.font.Font(None, 28)
            text = font.render(tool.capitalize(), True, WHITE)
            screen.blit(text, (x + 10, ui_y + 10))
        
        # Instructions
        font = pygame.font.Font(None, 24)
        instructions = [
            "Click to place/erase",
            "Scroll to pan",
            "Press S to save",
            "Press E to exit"
        ]
        for i, instruction in enumerate(instructions):
            text = font.render(instruction, True, WHITE)
            screen.blit(text, (SCREEN_WIDTH - 200, 10 + i * 25))


class Button:
    def __init__(self, x, y, width, height, text, callback):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.callback = callback
        self.hovered = False
    
    def draw(self, screen):
        color = LIGHT_GRAY if self.hovered else GRAY
        pygame.draw.rect(screen, color, self.rect)
        pygame.draw.rect(screen, WHITE, self.rect, 2)
        
        font = pygame.font.Font(None, 36)
        text_surface = font.render(self.text, True, BLACK)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)
    
    def check_hover(self, pos):
        self.hovered = self.rect.collidepoint(pos)
    
    def handle_click(self, pos):
        if self.rect.collidepoint(pos):
            self.callback()
            return True
        return False


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Geometry Dash Clone")
        self.clock = pygame.time.Clock()
        self.state = STATE_MENU
        self.running = True
        
        # Game objects
        self.player = None
        self.camera = Camera()
        self.bot = None
        self.current_level = None
        self.bot_enabled = False
        self.deaths = 0
        
        # Editor
        self.editor = None
        
        # Buttons
        self.setup_menu_buttons()
        self.setup_game_buttons()
        
        # Create default level
        self.create_default_level()
        
        # Saved levels
        self.saved_levels = []
        self.load_saved_levels()
    
    def create_default_level(self):
        """Create a sample level"""
        level = Level("Default Level")
        
        # Add ground platforms
        for i in range(0, 20):
            level.add_platform(200 + i * TILE_SIZE * 2, SCREEN_HEIGHT - GROUND_HEIGHT, TILE_SIZE * 2, TILE_SIZE)
        
        # Add some floating platforms
        level.add_platform(400, SCREEN_HEIGHT - GROUND_HEIGHT - 100, 120, 20)
        level.add_platform(700, SCREEN_HEIGHT - GROUND_HEIGHT - 150, 120, 20)
        level.add_platform(1000, SCREEN_HEIGHT - GROUND_HEIGHT - 100, 120, 20)
        
        # Add spikes
        level.add_spike(500, SCREEN_HEIGHT - GROUND_HEIGHT - TILE_SIZE)
        level.add_spike(900, SCREEN_HEIGHT - GROUND_HEIGHT - TILE_SIZE)
        level.add_spike(1300, SCREEN_HEIGHT - GROUND_HEIGHT - TILE_SIZE)
        
        # Add more obstacles
        for i in range(5, 15):
            if i % 3 == 0:
                level.add_spike(200 + i * TILE_SIZE * 2, SCREEN_HEIGHT - GROUND_HEIGHT - TILE_SIZE)
        
        self.current_level = level
    
    def load_saved_levels(self):
        """Load all saved levels from directory"""
        import os
        self.saved_levels = []
        try:
            for filename in os.listdir('.'):
                if filename.endswith('.json'):
                    level = Level.load(filename)
                    if level:
                        self.saved_levels.append((filename, level))
        except:
            pass
    
    def setup_menu_buttons(self):
        self.play_button = Button(300, 200, 200, 50, "Play", lambda: self.start_game())
        self.editor_button = Button(300, 270, 200, 50, "Level Editor", lambda: self.start_editor())
        self.levels_button = Button(300, 340, 200, 50, "Saved Levels", lambda: self.show_levels())
        self.quit_button = Button(300, 410, 200, 50, "Quit", lambda: self.quit_game())
        self.menu_buttons = [self.play_button, self.editor_button, self.levels_button, self.quit_button]
    
    def setup_game_buttons(self):
        self.menu_from_game_button = Button(10, 10, 100, 40, "Menu", lambda: self.return_to_menu())
        self.bot_button = Button(120, 10, 100, 40, "Bot: OFF", lambda: self.toggle_bot())
        self.game_buttons = [self.menu_from_game_button, self.bot_button]
    
    def start_game(self):
        self.player = Player(self.current_level.player_start[0], self.current_level.player_start[1])
        self.camera = Camera()
        self.bot = Bot(self.player)
        self.bot_enabled = False
        self.deaths = 0
        self.state = STATE_GAME
    
    def start_editor(self):
        self.editor = LevelEditor(Level("New Level"))
        self.state = STATE_EDITOR
    
    def show_levels(self):
        self.load_saved_levels()
        self.state = STATE_LEVEL_SELECT
    
    def toggle_bot(self):
        self.bot_enabled = not self.bot_enabled
        self.bot_button.text = "Bot: ON" if self.bot_enabled else "Bot: OFF"
    
    def return_to_menu(self):
        self.state = STATE_MENU
    
    def quit_game(self):
        self.running = False
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    if self.state == STATE_MENU:
                        for button in self.menu_buttons:
                            button.handle_click(event.pos)
                    
                    elif self.state == STATE_GAME:
                        for button in self.game_buttons:
                            button.handle_click(event.pos)
                        # Jump on click during game
                        if self.player and not any(b.rect.collidepoint(event.pos) for b in self.game_buttons):
                            if not self.bot_enabled:
                                self.player.jump()
                    
                    elif self.state == STATE_EDITOR:
                        self.editor.handle_click(event.pos)
                
                elif event.button == 4:  # Scroll up
                    if self.state == STATE_EDITOR:
                        self.editor.camera_x -= 50
                elif event.button == 5:  # Scroll down
                    if self.state == STATE_EDITOR:
                        self.editor.camera_x += 50
            
            if event.type == pygame.MOUSEMOTION:
                if self.state == STATE_MENU:
                    for button in self.menu_buttons:
                        button.check_hover(event.pos)
                elif self.state == STATE_GAME:
                    for button in self.game_buttons:
                        button.check_hover(event.pos)
            
            if event.type == pygame.KEYDOWN:
                if self.state == STATE_EDITOR:
                    if event.key == pygame.K_s:
                        # Save level
                        filename = f"level_{random.randint(1000, 9999)}.json"
                        self.editor.level.save(filename)
                        print(f"Level saved as {filename}")
                    elif event.key == pygame.K_e:
                        # Exit editor
                        self.current_level = self.editor.level
                        self.return_to_menu()
                    elif event.key == pygame.K_1:
                        self.editor.selected_tool = "platform"
                    elif event.key == pygame.K_2:
                        self.editor.selected_tool = "spike"
                    elif event.key == pygame.K_3:
                        self.editor.selected_tool = "erase"
                    elif event.key == pygame.K_LEFT:
                        self.editor.camera_x -= 100
                    elif event.key == pygame.K_RIGHT:
                        self.editor.camera_x += 100
                
                elif self.state == STATE_GAME:
                    if event.key == pygame.K_SPACE:
                        if not self.bot_enabled and self.player:
                            self.player.jump()
                    elif event.key == pygame.K_r:
                        # Restart level
                        self.start_game()
    
    def update(self):
        if self.state == STATE_GAME:
            if self.player:
                if self.bot_enabled and self.bot:
                    self.bot.update(self.current_level.platforms, self.current_level.spikes)
                
                self.player.update(self.current_level.platforms, self.current_level.spikes)
                self.camera.update(self.player.x)
                
                # Check if player died
                if self.player.dead:
                    self.deaths += 1
                    self.player = Player(self.current_level.player_start[0], self.current_level.player_start[1])
                    self.camera = Camera()
                
                # Check win condition (reach end of level)
                if self.player.x > self.current_level.length:
                    print(f"Level Complete! Deaths: {self.deaths}")
                    self.return_to_menu()
            
            # Update bot button text
            self.bot_button.text = "Bot: ON" if self.bot_enabled else "Bot: OFF"
    
    def draw(self):
        self.screen.fill(BLACK)
        
        if self.state == STATE_MENU:
            self.draw_menu()
        elif self.state == STATE_GAME:
            self.draw_game()
        elif self.state == STATE_EDITOR:
            self.draw_editor()
        elif self.state == STATE_LEVEL_SELECT:
            self.draw_level_select()
        
        pygame.display.flip()
    
    def draw_menu(self):
        # Title
        font_large = pygame.font.Font(None, 72)
        title = font_large.render("GEOMETRY DASH CLONE", True, CYAN)
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 100))
        self.screen.blit(title, title_rect)
        
        # Subtitle
        font_medium = pygame.font.Font(None, 36)
        subtitle = font_medium.render("With Bot & Level Editor", True, LIGHT_GRAY)
        subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH // 2, 150))
        self.screen.blit(subtitle, subtitle_rect)
        
        # Buttons
        for button in self.menu_buttons:
            button.draw(self.screen)
    
    def draw_game(self):
        # Draw level
        self.current_level.draw(self.screen, self.camera)
        
        # Draw player
        if self.player:
            self.player.draw(self.screen)
        
        # Draw UI buttons
        for button in self.game_buttons:
            button.draw(self.screen)
        
        # Draw stats
        font = pygame.font.Font(None, 28)
        deaths_text = font.render(f"Deaths: {self.deaths}", True, WHITE)
        self.screen.blit(deaths_text, (SCREEN_WIDTH - 150, 10))
        
        progress = int((self.player.x / self.current_level.length) * 100) if self.player else 0
        progress_text = font.render(f"Progress: {progress}%", True, WHITE)
        self.screen.blit(progress_text, (SCREEN_WIDTH - 150, 40))
        
        if self.bot_enabled:
            bot_text = font.render("BOT ACTIVE", True, GREEN)
            self.screen.blit(bot_text, (SCREEN_WIDTH // 2 - 60, 50))
    
    def draw_editor(self):
        self.editor.draw(self.screen)
    
    def draw_level_select(self):
        # Title
        font_large = pygame.font.Font(None, 48)
        title = font_large.render("Select Level", True, WHITE)
        self.screen.blit(title, (SCREEN_WIDTH // 2 - 100, 50))
        
        # Back button
        back_button = Button(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT - 80, 200, 50, "Back", 
                            lambda: self.return_to_menu())
        back_button.draw(self.screen)
        
        # List saved levels
        font = pygame.font.Font(None, 32)
        y = 150
        for filename, level in self.saved_levels[:10]:  # Show max 10 levels
            level_text = font.render(f"{level.name} ({filename})", True, LIGHT_GRAY)
            self.screen.blit(level_text, (100, y))
            
            # Load button
            load_btn = Button(500, y - 10, 150, 40, "Load", 
                             lambda l=level: self.load_selected_level(l))
            load_btn.draw(self.screen)
            
            y += 50
        
        if not self.saved_levels:
            no_levels = font.render("No saved levels found", True, GRAY)
            self.screen.blit(no_levels, (SCREEN_WIDTH // 2 - 120, 250))
    
    def load_selected_level(self, level):
        self.current_level = level
        self.state = STATE_MENU
    
    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()


def main():
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
