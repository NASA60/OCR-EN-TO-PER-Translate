"""
Real-time OCR Translation Overlay
Translates English text to Persian in real-time from a selected screen region
Perfect for game subtitles and other on-screen text
"""

import tkinter as tk
from tkinter import messagebox
import pytesseract
from PIL import Image, ImageGrab, ImageTk, ImageFont, ImageDraw
import mss
import threading
import time
from deep_translator import GoogleTranslator
import numpy as np
import os
from tkinter import font as tkfont
import json
import re
import arabic_reshaper
from bidi.algorithm import get_display
import sys

# Configure Tesseract path for Windows
# تنظیم مسیر Tesseract برای ویندوز
if os.name == 'nt':  # Windows
    # Determine base path for portable usage
    if getattr(sys, 'frozen', False):
        base_path = os.path.dirname(sys.executable)
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))

    tesseract_paths = [
        os.path.join(base_path, 'Tesseract-OCR', 'tesseract.exe'), # Local/Portable
        r'C:\Program Files\Tesseract-OCR\tesseract.exe',
        r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        r'C:\Tesseract-OCR\tesseract.exe',
    ]

    for path in tesseract_paths:
        if os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            break

class RegionSelector:
    """Allows user to select a screen region by dragging"""

    def __init__(self, root):
        self.root = root
        self.start_x = None
        self.start_y = None
        self.end_x = None
        self.end_y = None
        self.rect = None
        self.selected_region = None

    def select_region(self, callback):
        """Open fullscreen overlay for region selection"""
        self.callback = callback

        # Create fullscreen transparent window
        self.selection_window = tk.Toplevel(self.root)
        self.selection_window.attributes('-fullscreen', True)
        self.selection_window.attributes('-alpha', 0.3)
        self.selection_window.configure(background='black')

        # Create canvas for drawing selection rectangle
        self.canvas = tk.Canvas(
            self.selection_window,
            cursor="cross",
            bg='black',
            highlightthickness=0
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Add instruction label
        label = tk.Label(
            self.selection_window,
            text="ناحیه مورد نظر را با موس انتخاب کنید (Drag to select region)",
            font=("Arial", 16),
            fg="white",
            bg="black"
        )
        label.place(relx=0.5, rely=0.05, anchor="center")

        # Bind mouse events
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.selection_window.bind("<Escape>", lambda e: self.selection_window.destroy())

    def on_press(self, event):
        """Mouse button pressed"""
        self.start_x = event.x
        self.start_y = event.y
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(
            self.start_x, self.start_y, self.start_x, self.start_y,
            outline='red', width=2
        )

    def on_drag(self, event):
        """Mouse dragged"""
        self.canvas.coords(self.rect, self.start_x, self.start_y, event.x, event.y)

    def on_release(self, event):
        """Mouse button released"""
        self.end_x = event.x
        self.end_y = event.y

        # Ensure coordinates are in correct order
        x1 = min(self.start_x, self.end_x)
        y1 = min(self.start_y, self.end_y)
        x2 = max(self.start_x, self.end_x)
        y2 = max(self.start_y, self.end_y)

        # Minimum region size check
        if (x2 - x1) < 50 or (y2 - y1) < 20:
            messagebox.showwarning("Warning", "ناحیه انتخابی خیلی کوچک است!\nSelected region is too small!")
            self.selection_window.destroy()
            return

        self.selected_region = {
            'left': x1,
            'top': y1,
            'width': x2 - x1,
            'height': y2 - y1
        }

        self.selection_window.destroy()
        self.callback(self.selected_region)


class TranslationOverlay:
    """Displays translated text with separate background and text windows for independent opacity"""

    def __init__(self, region, bg_color='#1a1a1a', text_color='#FFFF00', alpha=0.85, font_size=16):
        self.region = region
        self.bg_window = None  # Background window (transparent)
        self.text_window = None  # Text window (opaque)
        self.text_label = None  # Changed from text_widget to text_label
        self.bg_color = bg_color
        self.text_color = text_color
        self.alpha = alpha
        self.font_size = font_size
        self.base_font_size = font_size  # Keep original size for reference
        self.current_text = ""

    def create_overlay(self):
        """Create two separate windows: one for background, one for text"""

        # Background window with adjustable transparency
        self.bg_window = tk.Toplevel()
        self.bg_window.overrideredirect(True)
        self.bg_window.attributes('-topmost', True)
        self.bg_window.attributes('-alpha', self.alpha)
        self.bg_window.geometry(
            f"{self.region['width']}x{self.region['height']}+"
            f"{self.region['left']}+{self.region['top']}"
        )
        self.bg_window.configure(bg=self.bg_color)

        # Text window - always fully opaque
        self.text_window = tk.Toplevel()
        self.text_window.overrideredirect(True)
        self.text_window.attributes('-topmost', True)
        self.text_window.attributes('-alpha', 1.0)  # Always 100% opaque!

        # Make the background of text window transparent so only text shows
        # Use a unique color that won't appear in text
        transparent_bg = '#010101'  # Almost black but not exactly
        self.text_window.attributes('-transparentcolor', transparent_bg)

        self.text_window.geometry(
            f"{self.region['width']}x{self.region['height']}+"
            f"{self.region['left']}+{self.region['top']}"
        )
        self.text_window.configure(bg=transparent_bg)

        # Create Label widget instead of Text for better rendering
        # استفاده از Label بجای Text برای نمایش بهتر حروف فارسی
        try:
            # Segoe UI is standard on modern Windows and handles Arabic well
            font_family = "Segoe UI"
        except:
            font_family = "Tahoma"

        self.text_label = tk.Label(
            self.text_window,
            text="",
            bg=transparent_bg,
            fg=self.text_color,
            font=(font_family, self.font_size, "bold"),
            justify=tk.CENTER,
            wraplength=self.region['width'] - 10
        )

        # Place label centered
        self.text_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

    def fix_persian_text_direction(self, text):
        """Fix Persian text with embedded English words using arabic-reshaper and python-bidi"""
        # اصلاح جهت متن فارسی و چسباندن حروف با استفاده از کتابخانه‌های استاندارد

        if not text:
            return text

        try:
            # Use default reshape (matches the working test script)
            # استفاده از تنظیمات پیش‌فرض که در فایل تست جواب داد
            reshaped_text = arabic_reshaper.reshape(text)

            # Reorder bi-directional text
            bidi_text = get_display(reshaped_text)
            
            return bidi_text
        except Exception as e:
            print(f"Bidi Error: {e}")
            return text

    def calculate_optimal_font_size(self, text):
        """Calculate optimal font size based on text length to fit in region"""
        # محاسبه اندازه بهینه فونت بر اساس طول متن

        if not text:
            return self.base_font_size

        # Estimate number of lines based on width
        # Simple heuristic: average char width is approx 0.5 * font_size
        avg_char_width = self.base_font_size * 0.6
        chars_per_line = int((self.region['width'] - 20) / avg_char_width)
        if chars_per_line < 1: chars_per_line = 1
        
        estimated_lines = len(text) / chars_per_line

        # Adjust font size based on number of lines
        if estimated_lines <= 2:
            return self.base_font_size
        elif estimated_lines <= 4:
            return max(10, self.base_font_size - 2)
        elif estimated_lines <= 6:
            return max(10, self.base_font_size - 4)
        else:
            return max(10, self.base_font_size - 6)

    def update_text(self, text):
        """Update the overlay text with optimal formatting"""
        self.current_text = text
        if self.text_label:
            # Fix Persian text direction
            fixed_text = self.fix_persian_text_direction(text)
            
            # Debug print
            print(f"Update Text: {fixed_text}")

            # Calculate optimal font size
            optimal_size = self.calculate_optimal_font_size(text)

            # Update font and text
            self.text_label.config(
                text=fixed_text,
                font=("Segoe UI", optimal_size, "bold")
            )

    def update_font_size(self, new_size):
        """Update font size from settings"""
        self.base_font_size = new_size
        self.font_size = new_size
        if self.text_label and self.current_text:
             optimal_size = self.calculate_optimal_font_size(self.current_text)
             self.text_label.config(font=("Segoe UI", optimal_size, "bold"))

    def update_appearance(self, bg_color, text_color, alpha):
        """Update overlay appearance"""
        self.bg_color = bg_color
        self.text_color = text_color
        self.alpha = alpha

        # Update background window
        if self.bg_window:
            self.bg_window.configure(bg=bg_color)
            self.bg_window.attributes('-alpha', alpha)

        # Update text color
        if self.text_label:
            self.text_label.config(fg=text_color)

    def hide(self):
        """Hide both overlay windows"""
        if self.bg_window:
            self.bg_window.withdraw()
        if self.text_window:
            self.text_window.withdraw()

    def show(self):
        """Show both overlay windows"""
        if self.bg_window:
            self.bg_window.deiconify()
        if self.text_window:
            self.text_window.deiconify()

    def destroy(self):
        """Destroy both overlay windows"""
        if self.text_window:
            self.text_window.destroy()
            self.text_window = None
            self.text_label = None
        if self.bg_window:
            self.bg_window.destroy()
            self.bg_window = None


class OCRTranslator:
    """Main application class for OCR and translation"""

    def __init__(self, root):
        self.root = root
        self.root.title("ترجمه‌گر لحظه‌ای - OCR Translator")
        self.root.geometry("450x520")
        self.root.resizable(False, False)

        # State variables
        self.region = None
        self.overlay = None
        self.is_running = False
        self.translator = GoogleTranslator(source='en', target='fa')
        self.refresh_rate = 1.5  # seconds
        self.last_text = ""
        self.last_persian_text = ""  # Keep last translation for restart
        self.overlay_visible = True  # For hotkey toggle

        # Default settings
        self.default_settings = {
            'bg_color': '#1a1a1a',
            'text_color': '#FFFF00',
            'alpha': 0.85,
            'hotkey': '<f8>',
            'font_size': 16,
            'refresh_rate': 1.5
        }

        # Settings variables
        self.settings = self.default_settings.copy()

        # Load saved settings
        self.load_settings()

        # Hotkey listener
        self.hotkey_listener = None
        self.current_keys = set()

        # Create UI
        self.create_ui()

        # Setup global hotkey
        self.setup_hotkey()

        # Check Tesseract installation
        self.check_tesseract()

    def load_settings(self):
        """Load settings from config.json"""
        config_file = 'config.json'
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    saved_settings = json.load(f)
                    # Update settings with saved values
                    self.settings.update(saved_settings)
                    # Update refresh rate from settings
                    if 'refresh_rate' in saved_settings:
                        self.refresh_rate = saved_settings['refresh_rate']
                print("Settings loaded successfully!")
        except Exception as e:
            print(f"Error loading settings: {e}")
            # Use default settings if loading fails

    def save_settings_to_file(self):
        """Save settings to config.json"""
        config_file = 'config.json'
        try:
            # Include refresh_rate in settings
            self.settings['refresh_rate'] = self.refresh_rate

            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=4, ensure_ascii=False)
            print("Settings saved to file successfully!")
        except Exception as e:
            print(f"Error saving settings to file: {e}")

    def reset_to_defaults(self):
        """Reset all settings to default values"""
        self.settings = self.default_settings.copy()
        self.refresh_rate = self.default_settings['refresh_rate']

        # Update UI elements
        if hasattr(self, 'refresh_slider'):
            self.refresh_slider.set(self.refresh_rate)

        # Restart hotkey with default
        self.setup_hotkey()
        if hasattr(self, 'hotkey_label'):
            self.hotkey_label.config(text=f"🔥 Hotkey: {self.settings['hotkey']} (Start/Stop Translation)")

        # Update overlay if it exists
        if self.overlay and self.overlay.bg_window:
            self.overlay.destroy()
            self.overlay = None

        # Save to file
        self.save_settings_to_file()

    def check_tesseract(self):
        """Check if Tesseract OCR is installed"""
        try:
            pytesseract.get_tesseract_version()
        except Exception:
            messagebox.showwarning(
                "Tesseract Not Found",
                "Tesseract OCR is not installed!\n\n"
                "Please install Tesseract OCR:\n"
                "Download from: https://github.com/UB-Mannheim/tesseract/wiki\n\n"
                "After installation, restart this program."
            )

    def create_ui(self):
        """Create the main UI"""
        # Title
        title = tk.Label(
            self.root,
            text="ترجمه‌گر لحظه‌ای متن صفحه\nReal-time Screen Text Translator",
            font=("Arial", 13, "bold"),
            pady=15
        )
        title.pack()

        # Instructions
        instructions = tk.Label(
            self.root,
            text="1. روی 'انتخاب ناحیه' کلیک کنید\n"
                 "2. ناحیه مورد نظر را با موس انتخاب کنید\n"
                 "3. روی 'شروع ترجمه' کلیک کنید\n\n"
                 "1. Click 'Select Region'\n"
                 "2. Drag to select screen area\n"
                 "3. Click 'Start Translation'",
            font=("Arial", 9),
            justify="left",
            pady=8
        )
        instructions.pack()

        # Main Buttons frame
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=15)

        # Select region button
        self.select_btn = tk.Button(
            btn_frame,
            text="انتخاب ناحیه\nSelect Region",
            font=("Arial", 10, "bold"),
            command=self.select_region,
            width=18,
            height=3,
            bg="#4CAF50",
            fg="white",
            relief=tk.RAISED,
            bd=3
        )
        self.select_btn.grid(row=0, column=0, padx=5)

        # Start/Stop button
        self.start_btn = tk.Button(
            btn_frame,
            text="شروع ترجمه\nStart Translation",
            font=("Arial", 10, "bold"),
            command=self.toggle_translation,
            width=18,
            height=3,
            bg="#2196F3",
            fg="white",
            state=tk.DISABLED,
            relief=tk.RAISED,
            bd=3
        )
        self.start_btn.grid(row=0, column=1, padx=5)

        # Settings button
        self.settings_btn = tk.Button(
            btn_frame,
            text="⚙ تنظیمات\nSettings",
            font=("Arial", 10, "bold"),
            command=self.open_settings,
            width=18,
            height=2,
            bg="#FF9800",
            fg="white",
            relief=tk.RAISED,
            bd=3
        )
        self.settings_btn.grid(row=1, column=0, columnspan=2, pady=10)

        # Status label
        self.status_label = tk.Label(
            self.root,
            text="وضعیت: آماده | Status: Ready",
            font=("Arial", 9),
            fg="green",
            pady=5
        )
        self.status_label.pack()

        # Refresh rate slider
        slider_frame = tk.Frame(self.root)
        slider_frame.pack(pady=10)

        tk.Label(slider_frame, text="Refresh Rate (سرعت بروزرسانی):", font=("Arial", 9)).pack()
        self.refresh_slider = tk.Scale(
            slider_frame,
            from_=0.5,
            to=5.0,
            resolution=0.5,
            orient=tk.HORIZONTAL,
            length=250,
            command=self.update_refresh_rate
        )
        self.refresh_slider.set(self.settings.get('refresh_rate', 1.5))
        self.refresh_slider.bind("<ButtonRelease-1>", self.on_refresh_release)
        self.refresh_slider.pack()

        # Hotkey info
        self.hotkey_label = tk.Label(
            self.root,
            text=f"🔥 Hotkey: {self.settings['hotkey']} (Start/Stop Translation)",
            font=("Arial", 8),
            fg="blue",
            pady=5
        )
        self.hotkey_label.pack()

        # Contact info
        contact_label = tk.Label(
            self.root,
            text="📱 Telegram: @NASA1680",
            font=("Arial", 9, "bold"),
            fg="#0088cc",
            pady=10
        )
        contact_label.pack()

    def update_refresh_rate(self, value):
        """Update the refresh rate variable (without saving to file)"""
        self.refresh_rate = float(value)

    def on_refresh_release(self, event):
        """Save settings when slider is released"""
        self.save_settings_to_file()

    def setup_hotkey(self):
        """Setup global hotkey to start/stop translation using pynput"""
        try:
            from pynput import keyboard

            def on_press(key):
                try:
                    # Convert key to string format
                    if hasattr(key, 'char') and key.char:
                        key_str = key.char.lower()
                    else:
                        key_str = str(key).replace('Key.', '').lower()

                    # Check if it matches our hotkey
                    hotkey_str = self.settings['hotkey'].replace('<', '').replace('>', '').lower()

                    if key_str == hotkey_str:
                        # Toggle translation on/off
                        self.root.after(0, self.toggle_translation)
                except Exception as e:
                    pass

            # Stop existing listener if any
            if self.hotkey_listener:
                self.hotkey_listener.stop()

            # Start new listener
            self.hotkey_listener = keyboard.Listener(on_press=on_press)
            self.hotkey_listener.start()

        except ImportError:
            print("pynput module not installed. Hotkey disabled.")
        except Exception as e:
            print(f"Hotkey setup error: {e}")

    def open_settings(self):
        """Open settings window"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("تنظیمات | Settings")
        settings_window.geometry("450x520")
        settings_window.resizable(False, False)
        settings_window.transient(self.root)
        settings_window.grab_set()

        # Title
        tk.Label(
            settings_window,
            text="⚙ تنظیمات ظاهری Overlay",
            font=("Arial", 14, "bold"),
            pady=15
        ).pack()

        # Settings Frame
        settings_frame = tk.Frame(settings_window, padx=20, pady=10)
        settings_frame.pack(fill=tk.BOTH, expand=True)

        # Background Color
        tk.Label(settings_frame, text="رنگ پس‌زمینه | Background Color:", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w", pady=5)

        bg_color_frame = tk.Frame(settings_frame)
        bg_color_frame.grid(row=0, column=1, pady=5, sticky="w")

        bg_color_entry = tk.Entry(bg_color_frame, width=10, font=("Arial", 10))
        bg_color_entry.insert(0, self.settings['bg_color'])
        bg_color_entry.pack(side=tk.LEFT, padx=5)

        bg_color_preview = tk.Label(bg_color_frame, text="  ", bg=self.settings['bg_color'], width=3, relief=tk.SUNKEN)
        bg_color_preview.pack(side=tk.LEFT, padx=5)

        def update_bg_preview(*args):
            try:
                color = bg_color_entry.get()
                bg_color_preview.config(bg=color)
            except:
                pass

        bg_color_entry.bind('<KeyRelease>', update_bg_preview)

        # Text Color
        tk.Label(settings_frame, text="رنگ متن | Text Color:", font=("Arial", 10, "bold")).grid(row=1, column=0, sticky="w", pady=5)

        text_color_frame = tk.Frame(settings_frame)
        text_color_frame.grid(row=1, column=1, pady=5, sticky="w")

        text_color_entry = tk.Entry(text_color_frame, width=10, font=("Arial", 10))
        text_color_entry.insert(0, self.settings['text_color'])
        text_color_entry.pack(side=tk.LEFT, padx=5)

        text_color_preview = tk.Label(text_color_frame, text="  ", bg=self.settings['text_color'], width=3, relief=tk.SUNKEN)
        text_color_preview.pack(side=tk.LEFT, padx=5)

        def update_text_preview(*args):
            try:
                color = text_color_entry.get()
                text_color_preview.config(bg=color)
            except:
                pass

        text_color_entry.bind('<KeyRelease>', update_text_preview)

        # Transparency/Alpha
        tk.Label(settings_frame, text="شفافیت | Transparency:", font=("Arial", 10, "bold")).grid(row=2, column=0, sticky="w", pady=5)

        alpha_frame = tk.Frame(settings_frame)
        alpha_frame.grid(row=2, column=1, pady=5, sticky="w")

        alpha_var = tk.DoubleVar(value=self.settings['alpha'])
        alpha_label = tk.Label(alpha_frame, text=f"{self.settings['alpha']:.2f}", font=("Arial", 9))
        alpha_label.pack(side=tk.RIGHT, padx=5)

        alpha_slider = tk.Scale(
            alpha_frame,
            from_=0.1,
            to=1.0,
            resolution=0.05,
            orient=tk.HORIZONTAL,
            variable=alpha_var,
            showvalue=False,
            length=150,
            command=lambda v: alpha_label.config(text=f"{float(v):.2f}")
        )
        alpha_slider.pack(side=tk.LEFT)

        # Font Size
        tk.Label(settings_frame, text="اندازه متن | Font Size:", font=("Arial", 10, "bold")).grid(row=3, column=0, sticky="w", pady=5)

        font_size_frame = tk.Frame(settings_frame)
        font_size_frame.grid(row=3, column=1, pady=5, sticky="w")

        font_size_var = tk.IntVar(value=self.settings.get('font_size', 16))
        font_size_label = tk.Label(font_size_frame, text=f"{self.settings.get('font_size', 16)}px", font=("Arial", 9))
        font_size_label.pack(side=tk.RIGHT, padx=5)

        font_size_slider = tk.Scale(
            font_size_frame,
            from_=10,
            to=32,
            resolution=2,
            orient=tk.HORIZONTAL,
            variable=font_size_var,
            showvalue=False,
            length=150,
            command=lambda v: font_size_label.config(text=f"{int(v)}px")
        )
        font_size_slider.pack(side=tk.LEFT)

        # Hotkey
        tk.Label(settings_frame, text="کلید میانبر | Hotkey:", font=("Arial", 10, "bold")).grid(row=4, column=0, sticky="w", pady=5)

        hotkey_frame = tk.Frame(settings_frame)
        hotkey_frame.grid(row=4, column=1, pady=5, sticky="w", padx=5)

        hotkey_entry = tk.Entry(hotkey_frame, width=15, font=("Arial", 10), state='readonly')
        hotkey_entry.insert(0, self.settings['hotkey'])
        hotkey_entry.pack(side=tk.LEFT, padx=(0, 5))

        # Capture hotkey functionality
        is_capturing = tk.BooleanVar(value=False)

        def start_capture():
            is_capturing.set(True)
            hotkey_entry.config(state='normal')
            hotkey_entry.delete(0, tk.END)
            hotkey_entry.insert(0, "Press a key...")
            hotkey_entry.config(state='readonly', bg='#FFFFCC')
            capture_btn.config(text="⏳ Wait...", state=tk.DISABLED)

            # Use pynput to capture next key press
            from pynput import keyboard as kb

            def on_capture_press(key):
                try:
                    # Format the key
                    if hasattr(key, 'char') and key.char:
                        key_str = f"<{key.char.lower()}>"
                    else:
                        key_name = str(key).replace('Key.', '')
                        key_str = f"<{key_name.lower()}>"

                    # Update entry
                    hotkey_entry.config(state='normal', bg='white')
                    hotkey_entry.delete(0, tk.END)
                    hotkey_entry.insert(0, key_str)
                    hotkey_entry.config(state='readonly')

                    capture_btn.config(text="🎯 Capture", state=tk.NORMAL)
                    is_capturing.set(False)

                    # Stop listener
                    return False  # Stop listening
                except Exception as e:
                    print(f"Capture error: {e}")
                    return False

            # Start temporary listener
            temp_listener = kb.Listener(on_press=on_capture_press)
            temp_listener.start()

        capture_btn = tk.Button(
            hotkey_frame,
            text="🎯 Capture",
            font=("Arial", 8),
            command=start_capture,
            bg="#2196F3",
            fg="white",
            width=8
        )
        capture_btn.pack(side=tk.LEFT)

        # Color suggestions
        tk.Label(settings_frame, text="پیشنهادات رنگ | Color suggestions:", font=("Arial", 9, "italic")).grid(row=5, column=0, columnspan=2, pady=(15, 5))

        color_suggestions_frame = tk.Frame(settings_frame)
        color_suggestions_frame.grid(row=6, column=0, columnspan=2, pady=5)

        colors = [
            ("#000000", "Black"), ("#FFFFFF", "White"), ("#FF0000", "Red"),
            ("#00FF00", "Green"), ("#0000FF", "Blue"), ("#FFFF00", "Yellow"),
            ("#FF00FF", "Magenta"), ("#00FFFF", "Cyan"), ("#FFA500", "Orange")
        ]

        for i, (color, name) in enumerate(colors):
            btn = tk.Button(
                color_suggestions_frame,
                bg=color,
                width=3,
                height=1,
                relief=tk.RAISED,
                command=lambda c=color: text_color_entry.delete(0, tk.END) or text_color_entry.insert(0, c) or update_text_preview()
            )
            btn.grid(row=i//5, column=i%5, padx=2, pady=2)

        # Save button
        def save_settings():
            try:
                self.settings['bg_color'] = bg_color_entry.get()
                self.settings['text_color'] = text_color_entry.get()
                self.settings['alpha'] = alpha_var.get()
                self.settings['font_size'] = font_size_var.get()
                old_hotkey = self.settings['hotkey']
                new_hotkey = hotkey_entry.get()

                # Update hotkey if changed
                if old_hotkey != new_hotkey:
                    self.settings['hotkey'] = new_hotkey
                    # Restart hotkey listener with new key
                    self.setup_hotkey()
                    self.hotkey_label.config(text=f"🔥 Hotkey: {new_hotkey} (Start/Stop Translation)")

                # Update overlay if it exists
                if self.overlay and self.overlay.bg_window:
                    self.overlay.update_appearance(
                        self.settings['bg_color'],
                        self.settings['text_color'],
                        self.settings['alpha']
                    )
                    # Update font size if changed
                    if self.overlay.base_font_size != self.settings['font_size']:
                        self.overlay.update_font_size(self.settings['font_size'])

                # Save settings to JSON file
                self.save_settings_to_file()

                messagebox.showinfo("Success", "تنظیمات ذخیره شد!\nSettings saved!")
                settings_window.destroy()
            except Exception as e:
                messagebox.showerror("Error", f"خطا در ذخیره تنظیمات!\nError: {str(e)}")

        # Reset to Default button
        def reset_and_reload():
            if messagebox.askyesno("Reset", "آیا مطمئنید که می‌خواهید تنظیمات به حالت پیش‌فرض برگردد?\nAre you sure you want to reset to default settings?"):
                self.reset_to_defaults()
                messagebox.showinfo("Success", "تنظیمات به حالت پیش‌فرض برگشت!\nSettings reset to defaults!")
                settings_window.destroy()

        # Buttons frame
        buttons_frame = tk.Frame(settings_window)
        buttons_frame.pack(pady=15)

        reset_btn = tk.Button(
            buttons_frame,
            text="🔄 برگشت به پیش‌فرض\nReset to Default",
            font=("Arial", 10, "bold"),
            command=reset_and_reload,
            bg="#FF9800",
            fg="white",
            width=18,
            height=2
        )
        reset_btn.grid(row=0, column=0, padx=5)

        save_btn = tk.Button(
            buttons_frame,
            text="💾 ذخیره تنظیمات\nSave Settings",
            font=("Arial", 10, "bold"),
            command=save_settings,
            bg="#4CAF50",
            fg="white",
            width=18,
            height=2
        )
        save_btn.grid(row=0, column=1, padx=5)

    def select_region(self):
        """Start region selection"""
        # Force cleanup of any lingering overlay from previous sessions
        if self.overlay:
            try:
                self.overlay.destroy()
            except:
                pass
            self.overlay = None
            
        selector = RegionSelector(self.root)
        selector.select_region(self.on_region_selected)

    def on_region_selected(self, region):
        """Called when region is selected"""
        self.region = region
        self.status_label.config(
            text=f"وضعیت: ناحیه انتخاب شد ({region['width']}x{region['height']}) | "
                 f"Status: Region selected",
            fg="blue"
        )
        self.start_btn.config(state=tk.NORMAL)

    def toggle_translation(self):
        """Start or stop translation"""
        if not self.is_running:
            self.start_translation()
        else:
            self.stop_translation()

    def start_translation(self):
        """Start the translation loop"""
        if not self.region:
            messagebox.showwarning("Warning", "لطفا ابتدا ناحیه را انتخاب کنید!\nPlease select a region first!")
            return

        self.is_running = True
        self.start_btn.config(
            text="توقف ترجمه\nStop Translation",
            bg="#f44336"
        )
        self.select_btn.config(state=tk.DISABLED)
        self.status_label.config(
            text="وضعیت: در حال ترجمه... | Status: Translating...",
            fg="green"
        )

        # Don't create overlay yet - will be created when text is detected
        # overlay رو هنوز نمیسازیم - وقتی متن پیدا شد ساخته میشه

        # Start translation thread
        self.translation_thread = threading.Thread(target=self.translation_loop, daemon=True)
        self.translation_thread.start()

    def stop_translation(self):
        """Stop the translation loop"""
        self.is_running = False
        self.start_btn.config(
            text="شروع ترجمه\nStart Translation",
            bg="#2196F3"
        )
        self.select_btn.config(state=tk.NORMAL)
        self.status_label.config(
            text="وضعیت: متوقف شد | Status: Stopped",
            fg="orange"
        )

        # Destroy overlay
        if self.overlay:
            self.overlay.destroy()
            self.overlay = None

    def capture_region(self):
        """Capture the selected screen region"""
        with mss.mss() as sct:
            monitor = {
                "left": self.region['left'],
                "top": self.region['top'],
                "width": self.region['width'],
                "height": self.region['height']
            }
            screenshot = sct.grab(monitor)
            img = Image.frombytes('RGB', screenshot.size, screenshot.rgb)
            return img

    def extract_text(self, image):
        """Extract text from image using OCR"""
        try:
            # Configure Tesseract for English
            custom_config = r'--oem 3 --psm 6 -l eng'
            text = pytesseract.image_to_string(image, config=custom_config)
            return text.strip()
        except Exception as e:
            print(f"OCR Error: {e}")
            return ""

    def translate_text(self, text):
        """Translate English text to Persian"""
        if not text:
            return ""

        try:
            # Translate to Persian using deep-translator
            translation = self.translator.translate(text)
            return translation
        except Exception as e:
            print(f"Translation Error: {e}")
            return f"خطا در ترجمه\nError: {str(e)}"

    def translation_loop(self):
        """Main translation loop running in a separate thread"""

        while self.is_running:
            try:
                # Hide overlay temporarily to prevent OCR from reading it
                # استفاده از root.after برای اجرای دستورات UI در ترد اصلی
                if self.overlay and self.overlay.bg_window:
                    self.root.after(0, self.overlay.hide)
                    time.sleep(0.15)  # کمی زمان بیشتر برای اطمینان از مخفی شدن

                # Capture screen region
                img = self.capture_region()
                
                # SAFETY CHECK: If stopped, exit loop immediately
                if not self.is_running:
                    break

                # Extract text via OCR
                english_text = self.extract_text(img)

                # SAFETY CHECK: If stopped during OCR, exit immediately
                if not self.is_running:
                    break

                # Check if we found English text
                if english_text:
                    # Text detected!
                    
                    # Create overlay if it doesn't exist
                    if not self.overlay:
                        # Double check running state before creating
                        if not self.is_running:
                            break
                            
                        # ساخت آبجکت در ترد فعلی مشکلی ندارد
                        self.overlay = TranslationOverlay(
                            self.region,
                            self.settings['bg_color'],
                            self.settings['text_color'],
                            self.settings['alpha'],
                            self.settings.get('font_size', 16)
                        )
                        # اما ساخت پنجره‌ها باید در ترد اصلی باشد
                        # Pass a safe creation function that checks running state again
                        self.root.after(0, lambda: self.overlay.create_overlay() if self.is_running and self.overlay else None)
                        self.overlay_visible = True

                        # If we have a previous translation, show it immediately
                        if self.last_persian_text:
                            self.root.after(0, lambda t=self.last_persian_text: self.overlay.update_text(t) if self.is_running and self.overlay else None)

                    # Show overlay if it was hidden (schedule on main thread)
                    if self.overlay and self.overlay.bg_window:
                         self.root.after(0, lambda: self.overlay.show() if self.is_running and self.overlay else None)

                    # Only translate if text has changed
                    if english_text != self.last_text:
                        self.last_text = english_text

                        # Translate to Persian
                        persian_text = self.translate_text(english_text)
                        self.last_persian_text = persian_text  # Save for restart

                        # Update overlay (schedule on main thread)
                        if self.overlay:
                            self.root.after(0, lambda t=persian_text: self.overlay.update_text(t) if self.is_running and self.overlay else None)

                else:
                    # No text detected
                    if self.overlay:
                        # برای جلوگیری از تداخل، یک کپی از رفرنس می‌گیریم
                        overlay_to_destroy = self.overlay
                        self.root.after(0, overlay_to_destroy.destroy)
                        self.overlay = None
                    
                    self.last_text = ""

            except Exception as e:
                print(f"Loop Error: {e}")

            # Wait before next capture
            time.sleep(self.refresh_rate)


def main():
    """Main entry point"""
    root = tk.Tk()
    app = OCRTranslator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
