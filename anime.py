import tkinter as tk
from tkinter import ttk
import time
import random
from datetime import datetime, timedelta
import threading
import configparser
import os
import sys
from io import StringIO

# Спробуємо імпортувати pyautogui з обробкою помилок
try:
    import pyautogui
    # Налаштування безпеки для pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.1
    PYAUTOGUI_AVAILABLE = True
except Exception as e:
    print(f"⚠️ Попередження: pyautogui недоступний: {e}")
    PYAUTOGUI_AVAILABLE = False

try:
    import pyperclip
    PYPERCLIP_AVAILABLE = True
except Exception as e:
    print(f"⚠️ Попередження: pyperclip недоступний: {e}")
    PYPERCLIP_AVAILABLE = False

CONFIG_FILE = "report.ini"
CONFIG_SECTION = "Report"
CONFIG_KEY = "text"
next_report_time = None
timer_active = False

# Змінні для GUI (будуть ініціалізовані пізніше)
paste_method = None
log_text_widget = None
paste_delay = None
send_delay = None
pre_paste_delay = None

# Клас для перехоплення виводу
class LogRedirector:
    def __init__(self, text_widget):
        self.text_widget = text_widget
        
    def write(self, message):
        if self.text_widget:
            self.text_widget.insert(tk.END, message)
            self.text_widget.see(tk.END)
            self.text_widget.update()
        # Також виводимо в консоль
        sys.__stdout__.write(message)
        
    def flush(self):
        pass

def log_message(message):
    """Виводимо повідомлення в лог"""
    print(message)

def load_saved_text():
    config = configparser.ConfigParser()
    if os.path.exists(CONFIG_FILE):
        config.read(CONFIG_FILE, encoding="utf-8-sig")
        return config.get(CONFIG_SECTION, CONFIG_KEY, fallback="")
    return ""

def save_text(text):
    config = configparser.ConfigParser()
    config[CONFIG_SECTION] = {CONFIG_KEY: text}
    with open(CONFIG_FILE, "w", encoding="utf-8-sig") as f:  # UTF-8 with BOM
        config.write(f)

def get_next_report_time():
    now = datetime.now()
    
    # Якщо поточний час менше 45 хвилин, то доповідь в цю ж годину
    if now.minute < 45:
        next_time = now.replace(minute=45, second=0, microsecond=0)
    else:
        # Якщо вже після 45 хвилин, то наступна година
        next_time = (now + timedelta(hours=1)).replace(minute=45, second=0, microsecond=0)
    
    # Додаємо випадковий зсув від -2 до +2 хвилин
    offset = random.randint(-2, 2)
    return next_time + timedelta(minutes=offset)

def activate_whatsapp():
    if not PYAUTOGUI_AVAILABLE:
        log_message("❌ pyautogui недоступний. Програма працює в демо-режимі.")
        return False
        
    try:
        log_message("🔍 Шукаємо вікно WhatsApp...")
        
        # Пошук всіх вікон WhatsApp (різні варіанти назв)
        possible_titles = ["WhatsApp", "WhatsApp Desktop", "WhatsApp Web"]
        whatsapp_windows = []
        
        for title in possible_titles:
            windows = pyautogui.getWindowsWithTitle(title)
            whatsapp_windows.extend(windows)
            
        if not whatsapp_windows:
            log_message("❌ Вікно WhatsApp не знайдено. Переконайтеся що WhatsApp запущено.")
            return False
            
        # Вибираємо правильне вікно WhatsApp (не нашу програму)
        w = None
        for window in whatsapp_windows:
            # Ігноруємо вікна нашої програми
            if "АвтоДоповідь" not in window.title and "Replit" not in window.title:
                w = window
                break
                
        if w is None:
            log_message("❌ Не знайдено підходящого вікна WhatsApp")
            return False
            
        log_message(f"📱 Активуємо вікно: '{w.title}'")
            
        # Активуємо вікно
        if w.isMinimized:
            log_message("📂 Відновлюємо згорнуте вікно...")
            w.restore()
            time.sleep(1)
            
        log_message("🎯 Активуємо вікно WhatsApp...")
        w.activate()
        time.sleep(2)  # Даємо час на активацію
        
        log_message("✅ Вікно WhatsApp активовано")
        return True
        
    except Exception as e:
        log_message(f"❌ Помилка активації WhatsApp: {e}")
        return False

