"""
Простой конвертер HEIC в JPG для Windows
Использует pillow_heif вместо pyheif
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import threading
from pathlib import Path
from datetime import datetime
from PIL import Image
import pillow_heif  # ← Вместо pyheif для Windows
import webbrowser


# Регистрируем поддержку HEIC в Pillow (это важно!)
pillow_heif.register_heif_opener()


class ConversionThread(threading.Thread):
    """Поток для конвертации в фоновом режиме"""
    
    def __init__(self, files, output_dir, quality, overwrite, 
                 callback_update, callback_finish):
        super().__init__()
        self.files = files
        self.output_dir = output_dir
        self.quality = quality
        self.overwrite = overwrite
        self.callback_update = callback_update
        self.callback_finish = callback_finish
        self.stop_flag = False
        
    def run(self):
        total = len(self.files)
        success_count = 0
        error_count = 0
        skipped_count = 0
        
        for i, file_path in enumerate(self.files, 1):
            if self.stop_flag:
                self.callback_finish(success_count, error_count, skipped_count, True)
                return
            
            success, message = self.convert_file(file_path)
            
            if success:
                success_count += 1
            elif message == "Пропущен":
                skipped_count += 1
            else:
                error_count += 1
            
            progress = int((i / total) * 100)
            self.callback_update(i, total, progress, file_path, success, message)
        
        self.callback_finish(success_count, error_count, skipped_count, False)
    
    def convert_file(self, file_path):
        """Конвертация одного файла с использованием pillow_heif"""
        try:
            input_path = Path(file_path)
            
            # Проверяем расширение
            if input_path.suffix.lower() not in ['.heic', '.heif']:
                return False, "Не HEIC файл"
            
            # Выходной путь
            output_path = Path(self.output_dir) / f"{input_path.stem}.jpg"
            
            # Проверяем существует ли файл
            if output_path.exists() and not self.overwrite:
                return False, "Пропущен (файл существует)"
            
            # Открываем HEIC файл через Pillow (благодаря register_heif_opener)
            with Image.open(str(input_path)) as img:
                # Конвертируем в RGB если нужно (для JPG)
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                # Сохраняем как JPEG
                img.save(str(output_path), 'JPEG', quality=self.quality, optimize=True)
            
            return True, "Успешно"
            
        except Exception as e:
            return False, str(e)
    
    def stop(self):
        self.stop_flag = True


class HEICConverterApp:
    """Главное окно приложения"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("HEIC to JPEG Конвертер (Windows)")
        self.root.geometry("700x650")
        self.root.resizable(True, True)
        
        self.files_to_convert = []
        self.conversion_thread = None
        
        self.setup_ui()
        
    def setup_ui(self):
        """Создание интерфейса"""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(4, weight=1)
        
        # Кнопки выбора файлов
        buttons_frame = ttk.Frame(main_frame)
        buttons_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Button(buttons_frame, text="📁 Выбрать файлы", 
                  command=self.select_files).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(buttons_frame, text="📂 Выбрать папку", 
                  command=self.select_folder).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(buttons_frame, text="🗑️ Очистить список", 
                  command=self.clear_files).pack(side=tk.LEFT)
        
        # Список файлов
        ttk.Label(main_frame, text="Файлы для конвертации:").grid(
            row=1, column=0, sticky=tk.W, pady=(0, 5))
        
        list_frame = ttk.Frame(main_frame)
        list_frame.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        
        self.files_listbox = tk.Listbox(list_frame, height=8)
        self.files_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, 
                                  command=self.files_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.files_listbox.config(yscrollcommand=scrollbar.set)
        
        # Кнопки управления списком
        list_buttons_frame = ttk.Frame(main_frame)
        list_buttons_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        ttk.Button(list_buttons_frame, text="Удалить выбранные", 
                  command=self.remove_selected).pack(side=tk.LEFT, padx=(0, 5))
        
        def open_boosty():
            """Открывает страницу Boosty для донатов"""
            boosty_url = "https://boosty.to/terya31/donate"  # Замените на вашу ссылку
            webbrowser.open(boosty_url)
        
        donate_button = ttk.Button(
            main_frame, 
            text="Поддержать проект ☕", 
            command=open_boosty
        )
        donate_button.grid(row=0, column=1, sticky=tk.E, padx=(0, 10))
        
        # Настройки
        settings_frame = ttk.LabelFrame(main_frame, text="Настройки", padding="10")
        settings_frame.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Качество
        quality_frame = ttk.Frame(settings_frame)
        quality_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(quality_frame, text="Качество JPEG (1-100):").pack(side=tk.LEFT, padx=(0, 10))
        
        self.quality_var = tk.IntVar(value=95)
        quality_scale = ttk.Scale(quality_frame, from_=1, to=100, 
                                  variable=self.quality_var, orient=tk.HORIZONTAL)
        quality_scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        self.quality_label = ttk.Label(quality_frame, text="95%", width=5)
        self.quality_label.pack(side=tk.LEFT)
        
        def update_quality_label(*args):
            self.quality_label.config(text=f"{self.quality_var.get()}%")
        self.quality_var.trace('w', update_quality_label)
        
        # Опции
        options_frame = ttk.Frame(settings_frame)
        options_frame.pack(fill=tk.X)
        
        self.overwrite_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(options_frame, text="Перезаписывать существующие файлы", 
                       variable=self.overwrite_var).pack(anchor=tk.W, pady=2)
        
        # Прогресс
        progress_frame = ttk.Frame(main_frame)
        progress_frame.grid(row=5, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.progress_var = tk.IntVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X)
        self.progress_label = ttk.Label(progress_frame, text="Готов к работе")
        self.progress_label.pack(pady=(5, 0))
        
        # Кнопки управления
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=6, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.start_button = ttk.Button(control_frame, text="🚀 Начать конвертацию",
                                       command=self.start_conversion)
        self.start_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.stop_button = ttk.Button(control_frame, text="⏹️ Остановить",
                                      command=self.stop_conversion, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT)
        
        # Лог сообщений
        ttk.Label(main_frame, text="Лог конвертации:").grid(row=7, column=0, sticky=tk.W, pady=(0, 5))
        
        log_frame = ttk.Frame(main_frame)
        log_frame.grid(row=8, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = tk.Text(log_frame, height=10, wrap=tk.WORD)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        log_scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=log_scrollbar.set)
        
        main_frame.rowconfigure(8, weight=1)
        self.update_file_count()
    
    def update_file_count(self):
        """Обновление счетчика файлов"""
        # Ищем метку с количеством файлов
        for widget in self.root.winfo_children():
            if isinstance(widget, ttk.Frame):
                for child in widget.winfo_children():
                    if isinstance(child, ttk.Frame):
                        for btn in child.winfo_children():
                            if isinstance(btn, ttk.Label) and btn.cget("text").startswith("Всего:"):
                                btn.config(text=f"Всего: {len(self.files_to_convert)}")
    
    def select_files(self):
        files = filedialog.askopenfilenames(
            title="Выберите HEIC файлы",
            filetypes=[("HEIC файлы", "*.heic *.HEIC *.heif *.HEIF"), ("Все файлы", "*.*")]
        )
        if files:
            added = 0
            for file in files:
                if file not in self.files_to_convert:
                    self.files_to_convert.append(file)
                    self.files_listbox.insert(tk.END, os.path.basename(file))
                    added += 1
            self.log_message(f"✅ Добавлено {added} файлов")
            self.update_file_count()
    
    def select_folder(self):
        folder = filedialog.askdirectory(title="Выберите папку с HEIC файлами")
        if folder:
            heic_files = []
            for ext in ['*.heic', '*.HEIC', '*.heif', '*.HEIF']:
                heic_files.extend(Path(folder).glob(ext))
            
            if heic_files:
                added = 0
                for file in heic_files:
                    file_str = str(file)
                    if file_str not in self.files_to_convert:
                        self.files_to_convert.append(file_str)
                        self.files_listbox.insert(tk.END, file.name)
                        added += 1
                self.log_message(f"📂 Добавлено {added} файлов из папки")
                self.update_file_count()
            else:
                messagebox.showwarning("Предупреждение", "HEIC файлы не найдены в выбранной папке")
    
    def remove_selected(self):
        selected = self.files_listbox.curselection()
        if not selected:
            return
        for index in reversed(selected):
            del self.files_to_convert[index]
            self.files_listbox.delete(index)
        self.log_message(f"❌ Удалено {len(selected)} файлов")
        self.update_file_count()
    
    def clear_files(self):
        self.files_to_convert.clear()
        self.files_listbox.delete(0, tk.END)
        self.log_message("🗑️ Список файлов очищен")
        self.update_file_count()
    
    def log_message(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
    
    def start_conversion(self):
        if not self.files_to_convert:
            messagebox.showwarning("Предупреждение", "Нет файлов для конвертации")
            return
        
        output_dir = filedialog.askdirectory(title="Выберите папку для сохранения")
        if not output_dir:
            return
        
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.progress_var.set(0)
        self.progress_label.config(text="Конвертация...")
        
        self.conversion_thread = ConversionThread(
            files=self.files_to_convert.copy(),
            output_dir=output_dir,
            quality=self.quality_var.get(),
            overwrite=self.overwrite_var.get(),
            callback_update=self.update_progress,
            callback_finish=self.conversion_finished
        )
        self.conversion_thread.start()
        self.log_message("🚀 Начало конвертации...")
    
    def update_progress(self, current, total, progress, file_path, success, message):
        self.root.after(0, self._update_progress_gui, current, total, progress, 
                       file_path, success, message)
    
    def _update_progress_gui(self, current, total, progress, file_path, success, message):
        self.progress_var.set(progress)
        filename = os.path.basename(file_path)
        if success:
            self.progress_label.config(text=f"Конвертация: {current}/{total} ({progress}%)")
            self.log_message(f"✅ {filename} - {message}")
        else:
            self.log_message(f"❌ {filename} - {message}")
    
    def conversion_finished(self, success_count, error_count, skipped_count, stopped):
        self.root.after(0, self._conversion_finished_gui, success_count, 
                       error_count, skipped_count, stopped)
    
    def _conversion_finished_gui(self, success_count, error_count, skipped_count, stopped):
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        
        if stopped:
            self.progress_label.config(text="Конвертация остановлена")
            self.log_message("⏹️ Конвертация остановлена пользователем")
        else:
            self.progress_var.set(100)
            self.progress_label.config(text="Конвертация завершена!")
            
            self.log_message("\n" + "="*50)
            self.log_message("📊 СТАТИСТИКА КОНВЕРТАЦИИ")
            self.log_message("="*50)
            self.log_message(f"✅ Успешно:     {success_count}")
            self.log_message(f"❌ Ошибок:     {error_count}")
            self.log_message(f"⚠️ Пропущено:   {skipped_count}")
            self.log_message(f"📁 Всего:       {len(self.files_to_convert)}")
            self.log_message("="*50)
            
            if success_count > 0 and messagebox.askyesno(
                "Конвертация завершена", 
                f"Конвертация завершена!\n\n"
                f"✅ Успешно: {success_count}\n"
                f"❌ Ошибок: {error_count}\n"
                f"⚠️ Пропущено: {skipped_count}\n\n"
                "Очистить список файлов?"
            ):
                self.clear_files()
    
    def stop_conversion(self):
        if self.conversion_thread and self.conversion_thread.is_alive():
            self.conversion_thread.stop()
            self.log_message("⏹️ Останавливаем конвертацию...")
            self.stop_button.config(state=tk.DISABLED)
    
    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = HEICConverterApp()
    app.run()

  