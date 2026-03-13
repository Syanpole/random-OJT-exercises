import tkinter as tk
from tkinter import messagebox
import copy

class SokobanGame:
    def __init__(self, root):
        self.root = root
        self.root.title("🎮 Sokoban - Push the Boxes!")
        self.root.resizable(False, False)
        
        # Game constants
        self.CELL_SIZE = 50
        self.COLORS = {
            'wall': '#34495E',
            'floor': '#ECF0F1',
            'box': '#E67E22',
            'target': '#3498DB',
            'player': '#E74C3C',
            'box_on_target': '#27AE60',
            'player_on_target': '#C0392B'
        }
        
        # Game symbols
        self.WALL = '#'
        self.FLOOR = ' '
        self.PLAYER = '@'
        self.BOX = '$'
        self.TARGET = '.'
        self.BOX_ON_TARGET = '*'
        self.PLAYER_ON_TARGET = '+'
        
        # Level definitions - Classic Sokoban levels
        self.levels = [
            # Level 1 - Easy
            [
                "########",
                "#      #",
                "#  $.  #",
                "# $.@  #",
                "#  $.  #",
                "#      #",
                "########"
            ],
            # Level 2 - Medium
            [
                "  ######",
                "###    #",
                "#  .$$ #",
                "# #. $ #",
                "#  .#@ #",
                "#   $  #",
                "########"
            ],
            # Level 3 - Medium
            [
                "########",
                "#   .  #",
                "# $$@$ #",
                "# . . .#",
                "#  $   #",
                "#      #",
                "########"
            ],
            # Level 4 - Harder
            [
                " ########",
                "##      #",
                "#  #$$$ #",
                "# #  $  #",
                "#  ..#@##",
                "# #..   #",
                "#       #",
                "#########"
            ],
            # Level 5 - Challenge
            [
                "########",
                "#      #",
                "#  $$  #",
                "# *..* #",
                "# $..$ #",
                "# $..$ #",
                "#  @   #",
                "#      #",
                "########"
            ]
        ]
        
        self.current_level = 0
        self.moves = 0
        self.pushes = 0
        self.move_history = []
        
        self.setup_ui()
        self.load_level(self.current_level)
        
        # Key bindings
        self.root.bind('<Up>', lambda e: self.move_player(0, -1))
        self.root.bind('<Down>', lambda e: self.move_player(0, 1))
        self.root.bind('<Left>', lambda e: self.move_player(-1, 0))
        self.root.bind('<Right>', lambda e: self.move_player(1, 0))
        self.root.bind('w', lambda e: self.move_player(0, -1))
        self.root.bind('s', lambda e: self.move_player(0, 1))
        self.root.bind('a', lambda e: self.move_player(-1, 0))
        self.root.bind('d', lambda e: self.move_player(1, 0))
        self.root.bind('r', lambda e: self.reset_level())
        self.root.bind('u', lambda e: self.undo_move())
        self.root.bind('<Escape>', lambda e: self.root.quit())
    
    def setup_ui(self):
        """Setup the user interface"""
        # Header frame
        header_frame = tk.Frame(self.root, bg='#2C3E50', padx=20, pady=15)
        header_frame.pack(fill='x')
        
        # Title
        title_label = tk.Label(
            header_frame,
            text="🎮 SOKOBAN",
            font=('Arial', 24, 'bold'),
            bg='#2C3E50',
            fg='#ECF0F1'
        )
        title_label.pack()
        
        # Stats frame
        stats_frame = tk.Frame(self.root, bg='#34495E', padx=20, pady=10)
        stats_frame.pack(fill='x')
        
        # Level info
        self.level_label = tk.Label(
            stats_frame,
            text="Level: 1",
            font=('Arial', 14, 'bold'),
            bg='#34495E',
            fg='#E74C3C'
        )
        self.level_label.pack(side='left', padx=10)
        
        # Moves counter
        self.moves_label = tk.Label(
            stats_frame,
            text="Moves: 0",
            font=('Arial', 14),
            bg='#34495E',
            fg='#ECF0F1'
        )
        self.moves_label.pack(side='left', padx=10)
        
        # Pushes counter
        self.pushes_label = tk.Label(
            stats_frame,
            text="Pushes: 0",
            font=('Arial', 14),
            bg='#34495E',
            fg='#ECF0F1'
        )
        self.pushes_label.pack(side='left', padx=10)
        
        # Game canvas
        self.canvas = tk.Canvas(
            self.root,
            bg='#BDC3C7',
            highlightthickness=0
        )
        self.canvas.pack(padx=20, pady=20)
        
        # Control buttons frame
        control_frame = tk.Frame(self.root, bg='#34495E', padx=20, pady=15)
        control_frame.pack(fill='x')
        
        # Buttons
        button_config = {
            'font': ('Arial', 11, 'bold'),
            'bg': '#3498DB',
            'fg': 'white',
            'activebackground': '#2980B9',
            'activeforeground': 'white',
            'relief': 'raised',
            'bd': 3,
            'cursor': 'hand2',
            'padx': 15,
            'pady': 8
        }
        
        tk.Button(
            control_frame,
            text="↺ Reset (R)",
            command=self.reset_level,
            **button_config
        ).pack(side='left', padx=5)
        
        button_config_undo = button_config.copy()
        button_config_undo['bg'] = '#9B59B6'
        button_config_undo['activebackground'] = '#8E44AD'
        
        tk.Button(
            control_frame,
            text="↶ Undo (U)",
            command=self.undo_move,
            **button_config_undo
        ).pack(side='left', padx=5)
        
        button_config_next = button_config.copy()
        button_config_next['bg'] = '#27AE60'
        button_config_next['activebackground'] = '#229954'
        
        tk.Button(
            control_frame,
            text="Next Level →",
            command=self.next_level,
            **button_config_next
        ).pack(side='left', padx=5)
        
        button_config_prev = button_config.copy()
        button_config_prev['bg'] = '#E67E22'
        button_config_prev['activebackground'] = '#D35400'
        
        tk.Button(
            control_frame,
            text="← Prev Level",
            command=self.prev_level,
            **button_config_prev
        ).pack(side='left', padx=5)
        
        button_config_exit = button_config.copy()
        button_config_exit['bg'] = '#E74C3C'
        button_config_exit['activebackground'] = '#C0392B'
        
        tk.Button(
            control_frame,
            text="✕ Exit",
            command=self.root.quit,
            **button_config_exit
        ).pack(side='right', padx=5)
        
        # Instructions
        instructions_frame = tk.Frame(self.root, bg='#2C3E50', padx=20, pady=15)
        instructions_frame.pack(fill='x')
        
        instructions = "🎯 Push all boxes ($) to targets (•) | Arrow Keys / WASD to move | R: Reset | U: Undo"
        tk.Label(
            instructions_frame,
            text=instructions,
            font=('Arial', 10),
            bg='#2C3E50',
            fg='#BDC3C7',
            wraplength=600
        ).pack()
    
    def load_level(self, level_num):
        """Load a specific level"""
        if 0 <= level_num < len(self.levels):
            self.current_level = level_num
            self.level_data = [list(row) for row in self.levels[level_num]]
            self.initial_state = copy.deepcopy(self.level_data)
            self.moves = 0
            self.pushes = 0
            self.move_history = []
            
            # Find player position and count targets
            self.player_pos = None
            self.targets = []
            for y, row in enumerate(self.level_data):
                for x, cell in enumerate(row):
                    if cell == self.PLAYER or cell == self.PLAYER_ON_TARGET:
                        self.player_pos = (x, y)
                    if cell == self.TARGET or cell == self.PLAYER_ON_TARGET or cell == self.BOX_ON_TARGET:
                        self.targets.append((x, y))
            
            # Update canvas size
            self.height = len(self.level_data)
            self.width = max(len(row) for row in self.level_data)
            self.canvas.config(
                width=self.width * self.CELL_SIZE,
                height=self.height * self.CELL_SIZE
            )
            
            self.update_display()
    
    def draw_level(self):
        """Draw the current level state"""
        self.canvas.delete('all')
        
        for y, row in enumerate(self.level_data):
            for x, cell in enumerate(row):
                x1 = x * self.CELL_SIZE
                y1 = y * self.CELL_SIZE
                x2 = x1 + self.CELL_SIZE
                y2 = y1 + self.CELL_SIZE
                
                # Draw floor or target first
                if (x, y) in self.targets:
                    self.canvas.create_rectangle(
                        x1, y1, x2, y2,
                        fill=self.COLORS['target'],
                        outline='#2980B9',
                        width=2
                    )
                    # Draw target symbol
                    center_x = x1 + self.CELL_SIZE // 2
                    center_y = y1 + self.CELL_SIZE // 2
                    self.canvas.create_oval(
                        center_x - 8, center_y - 8,
                        center_x + 8, center_y + 8,
                        fill='#2980B9',
                        outline='#21618C',
                        width=2
                    )
                else:
                    self.canvas.create_rectangle(
                        x1, y1, x2, y2,
                        fill=self.COLORS['floor'],
                        outline='#BDC3C7'
                    )
                
                # Draw objects
                if cell == self.WALL:
                    self.canvas.create_rectangle(
                        x1, y1, x2, y2,
                        fill=self.COLORS['wall'],
                        outline='#2C3E50',
                        width=2
                    )
                    # Add brick pattern
                    self.canvas.create_line(x1, y1 + self.CELL_SIZE // 2, x2, y1 + self.CELL_SIZE // 2, fill='#2C3E50', width=2)
                
                elif cell == self.BOX:
                    # Draw box
                    margin = 5
                    self.canvas.create_rectangle(
                        x1 + margin, y1 + margin,
                        x2 - margin, y2 - margin,
                        fill=self.COLORS['box'],
                        outline='#D35400',
                        width=3
                    )
                    # Draw X on box
                    self.canvas.create_line(
                        x1 + margin + 5, y1 + margin + 5,
                        x2 - margin - 5, y2 - margin - 5,
                        fill='#D35400',
                        width=2
                    )
                    self.canvas.create_line(
                        x2 - margin - 5, y1 + margin + 5,
                        x1 + margin + 5, y2 - margin - 5,
                        fill='#D35400',
                        width=2
                    )
                
                elif cell == self.BOX_ON_TARGET:
                    # Draw box on target (different color)
                    margin = 5
                    self.canvas.create_rectangle(
                        x1 + margin, y1 + margin,
                        x2 - margin, y2 - margin,
                        fill=self.COLORS['box_on_target'],
                        outline='#1E8449',
                        width=3
                    )
                    # Draw checkmark
                    center_x = x1 + self.CELL_SIZE // 2
                    center_y = y1 + self.CELL_SIZE // 2
                    self.canvas.create_text(
                        center_x, center_y,
                        text="✓",
                        font=('Arial', 24, 'bold'),
                        fill='white'
                    )
                
                elif cell == self.PLAYER or cell == self.PLAYER_ON_TARGET:
                    # Draw player
                    center_x = x1 + self.CELL_SIZE // 2
                    center_y = y1 + self.CELL_SIZE // 2
                    radius = self.CELL_SIZE // 3
                    
                    # Player body
                    self.canvas.create_oval(
                        center_x - radius, center_y - radius,
                        center_x + radius, center_y + radius,
                        fill=self.COLORS['player'],
                        outline='#C0392B',
                        width=3
                    )
                    
                    # Player face
                    eye_offset = radius // 3
                    eye_size = 3
                    # Eyes
                    self.canvas.create_oval(
                        center_x - eye_offset - eye_size, center_y - eye_offset - eye_size,
                        center_x - eye_offset + eye_size, center_y - eye_offset + eye_size,
                        fill='white'
                    )
                    self.canvas.create_oval(
                        center_x + eye_offset - eye_size, center_y - eye_offset - eye_size,
                        center_x + eye_offset + eye_size, center_y - eye_offset + eye_size,
                        fill='white'
                    )
    
    def move_player(self, dx, dy):
        """Move the player in the specified direction"""
        if not self.player_pos:
            return
        
        x, y = self.player_pos
        new_x, new_y = x + dx, y + dy
        
        # Check bounds
        if not (0 <= new_y < len(self.level_data) and 0 <= new_x < len(self.level_data[new_y])):
            return
        
        target_cell = self.level_data[new_y][new_x]
        
        # Can't move into walls
        if target_cell == self.WALL:
            return
        
        # Save state for undo
        state_backup = copy.deepcopy(self.level_data)
        
        # Check if pushing a box
        if target_cell in [self.BOX, self.BOX_ON_TARGET]:
            # Check the cell beyond the box
            beyond_x, beyond_y = new_x + dx, new_y + dy
            
            if not (0 <= beyond_y < len(self.level_data) and 0 <= beyond_x < len(self.level_data[beyond_y])):
                return
            
            beyond_cell = self.level_data[beyond_y][beyond_x]
            
            # Can only push if the space beyond is empty or a target
            if beyond_cell not in [self.FLOOR, self.TARGET]:
                return
            
            # Move the box
            if beyond_cell == self.TARGET:
                self.level_data[beyond_y][beyond_x] = self.BOX_ON_TARGET
            else:
                self.level_data[beyond_y][beyond_x] = self.BOX
            
            # Update the cell where the box was
            if target_cell == self.BOX_ON_TARGET:
                self.level_data[new_y][new_x] = self.PLAYER_ON_TARGET
            else:
                self.level_data[new_y][new_x] = self.PLAYER
            
            self.pushes += 1
        else:
            # Just move player
            if target_cell == self.TARGET:
                self.level_data[new_y][new_x] = self.PLAYER_ON_TARGET
            else:
                self.level_data[new_y][new_x] = self.PLAYER
        
        # Update old position
        old_cell = self.level_data[y][x]
        if old_cell == self.PLAYER_ON_TARGET:
            self.level_data[y][x] = self.TARGET
        else:
            self.level_data[y][x] = self.FLOOR
        
        # Update player position
        self.player_pos = (new_x, new_y)
        self.moves += 1
        
        # Save state for undo
        self.move_history.append(state_backup)
        
        self.update_display()
        self.check_win()
    
    def undo_move(self):
        """Undo the last move"""
        if not self.move_history:
            return
        
        self.level_data = self.move_history.pop()
        self.moves = max(0, self.moves - 1)
        
        # Recalculate pushes
        self.pushes = 0
        for state in self.move_history:
            # Count box movements (simplified)
            pass
        
        # Find player position
        for y, row in enumerate(self.level_data):
            for x, cell in enumerate(row):
                if cell == self.PLAYER or cell == self.PLAYER_ON_TARGET:
                    self.player_pos = (x, y)
        
        self.update_display()
    
    def reset_level(self):
        """Reset the current level"""
        self.level_data = copy.deepcopy(self.initial_state)
        self.moves = 0
        self.pushes = 0
        self.move_history = []
        
        # Find player position
        for y, row in enumerate(self.level_data):
            for x, cell in enumerate(row):
                if cell == self.PLAYER or cell == self.PLAYER_ON_TARGET:
                    self.player_pos = (x, y)
        
        self.update_display()
    
    def check_win(self):
        """Check if the level is completed"""
        # Count boxes on targets
        boxes_on_targets = 0
        for y, row in enumerate(self.level_data):
            for x, cell in enumerate(row):
                if cell == self.BOX_ON_TARGET:
                    boxes_on_targets += 1
        
        # Win if all targets have boxes
        if boxes_on_targets == len(self.targets):
            result = messagebox.askquestion(
                "🎉 Level Complete!",
                f"Congratulations! You completed Level {self.current_level + 1}!\n\n"
                f"Moves: {self.moves}\n"
                f"Pushes: {self.pushes}\n\n"
                f"Go to next level?",
                icon='info'
            )
            if result == 'yes':
                self.next_level()
    
    def next_level(self):
        """Load the next level"""
        if self.current_level < len(self.levels) - 1:
            self.load_level(self.current_level + 1)
        else:
            messagebox.showinfo(
                "🎊 All Levels Complete!",
                "Congratulations! You've completed all levels!\n\n"
                "The game will restart from Level 1."
            )
            self.load_level(0)
    
    def prev_level(self):
        """Load the previous level"""
        if self.current_level > 0:
            self.load_level(self.current_level - 1)
        else:
            messagebox.showinfo("Info", "This is the first level!")
    
    def update_display(self):
        """Update the display with current game state"""
        self.draw_level()
        self.level_label.config(text=f"Level: {self.current_level + 1}/{len(self.levels)}")
        self.moves_label.config(text=f"Moves: {self.moves}")
        self.pushes_label.config(text=f"Pushes: {self.pushes}")


def main():
    root = tk.Tk()
    game = SokobanGame(root)
    root.mainloop()


if __name__ == "__main__":
    main()