def insert_text_to_whatsapp(text, send_message=True):
    """Вставити текст вибраним методом"""
    log_message(f"📝 Вставляємо текст: '{text}'")
    
    if not PYAUTOGUI_AVAILABLE or not PYPERCLIP_AVAILABLE:
        log_message("❌ Автоматизація недоступна. Програма працює в демо-режимі.")
        log_message("💡 У реальному середовищі з доступом до робочого столу це б спрацювало!")
        return False
    
    try:
        # Копіюємо текст в буфер обміну
        log_message("📋 Копіюємо текст в буфер...")
        pyperclip.copy(text)
        time.sleep(0.5)
        
        # Перевіряємо що текст скопійовано
        clipboard_text = pyperclip.paste()
        if clipboard_text != text:
            log_message("⚠️ Повторно копіюємо текст...")
            pyperclip.copy(text)
            time.sleep(0.5)
        
        # Отримуємо затримки з GUI
        pre_paste_time = (pre_paste_delay.get() if pre_paste_delay else 500) / 1000.0  # конвертуємо мс в секунди
        paste_time = paste_delay.get() if paste_delay else 1.0
        send_time = send_delay.get() if send_delay else 0.5
        
        # Затримка перед вставкою
        log_message(f"⏳ Затримка перед вставкою: {pre_paste_time*1000:.0f}мс...")
        time.sleep(pre_paste_time)
            
        # Вибираємо метод вставлення згідно радіо-кнопок
        method = paste_method.get() if paste_method else 1
        
        if method == 1:
            log_message("📄 Метод 1: Ctrl+V через hotkey...")
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(paste_time)
        elif method == 2:
            log_message("📄 Метод 2: Окремо натискаємо Ctrl та V...")
            pyautogui.keyDown('ctrl')
            time.sleep(0.1)
            pyautogui.press('v')
            time.sleep(0.1)
            pyautogui.keyUp('ctrl')
            time.sleep(paste_time)
        elif method == 3:
            log_message("📄 Метод 3: Використовуємо коди клавіш...")
            pyautogui.keyDown('ctrl')
            pyautogui.keyDown('v')
            time.sleep(0.1)
            pyautogui.keyUp('v')
            pyautogui.keyUp('ctrl')
            time.sleep(paste_time)
        
        if send_message:
            log_message(f"📤 Натискаємо Enter (затримка {send_time}с)...")
            pyautogui.press('enter')
            time.sleep(send_time)
            
            log_message(f"✅ Повідомлення відправлено: '{text}'")
        else:
            log_message(f"✅ Текст вставлено: '{text}'")
            
        return True
        
    except Exception as e:
        log_message(f"❌ Помилка: {e}")
        return False

def send_report():
    text = entry.get().strip()
    if not text:
        log_message("⚠️ Текст доповіді порожній.")
        return

    log_message(f"📤 Початок відправлення доповіді...")
    log_message(f"   Текст: '{text}'")
    
    if activate_whatsapp():
        success = insert_text_to_whatsapp(text, send_message=True)
        if success:
            log_message("🎉 Доповідь успішно відправлена!")
        else:
            log_message("❌ Не вдалося відправити доповідь")
    else:
        log_message("❌ Не вдалося активувати WhatsApp")

def test_insert():
    text = entry.get().strip()
    if not text:
        log_message("⚠️ Текст для тестування порожній.")
        return

    log_message(f"🧪 Початок тестування вставлення...")
    log_message(f"   Текст: '{text}'")
    
    if activate_whatsapp():
        success = insert_text_to_whatsapp(text, send_message=False)
        if success:
            log_message("🎉 Тест вставлення пройшов успішно!")
        else:
            log_message("❌ Тест вставлення не вдався")
    else:
        log_message("❌ Не вдалося активувати WhatsApp")

