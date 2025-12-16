import pygame
import sys
import random
import math

# --- КОНФИГУРАЦИЯ ---
SCREEN_WIDTH = 640
SCREEN_HEIGHT = 480
FPS = 60

# ЦВЕТА
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 255, 255)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
GRAY = (100, 100, 100)
UI_GRAY = (20, 20, 20)

# --- ЗАГРУЗКА РЕСУРСОВ ---
def load_image(name, size=None, fallback_color=WHITE):
    try:
        image = pygame.image.load(name)
        image = image.convert_alpha()
        if size:
            image = pygame.transform.scale(image, size)
        return image
    except FileNotFoundError:
        if "skeleton" in name: fallback_color = WHITE 
        if "papyrus" in name: fallback_color = ORANGE
        if size is None: size = (32, 32)
        surf = pygame.Surface(size)
        surf.fill(fallback_color)
        return surf

# --- КЛАССЫ ---

class Player(pygame.sprite.Sprite):
    def __init__(self, sprite_img):
        super().__init__()
        self.original_image = sprite_img
        self.image = self.original_image
        self.rect = self.image.get_rect()
        self.speed = 4
        self.hp = 20
        self.max_hp = 20
        self.invulnerable_frames = 0
        
    def move(self, keys, bounds):
        dx, dy = 0, 0
        if keys[pygame.K_LEFT]: dx = -self.speed
        if keys[pygame.K_RIGHT]: dx = self.speed
        if keys[pygame.K_UP]: dy = -self.speed
        if keys[pygame.K_DOWN]: dy = self.speed
        self.rect.x += dx
        self.rect.y += dy
        self.rect.clamp_ip(bounds)

    def take_damage(self, amount):
        if self.invulnerable_frames == 0:
            self.hp -= amount
            self.invulnerable_frames = 60 
            if self.hp < 0: self.hp = 0
            return True
        return False

    def update(self):
        if self.invulnerable_frames > 0:
            self.invulnerable_frames -= 1
            if self.invulnerable_frames % 10 < 5:
                self.image = pygame.Surface((0,0)) 
            else:
                self.image = self.original_image
        else:
            self.image = self.original_image

class Bullet(pygame.sprite.Sprite):
    def __init__(self, img, x, y, angle, speed, type="normal"):
        super().__init__()
        self.image = img
        self.rect = self.image.get_rect(center=(x, y))
        self.type = type
        self.speed = speed
        self.angle = angle
        self.timer = 0
        self.dx = math.cos(math.radians(angle)) * speed
        self.dy = math.sin(math.radians(angle)) * speed

    def update(self):
        if self.type == "sine":
            self.timer += 0.2
            offset = math.sin(self.timer) * 3
            ortho_angle = self.angle + 90
            ox = math.cos(math.radians(ortho_angle)) * offset
            oy = math.sin(math.radians(ortho_angle)) * offset
            self.rect.x += self.dx + ox
            self.rect.y += self.dy + oy
        elif self.type == "gravity":
            self.rect.y += self.speed
        else:
            self.rect.x += self.dx
            self.rect.y += self.dy
        
        if not pygame.Rect(-100,-100, SCREEN_WIDTH+200, SCREEN_HEIGHT+200).colliderect(self.rect):
            self.kill()

class Beam(pygame.sprite.Sprite):
    def __init__(self, rect_area, orientation='vertical', warning_time=60):
        super().__init__()
        self.orientation = orientation
        self.rect = rect_area
        self.warning_time = warning_time
        self.active_time = 40
        self.timer = 0
        self.is_dangerous = False
        self.image = pygame.Surface((rect_area.width, rect_area.height), pygame.SRCALPHA)
        self.update_graphics()

    def update_graphics(self):
        self.image.fill((0,0,0,0))
        if self.timer < self.warning_time:
            pygame.draw.rect(self.image, (255, 0, 0, 50), (0, 0, self.rect.width, self.rect.height))
            if self.orientation == 'vertical':
                center = self.rect.width // 2
                pygame.draw.line(self.image, RED, (center, 0), (center, self.rect.height), 2)
            else:
                center = self.rect.height // 2
                pygame.draw.line(self.image, RED, (0, center), (self.rect.width, center), 2)
        else:
            self.is_dangerous = True
            pygame.draw.rect(self.image, WHITE, (0, 0, self.rect.width, self.rect.height))
            pygame.draw.rect(self.image, BLUE, (5, 5, self.rect.width-10, self.rect.height-10))

    def update(self):
        self.timer += 1
        if self.timer == self.warning_time:
            self.update_graphics()
        if self.timer > self.warning_time + self.active_time:
            self.kill()

