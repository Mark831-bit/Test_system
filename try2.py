import tkinter as tk
from tkinter import messagebox
import threading
import time
from PIL import Image, ImageTk
import os

try:
    import pygame
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    print("pygame не установлен — музыка отключена. Установите: pip install pygame")

class LockedWindow:
    
    def __init__(self, lock_seconds=10, required_action="открыть", gif_path=None, music_path=None):
        self.lock_seconds = lock_seconds
        self.required_action = required_action
        self.can_close = False
        self.time_left = lock_seconds
        self.gif_frames = []  # для хранения кадров гифки
        self.current_frame = 0
        self.gif_label = None

        # Создаем главное окно
        self.root = tk.Tk()
        self.root.title("U ARE AN IDIOT")
        self.root.attributes("-fullscreen", True)
        self.root.configure(bg='black')

        # Размеры экрана (нужны, чтобы растянуть гифку)
        self.screen_width = self.root.winfo_screenwidth()
        self.screen_height = self.root.winfo_screenheight()

        # Запускаем музыку если указана
        if music_path and os.path.exists(music_path) and PYGAME_AVAILABLE:
            self.play_music(music_path)

        # Загружаем GIF если указан
        if gif_path and os.path.exists(gif_path):
            self.load_gif(gif_path)
        
        # Запрещаем закрытие через крестик
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Создаем интерфейс
        self.create_widgets()
        
        # Запускаем анимацию если есть гифка
        if self.gif_frames:
            self.animate_gif()
        
        # Запускаем таймер
        self.timer_thread = threading.Thread(target=self.timer_countdown, daemon=True)
        self.timer_thread.start()

    
    def load_gif(self, gif_path):
        """Загрузка GIF анимации"""
        try:
            gif = Image.open(gif_path)

            # Извлекаем все кадры и ресайзим под размер экрана
            while True:
                try:
                    resized = gif.copy().resize(
                        (self.screen_width, self.screen_height),
                        Image.Resampling.LANCZOS
                    )
                    frame = ImageTk.PhotoImage(resized)
                    self.gif_frames.append(frame)
                    gif.seek(len(self.gif_frames))  # Переход к следующему кадру
                except EOFError:
                    break
            print(f"Загружено {len(self.gif_frames)} кадров GIF")
        except Exception as e:
            print(f"Ошибка загрузки GIF: {e}")

    def play_music(self, music_path):
        """Воспроизведение музыки в цикле"""
        try:
            pygame.mixer.music.load(music_path)
            pygame.mixer.music.play(-1)  # -1 = бесконечный цикл
        except Exception as e:
            print(f"Ошибка воспроизведения музыки: {e}")
    
    def animate_gif(self):
        """Анимация GIF"""
        if self.gif_frames and self.gif_label:
            # Обновляем кадр
            self.gif_label.config(image=self.gif_frames[self.current_frame])
            self.current_frame = (self.current_frame + 1) % len(self.gif_frames)
            # Запускаем следующий кадр через 100 мс
            self.root.after(100, self.animate_gif)
    
    def create_widgets(self):
        """Создание всех виджетов интерфейса"""
        # GIF как фон на весь экран
        if self.gif_frames:
            self.gif_label = tk.Label(self.root, bg='black')
            self.gif_label.place(x=0, y=0, relwidth=1, relheight=1)

        # Таймер — сверху по центру, поверх гифки
        self.timer_label = tk.Label(self.root, bg='black', fg='white',
                                    font=('Arial', 24))
        self.timer_label.place(relx=0.5, rely=0.05, anchor='n')

        # Статус — снизу по центру, поверх гифки
        self.status_label = tk.Label(self.root, bg='black', fg='white',
                                     font=('Arial', 18))
        self.status_label.place(relx=0.5, rely=0.95, anchor='s')
    
    def timer_countdown(self):
        """Обратный отсчет"""
        for i in range(self.lock_seconds, 0, -1):
            if self.can_close:
                return
            self.time_left = i
            time.sleep(1)
        
        self.can_close = True
        self.root.after(0, self.time_expired)

    def time_expired(self):
        """Время вышло"""
        self.status_label.config(text="Tens sorte", fg="green")
        self.timer_label.config(text="Время вышло! Окно можно закрыть.", fg="green")

    def on_closing(self):
        """Закрытие окна"""
        if self.can_close:
            self.root.destroy()
        else:
            messagebox.showwarning("Доступ запрещен", 
                                 f"Окно заблокировано! Осталось {self.time_left} секунд "
                                 f"или введите '{self.required_action}' для разблокировки!")
    
    def run(self):
        """Запуск"""
        self.root.mainloop()

if __name__ == "__main__":
    base_dir = os.path.dirname(__file__)

    # lock_seconds — время блокировки в секундах. Жёсткого максимума нет.
    # Примеры: 10 = 10 секунд, 60 = 1 минута, 3600 = 1 час, 86400 = сутки
    app = LockedWindow(
        lock_seconds=259200,
        required_action="открыть",
        gif_path=os.path.join(base_dir, "gif.gif"),
        music_path=os.path.join(base_dir, "music.mp3"),  # положите music.mp3 рядом со скриптом
    )
    app.run()