def schedule_loop():
    global next_report_time, timer_active
    timer_active = True
    
    while timer_active:
        # Використовуємо вже розрахований час з update_timer_label
        if next_report_time is None:
            next_report_time = get_next_report_time()
            
        log_message(f"📅 Наступна доповідь о {next_report_time.strftime('%H:%M:%S')}")
        
        # Чекаємо до часу доповіді
        while datetime.now() < next_report_time and timer_active:
            time.sleep(1)
            
        if timer_active:  # Перевіряємо чи таймер ще активний
            send_report()
            # Оновлюємо час на наступну доповідь
            next_report_time = get_next_report_time()

def start_timer():
    global timer_active
    if not timer_active:
        threading.Thread(target=schedule_loop, daemon=True).start()
        log_message("✅ Таймер запущено")
    else:
        log_message("⚠️ Таймер вже працює")

def stop_timer():
    global timer_active
    timer_active = False
    log_message("🛑 Таймер зупинено")

def update_timer_label():
    global next_report_time
    
    # Завжди розраховуємо час наступної доповіді
    if next_report_time is None:
        next_report_time = get_next_report_time()
    
    now = datetime.now()
    remaining = next_report_time - now
    
    if remaining.total_seconds() > 0:
        mins, secs = divmod(int(remaining.total_seconds()), 60)
        hours, mins = divmod(mins, 60)
        
        # Показуємо час наступної доповіді та залишок часу
        next_time_str = next_report_time.strftime('%H:%M:%S')
        
        if timer_active:
            status_text = "🟢 Таймер активний"
        else:
            status_text = "⏰ Показ часу"
            
        timer_label.config(
            text=f"{status_text}\nНаступна доповідь: {next_time_str}\nЗалишилось: {hours:02d}:{mins:02d}:{secs:02d}",
            justify='center'
        )
    else:
        # Час минув, оновлюємо на наступний
        next_report_time = get_next_report_time()
        
        if timer_active:
            timer_label.config(text="🟢 Відправляємо доповідь...")
        else:
            # Просто оновлюємо час без відправки
            next_time_str = next_report_time.strftime('%H:%M:%S')
            timer_label.config(
                text=f"⏰ Показ часу\nНаступна доповідь: {next_time_str}",
                justify='center'
            )
    
    root.after(1000, update_timer_label)

def on_text_change(event):
    save_text(entry.get())

def diagnose_whatsapp():
    """Діагностика стану WhatsApp"""
    log_message("🔬 Діагностика WhatsApp...")
    
    # Перевіряємо доступність бібліотек
    log_message(f"📚 pyautogui доступний: {PYAUTOGUI_AVAILABLE}")
    log_message(f"📚 pyperclip доступний: {PYPERCLIP_AVAILABLE}")
    
    if not PYAUTOGUI_AVAILABLE:
        log_message("❌ pyautogui недоступний - автоматизація неможлива")
        log_message("💡 У реальному середовищі Windows/Mac/Linux з GUI це працюватиме")
        return
    
    # Перевіряємо наявність вікон
    possible_titles = ["WhatsApp", "WhatsApp Desktop", "WhatsApp Web"]
    suitable_windows = []
    
    for title in possible_titles:
        try:
            windows = pyautogui.getWindowsWithTitle(title)
            if windows:
                for i, w in enumerate(windows):
                    log_message(f"✅ Знайдено: {w.title}")
                    log_message(f"   Розмір: {w.width}x{w.height}")
                    log_message(f"   Позиція: ({w.left}, {w.top})")
                    log_message(f"   Активне: {w.isActive}")
                    log_message(f"   Згорнуте: {w.isMinimized}")
                    
                    # Перевіряємо чи це підходящє вікно
                    if "АвтоДоповідь" not in w.title and "Replit" not in w.title:
                        suitable_windows.append(w)
                        log_message(f"   ✅ Підходить для використання")
                    else:
                        log_message(f"   ❌ Пропускаємо (вікно програми)")
            else:
                log_message(f"❌ Не знайдено вікон з назвою: {title}")
        except Exception as e:
            log_message(f"❌ Помилка пошуку вікон '{title}': {e}")
    
    log_message(f"\n📊 Підсумок: знайдено {len(suitable_windows)} підходящих вікон WhatsApp")
    
    # Перевіряємо буфер обміну
    if PYPERCLIP_AVAILABLE:
        try:
            test_text = "Тест 123"
            pyperclip.copy(test_text)
            clipboard_result = pyperclip.paste()
            if clipboard_result == test_text:
                log_message("✅ Буфер обміну працює правильно")
            else:
                log_message(f"❌ Проблема з буфером: очікували '{test_text}', отримали '{clipboard_result}'")
        except Exception as e:
            log_message(f"❌ Помилка тестування буферу: {e}")
    else:
        log_message("❌ Буфер обміну недоступний")

