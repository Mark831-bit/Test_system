import pygame
import threading
import time
from PIL import Image
import os
import sys

pygame.init()
pygame.mixer.init()


class LockedWindow:

    def __init__(self, lock_seconds=10, required_action="открыть", gif_path=None, music_path=None):
        self.lock_seconds = lock_seconds
        self.required_action = required_action
        self.can_close = False
        self.time_left = lock_seconds
        self.gif_frames = []
        self.current_frame = 0
        self.last_frame_time = 0
        self.frame_delay = 100  # мс между кадрами

        self.show_warning = False
        self.warning_shown_at = 0
        self.warning_duration = 3000  # мс

        # Полноэкранное окно
        info = pygame.display.Info()
        self.screen_width = info.current_w
        self.screen_height = info.current_h
        self.screen = pygame.display.set_mode(
            (self.screen_width, self.screen_height),
            pygame.FULLSCREEN | pygame.NOFRAME
        )
        pygame.display.set_caption("U ARE AN IDIOT")

        # Шрифты
        self.timer_font = pygame.font.SysFont('Arial', 24)
        self.status_font = pygame.font.SysFont('Arial', 18)
        self.warning_font = pygame.font.SysFont('Arial', 22, bold=True)

        # Музыка
        if music_path and os.path.exists(music_path):
            self.play_music(music_path)

        # GIF
        if gif_path and os.path.exists(gif_path):
            self.load_gif(gif_path)

        # Таймер в отдельном потоке
        self.timer_thread = threading.Thread(target=self.timer_countdown, daemon=True)
        self.timer_thread.start()

    def load_gif(self, gif_path):
        """Загрузка всех кадров GIF и конвертация в pygame.Surface"""
        try:
            gif = Image.open(gif_path)
            while True:
                try:
                    frame = gif.copy().convert("RGBA").resize(
                        (self.screen_width, self.screen_height),
                        Image.Resampling.LANCZOS
                    )
                    data = frame.tobytes()
                    surface = pygame.image.fromstring(data, frame.size, frame.mode)
                    self.gif_frames.append(surface)
                    gif.seek(len(self.gif_frames))
                except EOFError:
                    break
            print(f"Загружено {len(self.gif_frames)} кадров GIF")
        except Exception as e:
            print(f"Ошибка загрузки GIF: {e}")

    def play_music(self, music_path):
        """Воспроизведение музыки в цикле"""
        try:
            pygame.mixer.music.load(music_path)
            pygame.mixer.music.play(-1)
        except Exception as e:
            print(f"Ошибка воспроизведения музыки: {e}")

    def timer_countdown(self):
        """Обратный отсчёт"""
        for i in range(self.lock_seconds, 0, -1):
            if self.can_close:
                return
            self.time_left = i
            time.sleep(1)
        self.can_close = True

    def draw_text(self, text, font, color, rel_x, rel_y, anchor='center'):
        """Отрисовка текста по относительным координатам"""
        surf = font.render(text, True, color)
        rect = surf.get_rect()
        x = int(rel_x * self.screen_width)
        y = int(rel_y * self.screen_height)
        if anchor == 'n':
            rect.midtop = (x, y)
        elif anchor == 's':
            rect.midbottom = (x, y)
        else:
            rect.center = (x, y)
        self.screen.blit(surf, rect)

    def trigger_warning(self):
        """Показать предупреждение при попытке закрыть"""
        self.show_warning = True
        self.warning_shown_at = pygame.time.get_ticks()

    def run(self):
        clock = pygame.time.Clock()
        running = True

        while running:
            now = pygame.time.get_ticks()

            # Обработка событий
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    if self.can_close:
                        running = False
                    else:
                        self.trigger_warning()
                elif event.type == pygame.KEYDOWN:
                    # ESC закрывает только когда таймер вышел
                    if event.key == pygame.K_ESCAPE:
                        if self.can_close:
                            running = False
                        else:
                            self.trigger_warning()

            # Анимация GIF
            if self.gif_frames and now - self.last_frame_time >= self.frame_delay:
                self.current_frame = (self.current_frame + 1) % len(self.gif_frames)
                self.last_frame_time = now

            # Отрисовка
            self.screen.fill((0, 0, 0))

            if self.gif_frames:
                self.screen.blit(self.gif_frames[self.current_frame], (0, 0))

            # Таймер сверху
            if self.can_close:
                self.draw_text("Время вышло! Окно можно закрыть (ESC).",
                               self.timer_font, (0, 255, 0), 0.5, 0.05, 'n')
                self.draw_text("Tens sorte",
                               self.status_font, (0, 255, 0), 0.5, 0.95, 's')
            else:
                self.draw_text(f"Осталось: {self.time_left} сек",
                               self.timer_font, (255, 255, 255), 0.5, 0.05, 'n')

            # Всплывающее предупреждение
            if self.show_warning:
                if now - self.warning_shown_at < self.warning_duration:
                    msg = (f"Доступ запрещён! Осталось {self.time_left} сек "
                           f"или введите '{self.required_action}' для разблокировки!")
                    overlay = pygame.Surface((self.screen_width, 90), pygame.SRCALPHA)
                    overlay.fill((0, 0, 0, 220))
                    self.screen.blit(overlay, (0, self.screen_height // 2 - 45))
                    self.draw_text(msg, self.warning_font, (255, 200, 0), 0.5, 0.5)
                else:
                    self.show_warning = False

            pygame.display.flip()
            clock.tick(60)

        pygame.mixer.music.stop()
        pygame.quit()


if __name__ == "__main__":
    base_dir = os.path.dirname(__file__)

    # lock_seconds — время блокировки в секундах. Жёсткого максимума нет.
    # Примеры: 10 = 10 секунд, 60 = 1 минута, 3600 = 1 час, 86400 = сутки
    app = LockedWindow(
        lock_seconds=259200,
        required_action="открыть",
        gif_path=os.path.join(base_dir, "gif.gif"),
        music_path=os.path.join(base_dir, "music.mp3"),
    )
    app.run()
