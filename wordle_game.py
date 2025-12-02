import tkinter as tk
from tkinter import messagebox, ttk
import random
import os
import csv
import json
from PIL import Image, ImageDraw, ImageFont, ImageTk

class WordleGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Wurdle")
        self.root.configure(bg='#121213')

        # Set fixed window size (0.8 of screen height, proportional width)
        screen_height = self.root.winfo_screenheight()
        window_height = int(screen_height * 0.8)
        window_width = int(window_height * 0.8)  # Wider to fit keyboard properly

        # Store dimensions for absolute positioning
        self.window_height = window_height
        self.window_width = window_width

        # Center window on screen
        screen_width = self.root.winfo_screenwidth()
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2

        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.root.resizable(False, False)  # Fixed size

        # Colors matching dark Wordle theme
        self.COLOR_BG = '#121213'       # Dark background
        self.COLOR_CORRECT = '#538d4e'  # Green
        self.COLOR_PRESENT = '#b59f3b'  # Yellow
        self.COLOR_ABSENT = '#3a3a3c'   # Dark gray
        self.COLOR_EMPTY = '#121213'    # Same as background for empty boxes
        self.COLOR_BORDER_EMPTY = '#565758'  # Lighter gray border for empty boxes
        self.COLOR_BORDER = '#3a3a3c'   # Dark gray border
        self.COLOR_KEY_DEFAULT = '#818384'  # Gray for unused keys
        self.COLOR_KEY_BG = '#818384'   # Key background
        self.COLOR_TEXT = '#ffffff'     # White text

        # Game state
        self.max_guesses = 6
        self.word_length = 5
        self.current_guess = 0
        self.current_letter = 0
        self.game_over = False
        self.selected_difficulty = tk.IntVar(value=5)  # Default difficulty: 5
        self.current_word_difficulty = 5  # Actual difficulty of the current word

        # Load word list
        self.load_words()

        # Load statistics
        self.load_stats()

        # Store guess data
        self.guesses = [''] * self.max_guesses
        self.submitted_guesses = []  # Track already submitted guesses
        self.letter_states = {}  # Track keyboard letter colors
        self.animating = False  # Track if flip animation is in progress

        # Create UI
        self.create_widgets()

        # Select word after UI is created
        self.select_and_set_word()

    def load_words(self):
        """Load 5-letter words from CSV file with commonality ratings"""
        csv_file = os.path.join(os.path.dirname(__file__), 'five_letter_words.csv')
        try:
            with open(csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                self.words_data = []
                for row in reader:
                    word = row['word'].lower()
                    commonality = int(row['commonality'])
                    # Difficulty is inverse of commonality: commonality 10 = difficulty 1, commonality 1 = difficulty 10
                    difficulty = 11 - commonality
                    self.words_data.append({'word': word, 'commonality': commonality, 'difficulty': difficulty})

            # Create a simple word list for validation
            self.word_list = [w['word'] for w in self.words_data]
            print(f"Loaded {len(self.words_data)} words with commonality ratings")
        except FileNotFoundError:
            messagebox.showerror("Error", "five_letter_words.csv not found!")
            self.root.quit()

    def load_stats(self):
        """Load statistics from file"""
        self.stats_file = os.path.join(os.path.dirname(__file__), 'wordle_stats.json')
        try:
            with open(self.stats_file, 'r') as f:
                self.stats = json.load(f)
                # Remove games_won if it exists (legacy format)
                if 'games_won' in self.stats:
                    del self.stats['games_won']
        except FileNotFoundError:
            # Initialize default stats
            self.stats = {
                'games_played': 0,
                'win_distribution': {str(i): 0 for i in range(1, 7)},  # 1-6 guesses
                'current_streak': 0,
                'max_streak': 0
            }
        # Add streak tracking if not present (for legacy stats files)
        if 'current_streak' not in self.stats:
            self.stats['current_streak'] = 0
        if 'max_streak' not in self.stats:
            self.stats['max_streak'] = 0
        print(f"Stats loaded: {self.stats}")

    def save_stats(self):
        """Save statistics to file"""
        with open(self.stats_file, 'w') as f:
            json.dump(self.stats, f, indent=2)
        self.update_stats_display()

    def record_win(self, num_guesses):
        """Record a win in the statistics"""
        self.stats['win_distribution'][str(num_guesses)] += 1
        # Update streak
        self.stats['current_streak'] += 1
        if self.stats['current_streak'] > self.stats['max_streak']:
            self.stats['max_streak'] = self.stats['current_streak']
        self.save_stats()

    def record_loss(self):
        """Record a loss in the statistics"""
        # Reset current streak on loss
        self.stats['current_streak'] = 0
        self.save_stats()

    def select_random_word(self):
        """Select a random word based on selected difficulty"""
        difficulty = self.selected_difficulty.get()

        # Filter words by difficulty
        # Difficulty 1: commonality 10 (easiest)
        # Difficulty 10: commonality 1 (hardest)
        target_commonality = 11 - difficulty

        # Get words matching the target commonality, or close to it if none available
        matching_words = [w for w in self.words_data if w['commonality'] == target_commonality]

        # If no exact matches, get words within +/- 1 commonality
        if not matching_words:
            matching_words = [w for w in self.words_data
                            if abs(w['commonality'] - target_commonality) <= 1]

        if matching_words:
            selected = random.choice(matching_words)
            word = selected['word']
            actual_difficulty = selected['difficulty']
            print(f"Debug: Selected word '{word}' (commonality: {selected['commonality']}, difficulty: {actual_difficulty})")
            return word, actual_difficulty
        else:
            # Fallback to any random word
            selected = random.choice(self.words_data)
            return selected['word'], selected['difficulty']

    def select_and_set_word(self):
        """Select a word and update the current word difficulty"""
        self.target_word, self.current_word_difficulty = self.select_random_word()
        self.update_difficulty_display()

    def select_random_difficulty_word(self):
        """Select a word with completely random difficulty"""
        selected = random.choice(self.words_data)
        self.target_word = selected['word']
        self.current_word_difficulty = selected['difficulty']
        print(f"Debug: Random word '{self.target_word}' (commonality: {selected['commonality']}, difficulty: {self.current_word_difficulty})")
        self.update_difficulty_display()

    def create_widgets(self):
        """Create all UI elements with absolute positioning"""
        # Calculate positions based on window dimensions
        center_x = self.window_width // 2

        # Title - fixed position at top
        title = tk.Label(self.root, text="WURDLE", font=('Arial', 36, 'bold'),
                        bg=self.COLOR_BG, fg=self.COLOR_TEXT)
        title.place(x=center_x, y=int(self.window_height * 0.05), anchor='center')

        # Current word difficulty display
        self.current_difficulty_label = tk.Label(self.root, text="Current Word Difficulty: 5/10",
                                                font=('Arial', 16, 'bold'), bg=self.COLOR_BG, fg='#538d4e')
        self.current_difficulty_label.place(x=center_x, y=int(self.window_height * 0.12), anchor='center')

        # Create grid of letter boxes with absolute positioning
        # Calculate box dimensions and positions
        box_size = int(self.window_height * 0.08)  # Box size based on screen height
        box_spacing = int(self.window_height * 0.01)  # Spacing between boxes

        # Calculate total grid width and starting position
        grid_width = (box_size * self.word_length) + (box_spacing * (self.word_length - 1))
        grid_start_x = (self.window_width - grid_width) // 2
        grid_start_y = int(self.window_height * 0.18)  # Start position for grid

        self.boxes = []
        for row in range(self.max_guesses):
            row_boxes = []
            y_pos = grid_start_y + (row * (box_size + box_spacing))

            for col in range(self.word_length):
                x_pos = grid_start_x + (col * (box_size + box_spacing))

                box = tk.Label(self.root, text='', font=('Arial', 32, 'bold'),
                             width=2, height=1, bg=self.COLOR_EMPTY,
                             fg=self.COLOR_TEXT, relief='flat',
                             highlightbackground=self.COLOR_BORDER_EMPTY, highlightthickness=2)
                box.place(x=x_pos, y=y_pos, width=box_size, height=box_size)
                row_boxes.append(box)
            self.boxes.append(row_boxes)

        # Create keyboard with absolute positioning
        self.key_buttons = {}
        keyboard_rows = [
            ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P'],
            ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L'],
            ['ENTER', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', 'BACK']
        ]

        # Keyboard dimensions based on screen height
        key_width = int(self.window_height * 0.055)
        key_height = int(self.window_height * 0.065)
        key_spacing = int(self.window_height * 0.005)

        # Position keyboard with equal spacing above and below
        keyboard_y_start = int(self.window_height * 0.72)

        for row_idx, row in enumerate(keyboard_rows):
            # Calculate row width and starting position
            row_width = 0
            for key in row:
                if key in ['ENTER', 'BACK']:
                    row_width += int(key_width * 1.5)
                else:
                    row_width += key_width
                row_width += key_spacing
            row_width -= key_spacing  # Remove last spacing

            row_start_x = (self.window_width - row_width) // 2
            current_x = row_start_x
            current_y = keyboard_y_start + (row_idx * (key_height + key_spacing))

            for key in row:
                if key in ['ENTER', 'BACK']:
                    width = int(key_width * 1.5)
                    font_size = 10
                else:
                    width = key_width
                    font_size = 12

                btn = tk.Button(self.root, text=key, font=('Arial', font_size, 'bold'),
                              bg=self.COLOR_KEY_DEFAULT,
                              fg=self.COLOR_TEXT, relief='flat', bd=0,
                              command=lambda k=key: self.key_press(k))
                btn.place(x=current_x, y=current_y, width=width, height=key_height)

                current_x += width + key_spacing

                # Store all buttons including ENTER and BACK
                self.key_buttons[key] = btn

        # Bind keyboard events
        self.root.bind('<Key>', self.keyboard_input)

        # Buttons with absolute positioning
        button_width = int(self.window_height * 0.17)
        button_height = int(self.window_height * 0.04)
        button_spacing = int(self.window_height * 0.01)
        buttons_y = int(self.window_height * 0.94)

        # Calculate positions to center both buttons together
        total_buttons_width = (button_width * 2) + button_spacing
        buttons_start_x = (self.window_width - total_buttons_width) // 2

        # Question mark menu button (top right)
        menu_btn_size = int(self.window_height * 0.05)
        menu_btn_x = self.window_width - menu_btn_size - int(self.window_height * 0.02)
        menu_btn_y = int(self.window_height * 0.02)

        self.menu_btn = tk.Button(self.root, text="?", font=('Arial', 20, 'bold'),
                                 command=self.toggle_menu, bg='#3a3a3c', fg=self.COLOR_TEXT,
                                 relief='flat', bd=0)
        self.menu_btn.place(x=menu_btn_x, y=menu_btn_y, width=menu_btn_size, height=menu_btn_size)

        # Create menu popup (speech bubble style)
        self.create_menu_popup()
        self.menu_visible = False

        # Create result overlay (modal-like popup)
        self.create_result_overlay()

        # Create statistics overlay (modal-like popup)
        self.create_stats_overlay()

        # Track if stats are visible
        self.stats_visible = False

        # Create temporary message label (for error messages like "not in word list")
        self.temp_message = tk.Label(self.root, text="", font=('Arial', 14, 'bold'),
                                     bg='#e0e0e0', fg='#404040', relief='flat',
                                     borderwidth=0, padx=15, pady=8)
        self.temp_message.place(relx=0.5, rely=0.15, anchor='center')
        self.temp_message.place_forget()  # Hide initially
        self.temp_message_timer = None  # Track timer for auto-hide
        self.temp_message_fade_timer = None  # Track fade animation timer

        # Update stats display
        self.update_stats_display()

    def create_menu_popup(self):
        """Create the menu popup (speech bubble style)"""
        # Menu popup frame positioned near ? button
        self.menu_popup = tk.Frame(self.root, bg='#1a1a1b', relief='raised', borderwidth=2)
        self.menu_popup.place_forget()  # Hide initially

        # Button dimensions
        button_width = 130
        button_height = 35
        button_x = 15
        spacing = 5

        # New Game button
        new_game_btn = tk.Button(self.menu_popup, text="New Game", font=('Arial', 12),
                                command=self.new_game_from_menu, bg='#b59f3b', fg=self.COLOR_TEXT,
                                relief='flat', bd=0)
        new_game_btn.place(x=button_x, y=10, width=button_width, height=button_height)

        # Statistics button
        stats_btn = tk.Button(self.menu_popup, text="Statistics", font=('Arial', 12),
                             command=self.show_stats_from_menu, bg='#538d4e', fg=self.COLOR_TEXT,
                             relief='flat', bd=0)
        stats_btn.place(x=button_x, y=10 + button_height + spacing, width=button_width, height=button_height)

    def toggle_menu(self):
        """Toggle the menu popup visibility"""
        if self.menu_visible:
            self.menu_popup.place_forget()
            self.menu_visible = False
        else:
            # Position menu below and to the left of the ? button
            menu_btn_size = int(self.window_height * 0.05)
            menu_btn_x = self.window_width - menu_btn_size - int(self.window_height * 0.02)
            menu_btn_y = int(self.window_height * 0.02)

            # Position menu popup to the left of the ? button, aligned to its right edge
            menu_width = 160
            menu_height = 100
            menu_x = menu_btn_x + menu_btn_size - menu_width  # Align right edge with button right edge
            menu_y = menu_btn_y + menu_btn_size + 5  # Below the button

            self.menu_popup.place(x=menu_x, y=menu_y, width=menu_width, height=menu_height)
            self.menu_popup.lift()
            self.menu_visible = True

    def new_game_from_menu(self):
        """Start new game and hide menu"""
        self.menu_popup.place_forget()
        self.menu_visible = False
        self.new_game()

    def show_stats_from_menu(self):
        """Show stats and hide menu"""
        self.menu_popup.place_forget()
        self.menu_visible = False
        self.show_stats()

    def create_result_overlay(self):
        """Create the result message overlay popup"""
        # Result popup window (placed directly on root)
        self.result_popup = tk.Frame(self.root, bg='#1a1a1b', relief='raised', borderwidth=3)
        self.result_popup.place(relx=0.5, rely=0.4, anchor='center', width=450, height=250)
        self.result_popup.place_forget()  # Hide initially

        # Result message label
        self.result_label = tk.Label(self.result_popup, text="", font=('Arial', 18, 'bold'),
                                     bg='#1a1a1b', fg=self.COLOR_TEXT, wraplength=400, justify='center')
        self.result_label.pack(expand=True, pady=(20, 10))

        # Buttons frame in result popup
        result_buttons_frame = tk.Frame(self.result_popup, bg='#1a1a1b')
        result_buttons_frame.pack(pady=(0, 20))

        # New Game button in result popup
        new_game_result_btn = tk.Button(result_buttons_frame, text="New Game", font=('Arial', 12),
                                        command=self.new_game, bg='#b59f3b', fg=self.COLOR_TEXT,
                                        relief='flat', bd=0, padx=20, pady=8)
        new_game_result_btn.pack(side='left', padx=5)

        # Statistics button in result popup
        stats_result_btn = tk.Button(result_buttons_frame, text="Statistics", font=('Arial', 12),
                                     command=self.show_stats, bg='#538d4e', fg=self.COLOR_TEXT,
                                     relief='flat', bd=0, padx=20, pady=8)
        stats_result_btn.pack(side='left', padx=5)

    def create_stats_overlay(self):
        """Create the statistics overlay popup with NYT Wordle style"""
        # Stats popup window (placed directly on root, no background overlay)
        self.stats_popup = tk.Frame(self.root, bg='#1a1a1b', relief='raised', borderwidth=3)
        self.stats_popup.place(relx=0.5, rely=0.5, anchor='center', width=450, height=500)
        self.stats_popup.place_forget()  # Hide initially

        # Stats title with close button
        title_frame = tk.Frame(self.stats_popup, bg='#1a1a1b')
        title_frame.pack(fill='x', padx=20, pady=(20, 15))

        stats_title = tk.Label(title_frame, text="Statistics", font=('Arial', 20, 'bold'),
                              bg='#1a1a1b', fg=self.COLOR_TEXT)
        stats_title.pack(side='left')

        close_btn = tk.Button(title_frame, text="✕", font=('Arial', 16, 'bold'),
                             bg='#1a1a1b', fg=self.COLOR_TEXT, relief='flat',
                             command=self.hide_stats, cursor='hand2')
        close_btn.pack(side='right')

        # Stats numbers frame (4 columns: Played, Win %, Current Streak, Max Streak)
        numbers_frame = tk.Frame(self.stats_popup, bg='#1a1a1b')
        numbers_frame.pack(pady=10)

        # Create 4 stat columns
        self.played_value_label = tk.Label(numbers_frame, text="0", font=('Arial', 36, 'bold'),
                                           bg='#1a1a1b', fg=self.COLOR_TEXT)
        self.played_value_label.grid(row=0, column=0, padx=15)
        played_label = tk.Label(numbers_frame, text="Played", font=('Arial', 11),
                               bg='#1a1a1b', fg=self.COLOR_TEXT)
        played_label.grid(row=1, column=0, padx=15)

        self.win_pct_value_label = tk.Label(numbers_frame, text="0", font=('Arial', 36, 'bold'),
                                            bg='#1a1a1b', fg=self.COLOR_TEXT)
        self.win_pct_value_label.grid(row=0, column=1, padx=15)
        win_pct_label = tk.Label(numbers_frame, text="Win %", font=('Arial', 11),
                                bg='#1a1a1b', fg=self.COLOR_TEXT)
        win_pct_label.grid(row=1, column=1, padx=15)

        self.current_streak_label = tk.Label(numbers_frame, text="0", font=('Arial', 36, 'bold'),
                                             bg='#1a1a1b', fg=self.COLOR_TEXT)
        self.current_streak_label.grid(row=0, column=2, padx=15)
        current_label = tk.Label(numbers_frame, text="Current\nStreak", font=('Arial', 11),
                                bg='#1a1a1b', fg=self.COLOR_TEXT, justify='center')
        current_label.grid(row=1, column=2, padx=15)

        self.max_streak_label = tk.Label(numbers_frame, text="0", font=('Arial', 36, 'bold'),
                                         bg='#1a1a1b', fg=self.COLOR_TEXT)
        self.max_streak_label.grid(row=0, column=3, padx=15)
        max_label = tk.Label(numbers_frame, text="Max\nStreak", font=('Arial', 11),
                            bg='#1a1a1b', fg=self.COLOR_TEXT, justify='center')
        max_label.grid(row=1, column=3, padx=15)

        # Guess Distribution section
        dist_title = tk.Label(self.stats_popup, text="GUESS DISTRIBUTION", font=('Arial', 12, 'bold'),
                             bg='#1a1a1b', fg=self.COLOR_TEXT, anchor='w')
        dist_title.pack(pady=(20, 10), padx=20, anchor='w')

        # Distribution bars container
        dist_frame = tk.Frame(self.stats_popup, bg='#1a1a1b')
        dist_frame.pack(fill='x', padx=20, pady=10)

        # Distribution bars
        self.distribution_labels = {}
        for i in range(1, 7):
            row_frame = tk.Frame(dist_frame, bg='#1a1a1b')
            row_frame.pack(fill='x', pady=3)

            # Number label
            num_label = tk.Label(row_frame, text=str(i), font=('Arial', 12),
                                bg='#1a1a1b', fg=self.COLOR_TEXT, width=2, anchor='e')
            num_label.pack(side='left', padx=(0, 5))

            # Bar container
            bar_container = tk.Frame(row_frame, bg='#1a1a1b')
            bar_container.pack(side='left', fill='x', expand=True)

            # Bar frame
            bar_frame = tk.Frame(bar_container, bg=self.COLOR_ABSENT, height=20)
            bar_frame.pack(side='left', anchor='w')
            bar_frame.pack_propagate(False)

            # Count label inside bar
            count_label = tk.Label(bar_frame, text="0", font=('Arial', 11, 'bold'),
                                  bg=self.COLOR_ABSENT, fg=self.COLOR_TEXT, anchor='e', padx=5)
            count_label.pack(side='right')

            self.distribution_labels[i] = (bar_frame, count_label)

    def update_difficulty_display(self):
        """Update the current word difficulty display"""
        self.current_difficulty_label.config(text=f"Current Word Difficulty: {self.current_word_difficulty}/10")

    def update_stats_display(self):
        """Update the statistics display"""
        games = self.stats['games_played']
        # Calculate wins from win distribution
        wins = sum(self.stats['win_distribution'].values())
        win_pct = int((wins / games * 100)) if games > 0 else 0
        current_streak = self.stats['current_streak']
        max_streak = self.stats['max_streak']

        # Update the large number labels
        self.played_value_label.config(text=str(games))
        self.win_pct_value_label.config(text=str(win_pct))
        self.current_streak_label.config(text=str(current_streak))
        self.max_streak_label.config(text=str(max_streak))

        # Update win distribution bars
        # Maximum bar width - shortened to not extend too far
        max_bar_width = 320

        # Find the maximum count in the distribution for normalization
        max_count = max(self.stats['win_distribution'].values()) if any(self.stats['win_distribution'].values()) else 1

        for i in range(1, 7):
            count = self.stats['win_distribution'][str(i)]
            bar_frame, count_label = self.distribution_labels[i]

            # Calculate bar width normalized to the maximum count
            # This way the tallest bar is always full width, making the histogram more readable
            if count > 0:
                # Normalize to max count so the tallest bar spans full width
                percentage = count / max_count
                width = max(40, int(max_bar_width * percentage))
            else:
                width = 40 if count > 0 else 0

            bar_frame.config(width=width, bg=self.COLOR_CORRECT if count > 0 else self.COLOR_ABSENT)
            count_label.config(text=str(count), bg=self.COLOR_CORRECT if count > 0 else self.COLOR_ABSENT)

    def show_result(self, message, color):
        """Show result message in the GUI"""
        self.result_label.config(text=message, fg=color)
        self.result_popup.lift()  # Bring to front
        self.result_popup.place(relx=0.5, rely=0.4, anchor='center', width=450, height=250)

    def toggle_stats(self):
        """Toggle the visibility of statistics"""
        if self.stats_visible:
            self.hide_stats()
        else:
            self.show_stats()

    def show_stats(self):
        """Show the statistics popup"""
        self.update_stats_display()
        self.stats_popup.lift()  # Bring to front
        self.stats_popup.place(relx=0.5, rely=0.5, anchor='center', width=450, height=500)
        self.stats_visible = True

    def hide_stats(self):
        """Hide the statistics popup"""
        self.stats_popup.place_forget()
        self.stats_visible = False

    def hide_result(self):
        """Hide the result popup"""
        self.result_popup.place_forget()

    def show_temp_message(self, message, duration=2500):
        """Show a temporary message popup that auto-hides after duration (in milliseconds)"""
        # Cancel any existing timers
        if self.temp_message_timer:
            self.root.after_cancel(self.temp_message_timer)
        if self.temp_message_fade_timer:
            self.root.after_cancel(self.temp_message_fade_timer)

        # Reset to full opacity (grey background)
        self.temp_message.config(text=message, bg='#e0e0e0', fg='#404040')
        self.temp_message.lift()
        self.temp_message.place(relx=0.5, rely=0.15, anchor='center')

        # Schedule fade-out to start after duration
        self.temp_message_timer = self.root.after(duration, self.start_fade_out)

    def start_fade_out(self):
        """Start the fade-out animation"""
        # Fade sequence: gradually blend grey to dark background
        fade_sequence = [
            ('#e0e0e0', '#404040'),  # Start (grey bg, dark grey text)
            ('#808080', '#505050'),
            ('#606060', '#606060'),
            ('#404040', '#707070'),
            ('#303030', '#808080'),
            ('#202020', '#909090'),
        ]
        self.animate_fade(0, fade_sequence)

    def animate_fade(self, index, fade_sequence):
        """Animate the fade-out effect by gradually changing colors"""
        if index < len(fade_sequence):
            bg_color, fg_color = fade_sequence[index]
            self.temp_message.config(bg=bg_color, fg=fg_color)
            # Schedule next fade step
            self.temp_message_fade_timer = self.root.after(50, lambda: self.animate_fade(index + 1, fade_sequence))
        else:
            # Fade complete, hide the message
            self.hide_temp_message()

    def hide_temp_message(self):
        """Hide the temporary message popup"""
        self.temp_message.place_forget()
        self.temp_message_timer = None
        self.temp_message_fade_timer = None

    def random_word(self):
        """Start a new game with a random word from any difficulty"""
        self.stats['games_played'] += 1
        self.save_stats()
        self.select_random_difficulty_word()
        self.reset_game_state()

    def key_press(self, key):
        """Handle on-screen keyboard button press"""
        if self.game_over or self.animating:
            return

        if key == 'ENTER':
            self.submit_guess()
        elif key == 'BACK':
            self.delete_letter()
        else:
            self.add_letter(key.lower())

    def keyboard_input(self, event):
        """Handle physical keyboard input"""
        # Handle ESC key to close popups
        if event.keysym == 'Escape':
            if self.stats_visible:
                self.hide_stats()
            else:
                self.hide_result()
            return

        if self.game_over or self.animating:
            return

        key = event.char.lower()

        if event.keysym == 'Return':
            self.submit_guess()
        elif event.keysym == 'BackSpace':
            self.delete_letter()
        elif key.isalpha() and len(key) == 1:
            self.add_letter(key)

    def add_letter(self, letter):
        """Add a letter to the current guess"""
        if self.current_letter < self.word_length and self.current_guess < self.max_guesses:
            self.guesses[self.current_guess] = self.guesses[self.current_guess] + letter
            self.boxes[self.current_guess][self.current_letter].config(
                text=letter.upper(),
                bg=self.COLOR_EMPTY,
                highlightbackground=self.COLOR_BORDER_EMPTY,
                highlightthickness=2
            )
            self.current_letter += 1

    def delete_letter(self):
        """Delete the last letter from current guess"""
        if self.current_letter > 0:
            self.current_letter -= 1
            self.guesses[self.current_guess] = self.guesses[self.current_guess][:-1]
            self.boxes[self.current_guess][self.current_letter].config(
                text='',
                bg=self.COLOR_EMPTY,
                highlightbackground=self.COLOR_BORDER_EMPTY,
                highlightthickness=2
            )

    def submit_guess(self):
        """Submit the current guess"""
        if self.current_letter < self.word_length:
            return

        guess = self.guesses[self.current_guess]

        # Check if word has already been guessed
        if guess in self.submitted_guesses:
            self.shake_row(self.current_guess)
            self.show_temp_message("Already guessed")
            return

        # Check if word is in list
        if guess not in self.word_list:
            self.shake_row(self.current_guess)
            self.show_temp_message("Not in word list")
            return

        # Add to submitted guesses
        self.submitted_guesses.append(guess)

        # Check letters and update colors
        self.check_guess(guess)

        # Check win condition
        if guess == self.target_word:
            self.game_over = True
            num_tries = self.current_guess + 1
            self.record_win(num_tries)
            # Wait for all flip animations to complete before showing results
            self.root.after(2000, lambda: self.show_result(
                f"🎉 You Win! 🎉\nYou guessed '{self.target_word.upper()}' in {num_tries} tries!\nDifficulty: {self.current_word_difficulty}/10",
                '#6aaa64'))
            # Show statistics at the same time (will appear on top)
            self.root.after(2000, self.show_stats)
            return

        # Move to next guess
        self.current_guess += 1
        self.current_letter = 0

        # Check lose condition
        if self.current_guess >= self.max_guesses:
            self.game_over = True
            self.record_loss()
            # Wait for all flip animations to complete before showing results
            self.root.after(2000, lambda: self.show_result(
                f"Game Over!\nThe word was: '{self.target_word.upper()}'\nDifficulty: {self.current_word_difficulty}/10",
                '#787c7e'))
            # Show statistics at the same time (will appear on top)
            self.root.after(2000, self.show_stats)

    def shake_row(self, row):
        """Animate a gentle shake effect on the specified row to indicate an error"""
        # Gentle shake offsets (pixels left/right)
        shake_offsets = [8, -8, 6, -6, 4, -4, 2, -2, 0]

        # Store original positions
        box_size = int(self.window_height * 0.08)
        box_spacing = int(self.window_height * 0.01)
        grid_width = (box_size * self.word_length) + (box_spacing * (self.word_length - 1))
        grid_start_x = (self.window_width - grid_width) // 2
        grid_start_y = int(self.window_height * 0.18)
        y_pos = grid_start_y + (row * (box_size + box_spacing))

        def animate_shake(index):
            if index < len(shake_offsets):
                offset = shake_offsets[index]
                # Move each box in the row by the offset
                for col in range(self.word_length):
                    x_pos = grid_start_x + (col * (box_size + box_spacing)) + offset
                    self.boxes[row][col].place(x=x_pos, y=y_pos, width=box_size, height=box_size)
                # Schedule next shake step
                self.root.after(50, lambda: animate_shake(index + 1))

        # Start animation
        animate_shake(0)

    def check_guess(self, guess):
        """Check the guess and update box colors"""
        target_letters = list(self.target_word)
        guess_letters = list(guess)
        colors = [self.COLOR_ABSENT] * self.word_length
        current_row = self.current_guess  # Capture the current row before it changes

        # First pass: Mark correct positions (green)
        for i in range(self.word_length):
            if guess_letters[i] == target_letters[i]:
                colors[i] = self.COLOR_CORRECT
                target_letters[i] = None  # Mark as used

        # Second pass: Mark present but wrong position (yellow)
        for i in range(self.word_length):
            if colors[i] == self.COLOR_ABSENT:  # Not already marked green
                if guess_letters[i] in target_letters:
                    colors[i] = self.COLOR_PRESENT
                    # Remove first occurrence
                    target_letters[target_letters.index(guess_letters[i])] = None

        # Block input during animation
        self.animating = True

        # Update box colors with flip animation effect
        for i in range(self.word_length):
            self.root.after(i * 280, lambda idx=i, col=colors[i], letter=guess_letters[i], row=current_row:
                          self.flip_box(row, idx, col, letter))

        # Unblock input after all animations complete
        # Animation time: (word_length - 1) * 280ms stagger + ~280ms for last flip (20 frames * 2 * 7ms)
        animation_duration = (self.word_length - 1) * 280 + 320
        self.root.after(animation_duration, lambda: setattr(self, 'animating', False))

    def flip_box(self, row, col, color, letter):
        """Animate a vertical flip effect on a box"""
        # Get box dimensions and position
        box_size = int(self.window_height * 0.08)
        box_spacing = int(self.window_height * 0.01)
        grid_width = (box_size * self.word_length) + (box_spacing * (self.word_length - 1))
        grid_start_x = (self.window_width - grid_width) // 2
        grid_start_y = int(self.window_height * 0.18)

        x_pos = grid_start_x + (col * (box_size + box_spacing))
        y_pos = grid_start_y + (row * (box_size + box_spacing))
        center_y = y_pos + (box_size // 2)

        # Animation frames: shrink heights (percentage of original) - smoother with more frames
        shrink_frames = [1.0, 0.95, 0.9, 0.85, 0.8, 0.75, 0.7, 0.65, 0.6, 0.55, 0.5, 0.45, 0.4, 0.35, 0.3, 0.25, 0.2, 0.15, 0.1, 0.05]
        expand_frames = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0]

        # Create an image of the letter using PIL
        img_width = box_size
        img_height = box_size

        # Create base image with transparent background
        base_img = Image.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(base_img)

        # Try to load a bold TrueType font, fall back to default if not available
        # Using size 42 to better match the tkinter font size of 32 bold
        try:
            font = ImageFont.truetype("arialbd.ttf", 42)
        except:
            try:
                font = ImageFont.truetype("Arial Bold.ttf", 42)
            except:
                try:
                    font = ImageFont.truetype("arial.ttf", 42)
                except:
                    font = ImageFont.load_default()

        # Get text bounding box to center it
        text = letter.upper()
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        # Calculate position to center the text
        text_x = (img_width - text_width) // 2 - bbox[0]
        text_y = (img_height - text_height) // 2 - bbox[1]

        # Draw white text on the image
        draw.text((text_x, text_y), text, fill='white', font=font)

        # Keep reference to prevent garbage collection
        self._flip_images = []

        def animate_shrink(frame_idx):
            if frame_idx < len(shrink_frames):
                height_factor = shrink_frames[frame_idx]
                new_height = int(box_size * height_factor)
                new_y = center_y - (new_height // 2)

                # Resize image: keep width same, scale height only
                scaled_height = max(1, int(img_height * height_factor))
                scaled_img = base_img.resize((img_width, scaled_height), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(scaled_img)
                self._flip_images.append(photo)  # Keep reference

                # Update box with scaled image
                self.boxes[row][col].config(image=photo, text='')
                self.boxes[row][col].image = photo  # Keep reference
                self.boxes[row][col].place(x=x_pos, y=new_y, width=box_size, height=new_height)
                self.root.after(7, lambda: animate_shrink(frame_idx + 1))
            else:
                # Midpoint - change color
                self.boxes[row][col].config(bg=color, fg='white', highlightthickness=0, image='', text='')
                self.update_keyboard_color(letter, color)

                # Create new image with the new background color
                # Convert hex color to RGB
                r = int(color[1:3], 16)
                g = int(color[3:5], 16)
                b = int(color[5:7], 16)
                expand_img = Image.new('RGBA', (img_width, img_height), (r, g, b, 255))
                draw_expand = ImageDraw.Draw(expand_img)
                draw_expand.text((text_x, text_y), text, fill='white', font=font)

                animate_expand(0, expand_img)

        def animate_expand(frame_idx, expand_img):
            if frame_idx < len(expand_frames):
                height_factor = expand_frames[frame_idx]
                new_height = int(box_size * height_factor)
                new_y = center_y - (new_height // 2)

                # Resize image: keep width same, scale height only
                scaled_height = max(1, int(img_height * height_factor))
                scaled_img = expand_img.resize((img_width, scaled_height), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(scaled_img)
                self._flip_images.append(photo)  # Keep reference

                # Update box with scaled image
                self.boxes[row][col].config(image=photo, text='', bg=color)
                self.boxes[row][col].image = photo  # Keep reference
                self.boxes[row][col].place(x=x_pos, y=new_y, width=box_size, height=new_height)
                self.root.after(7, lambda: animate_expand(frame_idx + 1, expand_img))
            else:
                # Restore original text-based label
                self.boxes[row][col].config(image='', text=letter.upper(), font=('Arial', 32, 'bold'))
                self.boxes[row][col].image = None
                self._flip_images.clear()

        animate_shrink(0)

    def update_keyboard_color(self, letter, color):
        """Update keyboard key color"""
        letter_upper = letter.upper()
        if letter_upper in self.key_buttons and letter_upper not in ['ENTER', 'BACK']:
            current_color = self.letter_states.get(letter_upper, None)

            # Priority: Green > Yellow > Gray
            if color == self.COLOR_CORRECT:
                self.letter_states[letter_upper] = color
                self.key_buttons[letter_upper].config(bg=color, fg='white')
            elif color == self.COLOR_PRESENT and current_color != self.COLOR_CORRECT:
                self.letter_states[letter_upper] = color
                self.key_buttons[letter_upper].config(bg=color, fg='white')
            elif color == self.COLOR_ABSENT and current_color not in [self.COLOR_CORRECT, self.COLOR_PRESENT]:
                self.letter_states[letter_upper] = color
                self.key_buttons[letter_upper].config(bg=color, fg='white')

    def reset_game_state(self):
        """Reset the game board and state"""
        self.current_guess = 0
        self.current_letter = 0
        self.game_over = False
        self.animating = False
        self.guesses = [''] * self.max_guesses
        self.submitted_guesses = []
        self.letter_states = {}

        # Clear and hide result message
        self.result_label.config(text='', fg=self.COLOR_TEXT)
        self.result_popup.place_forget()

        # Reset all boxes
        for row in range(self.max_guesses):
            for col in range(self.word_length):
                self.boxes[row][col].config(
                    text='',
                    bg=self.COLOR_EMPTY,
                    fg=self.COLOR_TEXT,
                    highlightbackground=self.COLOR_BORDER_EMPTY,
                    highlightthickness=2
                )

        # Reset keyboard
        for key, btn in self.key_buttons.items():
            # Don't reset ENTER and BACK button colors
            if key not in ['ENTER', 'BACK']:
                btn.config(bg=self.COLOR_KEY_DEFAULT, fg=self.COLOR_TEXT)

    def new_game(self):
        """Start a new game with a random word"""
        self.stats['games_played'] += 1
        self.save_stats()
        self.select_random_difficulty_word()
        self.reset_game_state()

def main():
    root = tk.Tk()
    game = WordleGame(root)
    root.mainloop()

if __name__ == "__main__":
    main()