def clear_log():
    """Очистити лог"""
    if log_text_widget:
        log_text_widget.delete(1.0, tk.END)

# GUI
root = tk.Tk()
root.title("АвтоДоповідь WhatsApp")
root.geometry("900x700")

# Ініціалізуємо змінні GUI після створення root
paste_method = tk.IntVar()
paste_delay = tk.DoubleVar()
send_delay = tk.DoubleVar()
pre_paste_delay = tk.IntVar()

# Встановлюємо значення за замовчуванням
paste_delay.set(1.0)     # 1 секунда затримка вставки
send_delay.set(0.5)      # 0.5 секунди затримка відправки
pre_paste_delay.set(500) # 500 мс затримка перед вставкою

# Створюємо вкладки
notebook = ttk.Notebook(root)
notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

# Вкладка 1: Основні налаштування
main_frame = ttk.Frame(notebook)
notebook.add(main_frame, text="Основні")

# Текст доповіді
tk.Label(main_frame, text="Введіть текст доповіді:", font=("Arial", 12, "bold")).pack(pady=10)
entry = tk.Entry(main_frame, width=60, font=("Arial", 11))
entry.insert(0, load_saved_text())
entry.pack(pady=5)
entry.bind("<KeyRelease>", on_text_change)

# Вибір методу вставлення
method_frame = tk.LabelFrame(main_frame, text="Метод вставлення тексту", font=("Arial", 10, "bold"))
method_frame.pack(pady=15, padx=20, fill=tk.X)

paste_method.set(1)  # За замовчуванням перший метод
tk.Radiobutton(method_frame, text="Метод 1: Ctrl+V через hotkey", variable=paste_method, value=1, font=("Arial", 10)).pack(anchor=tk.W, padx=10, pady=2)
tk.Radiobutton(method_frame, text="Метод 2: Окремо натискаємо Ctrl та V", variable=paste_method, value=2, font=("Arial", 10)).pack(anchor=tk.W, padx=10, pady=2)
tk.Radiobutton(method_frame, text="Метод 3: Використовуємо коди клавіш", variable=paste_method, value=3, font=("Arial", 10)).pack(anchor=tk.W, padx=10, pady=2)

# Налаштування затримок
delay_frame = tk.LabelFrame(main_frame, text="Налаштування затримок", font=("Arial", 10, "bold"))
delay_frame.pack(pady=15, padx=20, fill=tk.X)

# Затримка перед вставкою (в мілісекундах)
pre_paste_delay_frame = tk.Frame(delay_frame)
pre_paste_delay_frame.pack(fill=tk.X, padx=10, pady=5)
tk.Label(pre_paste_delay_frame, text="Затримка перед вставкою:", font=("Arial", 10)).pack(side=tk.LEFT)
pre_paste_delay_spinbox = tk.Spinbox(pre_paste_delay_frame, from_=0, to=5000, increment=50, textvariable=pre_paste_delay, width=10, font=("Arial", 10))
pre_paste_delay_spinbox.pack(side=tk.RIGHT)
tk.Label(pre_paste_delay_frame, text="мс", font=("Arial", 10)).pack(side=tk.RIGHT, padx=(0,5))