class Boss(pygame.sprite.Sprite):
    def __init__(self, img):
        super().__init__()
        self.image = img
        self.original_image = img
        self.rect = self.image.get_rect(center=(SCREEN_WIDTH // 2, 130))
        self.hp = 300  
        self.max_hp = 300
        self.shaking = 0
        self.phase = 1
        self.is_hurt = False

    def set_hurt(self, hurt):
        self.is_hurt = hurt
        if hurt:
            # Делаем спрайт темнее/краснее
            hurt_surf = self.original_image.copy()
            hurt_surf.fill((100, 50, 50, 100), special_flags=pygame.BLEND_RGBA_MULT)
            self.image = hurt_surf
        else:
            self.image = self.original_image

    def update(self):
        if self.shaking > 0:
            offset_x = random.randint(-5, 5)
            self.rect.centerx = (SCREEN_WIDTH // 2) + offset_x
            self.shaking -= 1
        else:
            self.rect.centerx = SCREEN_WIDTH // 2

class Papyrus(pygame.sprite.Sprite):
    def __init__(self, img):
        super().__init__()
        self.image = img
        # Стартуем за экраном справа
        self.rect = self.image.get_rect(center=(SCREEN_WIDTH + 100, 130))
        self.target_x = 450 # Куда он должен приехать

    def update(self):
        # Анимация выезда
        if self.rect.centerx > self.target_x:
            self.rect.centerx -= 3

class SoulShard:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = random.uniform(-4, 4)
        self.vy = random.uniform(-6, -2)
        self.size = random.randint(4, 7)
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.3

# --- ОСНОВНАЯ ИГРА ---

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Undertale Engine v7.4 Genocide Cutscene")
        self.clock = pygame.time.Clock()
        
        self.font = pygame.font.Font(None, 32) 
        self.dialogue_font = pygame.font.Font(None, 32)
        self.dmg_font = pygame.font.Font(None, 50) 

        # Ресурсы
        self.img_heart = load_image('heart.png', (20, 20), RED)
        self.img_boss = load_image('boss.png', (140, 160), WHITE)
        self.img_papyrus = load_image('papyrus.png', (120, 170), ORANGE) # Папирус!
        self.img_skeleton = load_image('skeleton.png', (120, 140), BLACK)
        self.img_bullet = load_image('bullet.png', (12, 12), WHITE)
        self.img_bg = load_image('bg.png', (SCREEN_WIDTH, SCREEN_HEIGHT), BLACK)
        
        self.player = Player(self.img_heart)
        self.boss = Boss(self.img_boss)
        self.papyrus = Papyrus(self.img_papyrus)
        self.papyrus_visible = False
        
        self.bullets = pygame.sprite.Group()
        self.beams = pygame.sprite.Group()
        
        self.state = 'MENU' 
        self.menu_options = ['FIGHT', 'ACT', 'ITEM', 'MERCY']
        self.current_selection = 0
        self.act_options = ['Check', 'Talk', 'Joke', 'Flirt']
        self.act_selection = 0
        self.mercy_stage = 0 
        self.inventory = [{'name': 'Pie', 'heal': 20}, {'name': 'Tea', 'heal': 10}, {'name': 'Ketchup', 'heal': 50}]
        self.item_selection = 0
        
        self.box_rect = pygame.Rect(50, 250, 540, 140)
        self.target_box = self.box_rect.copy()
        
        self.attack_bar_pos = 0
        self.attack_damage_display = 0
        self.slash_timer = 0
        
        # СИСТЕМА ДИАЛОГОВ 2.0 (Спикер + Текст)
        # Формат очереди: [('sans', 'текст'), ('box', 'текст'), ('papyrus', 'текст')]
        self.dialogue_queue = []
        self.current_speaker = None 
        self.full_dialogue_text = ""
        self.current_dialogue_text = ""
        self.char_index = 0
        self.text_timer = 0
        self.dialogue_speed = 2
        
        self.attack_timer = 0
        self.turn_duration = 0
        self.current_pattern = 0
        self.difficulty_mult = 1.0
        
        self.shake_offset = [0, 0]
        self.shake_timer = 0
        self.shards = []
        
        self.show_skeleton_ending = False 
        self.cutscene_phase = 0 # 0: нет, 1: смерть санса, 2: выход папируса, 3: диалог папируса, 4: конец

    def start_shake(self, intensity=5, duration=10):
        self.shake_timer = duration

    def update_shake(self):
        if self.shake_timer > 0:
            self.shake_offset[0] = random.randint(-3, 3)
            self.shake_offset[1] = random.randint(-3, 3)
            self.shake_timer -= 1
        else:
            self.shake_offset = [0, 0]

    def draw_text(self, text, x, y, font=None, color=WHITE, center=False):
        if font is None: font = self.font
        surf = font.render(str(text), False, color) 
        rect = surf.get_rect()
        if center: rect.center = (x + self.shake_offset[0], y + self.shake_offset[1])
        else: rect.topleft = (x + self.shake_offset[0], y + self.shake_offset[1])
        self.screen.blit(surf, rect)

    def draw_ui(self):
        self.draw_text("PLAYER   LV 19", 30, 410) # LV 19 для геноцида
        pygame.draw.rect(self.screen, RED, (250, 415, 30, 20))
        hp_w = (self.player.hp / self.player.max_hp) * 30
        pygame.draw.rect(self.screen, YELLOW, (250, 415, hp_w, 20))
        self.draw_text(f"{int(self.player.hp)} / {int(self.player.max_hp)}", 300, 410)

        btn_y = 445
        coords = [32, 185, 337, 490]
        for i, txt in enumerate(self.menu_options):
            if i == 0: color = ORANGE 
            elif i == 1: color = BLUE 
            elif i == 2: color = GREEN 
            else: color = YELLOW 
            
            is_active = (i == self.current_selection and self.state == 'MENU')
            border_color = color if is_active else WHITE
            
            pygame.draw.rect(self.screen, border_color, (coords[i], btn_y, 110, 32), 2)
            self.draw_text(txt, coords[i] + 25, btn_y + 6, color=border_color)
            if is_active:
                self.screen.blit(self.img_heart, (coords[i] + 6, btn_y + 8))

    def draw_health_bar_boss(self):
        if self.boss.hp > 0 and not self.show_skeleton_ending:
            bar_w = 400
            bar_h = 20
            x = (SCREEN_WIDTH - bar_w) // 2 + self.shake_offset[0]
            y = self.boss.rect.top - 30 + self.shake_offset[1]
            pygame.draw.rect(self.screen, UI_GRAY, (x, y, bar_w, bar_h))
            pygame.draw.rect(self.screen, RED, (x, y, bar_w, bar_h))
            hp_percent = self.boss.hp / self.boss.max_hp
            if hp_percent < 0: hp_percent = 0
            pygame.draw.rect(self.screen, GREEN, (x, y, bar_w * hp_percent, bar_h))
            
            if self.state == 'SLASHING':
                self.draw_text(str(self.attack_damage_display), self.boss.rect.centerx, self.boss.rect.centery - 50, self.dmg_font, RED, True)

    def draw_dialogue_ui(self):
        # Рисуем либо облачко, либо текст в коробке
        if self.current_speaker == 'box':
            # Текст в коробке (как в оригинале)
            text_x = self.box_rect.left + 20
            text_y = self.box_rect.top + 20
            
            words = self.current_dialogue_text.split(' ')
            lines = []
            current_line = ""
            for word in words:
                if self.font.size(current_line + word)[0] < self.box_rect.width - 40:
                    current_line += word + " "
                else:
                    lines.append(current_line)
                    current_line = word + " "
            lines.append(current_line)
            
            for i, line in enumerate(lines):
                 self.draw_text("* " + line if i==0 else "  " + line, text_x, text_y + i*30)

        elif self.current_speaker in ['sans', 'papyrus']:
            bubble_w, bubble_h = 220, 100
            
            if self.current_speaker == 'sans':
                bx, by = self.boss.rect.right - 20, self.boss.rect.top - 20
                tail_points = [(bx, by + 50), (bx - 20, by + 70), (bx + 20, by + 60)]
            elif self.current_speaker == 'papyrus':
                bx, by = self.papyrus.rect.left - 200, self.papyrus.rect.top
                tail_points = [(bx + 200, by + 50), (bx + 230, by + 70), (bx + 180, by + 60)]
                
            rect = pygame.Rect(bx, by, bubble_w, bubble_h)
            pygame.draw.rect(self.screen, WHITE, rect, border_radius=15)
            pygame.draw.polygon(self.screen, WHITE, tail_points)
            
            # Рендер текста внутри облачка
            words = self.current_dialogue_text.split(' ')
            lines = []
            current_line = ""
            for word in words:
                if self.dialogue_font.size(current_line + word)[0] < bubble_w - 20:
                    current_line += word + " "
                else:
                    lines.append(current_line)
                    current_line = word + " "
            lines.append(current_line)
            
            y_offset = rect.top + 15
            for line in lines:
                text_surf = self.dialogue_font.render(line, False, BLACK)
                self.screen.blit(text_surf, (rect.left + 15, y_offset))
                y_offset += 25

    def add_dialogue(self, speaker, text_list):
        """Добавляет диалог. speaker: 'sans', 'papyrus', 'box'"""
        if isinstance(text_list, str):
            text_list = [text_list]
        for line in text_list:
            self.dialogue_queue.append((speaker, line))
        
        if self.state != 'DIALOGUE':
            self.advance_dialogue()

    def advance_dialogue(self):
        if self.dialogue_queue:
            self.state = 'DIALOGUE'
            speaker, text = self.dialogue_queue.pop(0)
            self.current_speaker = speaker
            self.full_dialogue_text = text
            self.current_dialogue_text = ""
            self.char_index = 0
            self.text_timer = 0
        else:
            # Диалог кончился - смотрим на фазу кат-сцены
            if self.cutscene_phase == 1:
                # Смерть Санса -> выход Папируса
                self.cutscene_phase = 2
                self.papyrus_visible = True
                self.state = 'CUTSCENE_MOVE_PAPYRUS'
            elif self.cutscene_phase == 3:
                # Папирус поговорил -> Конец
                self.cutscene_phase = 4
                self.state = 'WIN_GENOCIDE'
            elif self.show_skeleton_ending:
                self.state = 'FINAL_SCREEN_PACIFIST'
            else:
                # Обычный бой
                self.state = 'ENEMY_TURN'
                self.target_box = pygame.Rect(0, 0, 180, 180)
                self.player.rect.center = self.target_box.center 
                self.attack_timer = 0
                self.turn_duration = 400
                self.current_pattern = random.randint(0, 4)

    def type_dialogue(self):
        self.text_timer += 1
        if self.text_timer >= self.dialogue_speed:
            self.text_timer = 0
            if self.char_index < len(self.full_dialogue_text):
                self.current_dialogue_text += self.full_dialogue_text[self.char_index]
                self.char_index += 1

    # --- ПАТТЕРНЫ (сокращены для экономии места, логика та же) ---
    def spawn_pattern_spiral(self):
        if self.attack_timer % 10 == 0:
            angle = (self.attack_timer * 8) % 360
            self.bullets.add(Bullet(self.img_bullet, self.box_rect.centerx, self.box_rect.centery - 100, angle + 90, 4))
    def spawn_pattern_sine(self):
        if self.attack_timer % 15 == 0:
            self.bullets.add(Bullet(self.img_bullet, self.box_rect.left-20, random.randint(self.box_rect.top, self.box_rect.bottom), 0, 5, "sine"))
    def spawn_pattern_rain(self):
        if self.attack_timer % 8 == 0:
            self.bullets.add(Bullet(self.img_bullet, random.randint(self.box_rect.left, self.box_rect.right), self.box_rect.top-50, 90, 6, "gravity"))

    def run(self):
        running = True
        while running:
            self.update_shake()
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                if event.type == pygame.KEYDOWN:
                    # МЕНЮ
                    if self.state == 'MENU':
                        if event.key == pygame.K_LEFT: self.current_selection = (self.current_selection - 1) % 4
                        if event.key == pygame.K_RIGHT: self.current_selection = (self.current_selection + 1) % 4
                        if event.key == pygame.K_z or event.key == pygame.K_RETURN:
                            if self.current_selection == 0: # FIGHT
                                self.state = 'AIMING'
                                self.attack_bar_pos = 0
                            elif self.current_selection == 1: # ACT
                                self.state = 'MENU_ACT'
                                self.act_selection = 0
                            elif self.current_selection == 2: # ITEM
                                self.state = 'MENU_ITEM'
                                self.item_selection = 0
                            elif self.current_selection == 3: # MERCY
                                if self.mercy_stage == 3 or self.boss.hp < 50:
                                    self.show_skeleton_ending = True
                                    self.add_dialogue('sans', ["Хех...", "Красиво разошлись.", "Мир."])
                                else:
                                    self.add_dialogue('sans', "Не надейся.")

                    # ACT
                    elif self.state == 'MENU_ACT':
                        if event.key == pygame.K_x: self.state = 'MENU' 
                        if event.key == pygame.K_z or event.key == pygame.K_RETURN:
                            act = self.act_options[self.act_selection]
                            if act == 'Check': self.add_dialogue('box', "САНС 1 АТК 1 ЗАЩ. Любит кетчуп.")
                            elif act == 'Talk': self.add_dialogue('sans', ["Чего тебе?", "Мы тут деремся вообще-то."])
                            elif act == 'Joke': self.add_dialogue('sans', "Хех. Смешно.")
                            elif act == 'Flirt': self.add_dialogue('sans', "У меня нет времени на свидания.")

                    # ITEM
                    elif self.state == 'MENU_ITEM':
                        if event.key == pygame.K_x: self.state = 'MENU'
                        if self.inventory and (event.key == pygame.K_z or event.key == pygame.K_RETURN):
                            item = self.inventory.pop(self.item_selection)
                            self.player.hp = min(self.player.hp + item['heal'], self.player.max_hp)
                            self.add_dialogue('box', f"Ты съел {item['name']}. HP восполнено.")
                            self.item_selection = 0

                    # АТАКА
                    elif self.state == 'AIMING':
                        if event.key == pygame.K_z or event.key == pygame.K_RETURN:
                            damage = 200 # Убивает быстро для теста
                            self.boss.hp -= damage
                            self.boss.shaking = 10
                            self.attack_damage_display = damage
                            self.state = 'SLASHING'
                            self.slash_timer = pygame.time.get_ticks()
                            self.start_shake(15, 15) 
                    
                    # ДИАЛОГ (Пропуск)
                    elif self.state == 'DIALOGUE':
                        if event.key == pygame.K_z or event.key == pygame.K_RETURN:
                            if self.char_index < len(self.full_dialogue_text):
                                self.current_dialogue_text = self.full_dialogue_text
                                self.char_index = len(self.full_dialogue_text)
                            else:
                                self.advance_dialogue()

                    # РЕСТАРТ
                    elif self.state in ['WIN_GENOCIDE', 'FINAL_SCREEN_PACIFIST', 'GAME_OVER']:
                        if event.key == pygame.K_r: self.__init__()

            # ЛОГИКА
            self.box_rect.width += (self.target_box.width - self.box_rect.width) * 0.2
            self.box_rect.height += (self.target_box.height - self.box_rect.height) * 0.2
            self.box_rect.center = (SCREEN_WIDTH // 2, 320)

            if self.state == 'AIMING':
                self.attack_bar_pos += 8
                if self.attack_bar_pos > self.box_rect.width - 80:
                     self.add_dialogue('box', "ПРОМАХ!")

            elif self.state == 'SLASHING':
                if pygame.time.get_ticks() - self.slash_timer > 1000:
                    if self.boss.hp <= 0:
                        # --- ЗАПУСК ГЕНОЦИД КАТ-СЦЕНЫ ---
                        self.boss.hp = 0
                        self.cutscene_phase = 1 # Начало сцены
                        self.boss.set_hurt(True) # Санс ранен
                        
                        dying_words = [
                            "Знаешь, бро...",
                            "Я думал, мы друзья.",
                            "А ты просто...",
                            "Хе-хе.",
                            "Больно..."
                        ]
                        self.add_dialogue('sans', dying_words)
                    else:
                        self.add_dialogue('sans', "Что, думал я буду просто стоять?")

            elif self.state == 'CUTSCENE_MOVE_PAPYRUS':
                # Двигаем папируса
                self.papyrus.update()
                if self.papyrus.rect.centerx <= self.papyrus.target_x:
                    # Приехал
                    self.cutscene_phase = 3
                    self.add_dialogue('papyrus', ["О НЕТ, БРАТ!", "ЧТО С ТОБОЙ?!", "ЧЕЛОВЕК... ЗА ЧТО?!"])

            elif self.state == 'DIALOGUE':
                self.type_dialogue()

            elif self.state == 'ENEMY_TURN':
                self.player.move(pygame.key.get_pressed(), self.box_rect)
                self.player.update()
                self.attack_timer += 1
                self.spawn_pattern_spiral() 
                self.bullets.update()
                if pygame.sprite.spritecollide(self.player, self.bullets, False): 
                     self.player.take_damage(3)
                if self.player.hp <= 0: self.state = 'GAME_OVER'
                if self.attack_timer > self.turn_duration: 
                    self.state = 'MENU'
                    self.bullets.empty()
                    self.target_box = pygame.Rect(0,0,540,140)

            # --- ОТРИСОВКА ---
            self.screen.fill(BLACK)
            self.screen.blit(self.img_bg, (0,0))
            
            # Рисуем боссов
            if self.boss.hp > 0 or self.cutscene_phase > 0:
                self.screen.blit(self.boss.image, self.boss.rect)
            
            if self.papyrus_visible:
                self.screen.blit(self.papyrus.image, self.papyrus.rect)

            # Рисуем коробку
            if self.state not in ['WIN_GENOCIDE', 'FINAL_SCREEN_PACIFIST', 'GAME_OVER']:
                box_draw = self.box_rect.move(self.shake_offset[0], self.shake_offset[1])
                pygame.draw.rect(self.screen, WHITE, box_draw, 4)
                
                # Внутри коробки
                if self.state == 'ENEMY_TURN':
                     self.screen.set_clip(box_draw)
                     for b in self.bullets: self.screen.blit(b.image, b.rect)
                     self.screen.blit(self.player.image, self.player.rect)
                     self.screen.set_clip(None)
                     self.draw_ui()
                elif self.state == 'AIMING' or self.state == 'SLASHING':
                    # (код прицела опущен для краткости, он есть в предыдущих версиях)
                    pygame.draw.rect(self.screen, WHITE, (box_draw.left+40+self.attack_bar_pos, box_draw.top+10, 10, 100))
                    if self.state == 'SLASHING':
                         pygame.draw.line(self.screen, RED, self.boss.rect.topleft, self.boss.rect.bottomright, 5)

                elif self.state == 'MENU':
                     self.draw_text("* Санс ждет.", box_draw.left+20, box_draw.top+20)
                     self.draw_ui()
                
                # ДИАЛОГИ (САМОЕ ВАЖНОЕ)
                if self.state == 'DIALOGUE':
                    self.draw_dialogue_ui()
                    
            # Экраны конца
            if self.state == 'WIN_GENOCIDE':
                 self.draw_text("THE END", 320, 240, color=RED, center=True)
            elif self.state == 'GAME_OVER':
                 self.draw_text("GAME OVER", 320, 240, color=RED, center=True)

            pygame.display.flip()
            self.clock.tick(FPS)

if __name__ == "__main__":
    Game().run()