# Затримка після вставки
paste_delay_frame = tk.Frame(delay_frame)
paste_delay_frame.pack(fill=tk.X, padx=10, pady=5)
tk.Label(paste_delay_frame, text="Затримка після вставки:", font=("Arial", 10)).pack(side=tk.LEFT)
paste_delay_spinbox = tk.Spinbox(paste_delay_frame, from_=0.1, to=5.0, increment=0.1, textvariable=paste_delay, width=10, font=("Arial", 10))
paste_delay_spinbox.pack(side=tk.RIGHT)
tk.Label(paste_delay_frame, text="секунд", font=("Arial", 10)).pack(side=tk.RIGHT, padx=(0,5))

# Затримка відправки
send_delay_frame = tk.Frame(delay_frame)
send_delay_frame.pack(fill=tk.X, padx=10, pady=5)
tk.Label(send_delay_frame, text="Затримка після відправки:", font=("Arial", 10)).pack(side=tk.LEFT)
send_delay_spinbox = tk.Spinbox(send_delay_frame, from_=0.1, to=5.0, increment=0.1, textvariable=send_delay, width=10, font=("Arial", 10))
send_delay_spinbox.pack(side=tk.RIGHT)
tk.Label(send_delay_frame, text="секунд", font=("Arial", 10)).pack(side=tk.RIGHT, padx=(0,5))

# Кнопки керування таймером
timer_frame = tk.LabelFrame(main_frame, text="Автоматичні доповіді", font=("Arial", 10, "bold"))
timer_frame.pack(pady=15, padx=20, fill=tk.X)

button_frame = tk.Frame(timer_frame)
button_frame.pack(pady=10)

tk.Button(button_frame, text="Запустити таймер", command=start_timer, font=("Arial", 10), bg="#4CAF50", fg="white", width=15).pack(side=tk.LEFT, padx=5)
tk.Button(button_frame, text="Зупинити таймер", command=stop_timer, font=("Arial", 10), bg="#f44336", fg="white", width=15).pack(side=tk.LEFT, padx=5)

timer_label = tk.Label(timer_frame, text="Таймер ще не запущено.", font=("Arial", 12), fg="#333")
timer_label.pack(pady=10)

# Кнопки дій
action_frame = tk.LabelFrame(main_frame, text="Дії", font=("Arial", 10, "bold"))
action_frame.pack(pady=15, padx=20, fill=tk.X)

button_frame2 = tk.Frame(action_frame)
button_frame2.pack(pady=10)

tk.Button(button_frame2, text="Відправити зараз", command=send_report, font=("Arial", 9), bg="#2196F3", fg="white", width=17).pack(side=tk.LEFT, padx=3)
tk.Button(button_frame2, text="Тест вставлення", command=test_insert, font=("Arial", 9), bg="#FF9800", fg="white", width=17).pack(side=tk.LEFT, padx=3)
tk.Button(button_frame2, text="Діагностика", command=diagnose_whatsapp, font=("Arial", 9), bg="#9C27B0", fg="white", width=17).pack(side=tk.LEFT, padx=3)

# Вкладка 2: Логи
log_frame = ttk.Frame(notebook)
notebook.add(log_frame, text="Логи")

# Заголовок та кнопка очищення
log_header_frame = tk.Frame(log_frame)
log_header_frame.pack(fill=tk.X, padx=10, pady=5)

tk.Label(log_header_frame, text="Логи роботи програми:", font=("Arial", 12, "bold")).pack(side=tk.LEFT)
tk.Button(log_header_frame, text="Очистити", command=clear_log, font=("Arial", 10), bg="#607D8B", fg="white").pack(side=tk.RIGHT)

# Область для логів
log_text_widget = tk.Text(log_frame, wrap=tk.WORD, font=("Consolas", 10), bg="#f5f5f5", fg="#333")
log_scrollbar = tk.Scrollbar(log_frame, command=log_text_widget.yview)
log_text_widget.config(yscrollcommand=log_scrollbar.set)

log_text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10,0), pady=10)
log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0,10), pady=10)

# Перенаправляємо print в GUI
sys.stdout = LogRedirector(log_text_widget)

# Початкове повідомлення
log_message("🚀 Програма АвтоДоповідь WhatsApp запущена")
log_message("💡 Виберіть метод вставлення та тестуйте!")

update_timer_label()
root.mainloop()