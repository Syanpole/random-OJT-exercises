import customtkinter as ctk
from tkinter import messagebox
import random
import copy

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class SudokuGame:
    def __init__(self, root):
        self.root = root
        self.root.title("🎮 Sudoku Pro - Modern Puzzle Game")
        self.root.geometry("950x1000")
        self.root.minsize(900, 950)
        
        # Modern color scheme
        self.colors = {
            'primary': '#6366F1',
            'secondary': '#8B5CF6',
            'success': '#10B981',
            'danger': '#EF4444',
            'warning': '#F59E0B',
            'info': '#3B82F6',
            'dark_bg': '#1E1E2E',
            'card_dark': '#2A2A3E',
            'cell_bg': '#252535',
            'cell_fixed': '#3F3F55',
            'cell_selected': '#6366F1',
            'cell_error': '#EF4444',
        }
        
        # Game state
        self.board = [[0] * 9 for _ in range(9)]
        self.solution = [[0] * 9 for _ in range(9)]
        self.fixed_cells = [[False] * 9 for _ in range(9)]
        self.selected_cell = None
        self.cell_entries = [[None] * 9 for _ in range(9)]
        self.mistakes = 0
        self.max_mistakes = 3
        
        # Predefined puzzles (easy, medium, hard)
        self.puzzles = {
            'easy': [
                [5, 3, 0, 0, 7, 0, 0, 0, 0],
                [6, 0, 0, 1, 9, 5, 0, 0, 0],
                [0, 9, 8, 0, 0, 0, 0, 6, 0],
                [8, 0, 0, 0, 6, 0, 0, 0, 3],
                [4, 0, 0, 8, 0, 3, 0, 0, 1],
                [7, 0, 0, 0, 2, 0, 0, 0, 6],
                [0, 6, 0, 0, 0, 0, 2, 8, 0],
                [0, 0, 0, 4, 1, 9, 0, 0, 5],
                [0, 0, 0, 0, 8, 0, 0, 7, 9]
            ],
            'medium': [
                [0, 0, 0, 6, 0, 0, 4, 0, 0],
                [7, 0, 0, 0, 0, 3, 6, 0, 0],
                [0, 0, 0, 0, 9, 1, 0, 8, 0],
                [0, 0, 0, 0, 0, 0, 0, 0, 0],
                [0, 5, 0, 1, 8, 0, 0, 0, 3],
                [0, 0, 0, 3, 0, 6, 0, 4, 5],
                [0, 4, 0, 2, 0, 0, 0, 6, 0],
                [9, 0, 3, 0, 0, 0, 0, 0, 0],
                [0, 2, 0, 0, 0, 0, 1, 0, 0]
            ],
            'hard': [
                [0, 0, 0, 0, 0, 0, 0, 0, 0],
                [0, 0, 0, 0, 0, 3, 0, 8, 5],
                [0, 0, 1, 0, 2, 0, 0, 0, 0],
                [0, 0, 0, 5, 0, 7, 0, 0, 0],
                [0, 0, 4, 0, 0, 0, 1, 0, 0],
                [0, 9, 0, 0, 0, 0, 0, 0, 0],
                [5, 0, 0, 0, 0, 0, 0, 7, 3],
                [0, 0, 2, 0, 1, 0, 0, 0, 0],
                [0, 0, 0, 0, 4, 0, 0, 0, 9]
            ]
        }
        
        self.setup_ui()
        self.start_new_game('easy')
    
    def setup_ui(self):
        """Setup the modern UI"""
        
        # Header
        header_frame = ctk.CTkFrame(self.root, fg_color="transparent", height=80)
        header_frame.pack(fill="x", padx=30, pady=(20, 10))
        
        title_label = ctk.CTkLabel(
            header_frame,
            text="🎮 Sudoku Pro",
            font=ctk.CTkFont(size=32, weight="bold"),
            text_color=self.colors['primary']
        )
        title_label.pack(side="left")
        
        subtitle = ctk.CTkLabel(
            header_frame,
            text="Fill the grid so each row, column, and 3x3 box contains 1-9",
            font=ctk.CTkFont(size=11),
            text_color="#808080"
        )
        subtitle.pack(side="left", padx=20)
        
        # Stats display
        self.stats_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        self.stats_frame.pack(side="right")
        
        self.mistakes_label = ctk.CTkLabel(
            self.stats_frame,
            text="❌ Mistakes: 0/3",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=self.colors['danger']
        )
        self.mistakes_label.pack()
        
        # Main container
        main_container = ctk.CTkFrame(
            self.root,
            fg_color=self.colors['card_dark'],
            corner_radius=20,
            border_width=2,
            border_color="#374151"
        )
        main_container.pack(fill="both", expand=True, padx=30, pady=10)
        
        # Game board frame
        board_container = ctk.CTkFrame(main_container, fg_color="transparent")
        board_container.pack(pady=25)
        
        # Board title
        board_title = ctk.CTkLabel(
            board_container,
            text="🎯 Puzzle Board",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=self.colors['primary']
        )
        board_title.pack(pady=(0, 15))
        
        self.board_frame = ctk.CTkFrame(
            board_container,
            fg_color="#1A1A2E",
            corner_radius=15,
            border_width=4,
            border_color=self.colors['primary']
        )
        self.board_frame.pack(padx=25, pady=(0, 10))
        
        # Create 9x9 grid with proper 3x3 box separation
        for i in range(9):
            for j in range(9):
                # Calculate padding for 3x3 box separation
                padx_left = 10 if j % 3 == 0 and j != 0 else 1
                padx_right = 1
                pady_top = 10 if i % 3 == 0 and i != 0 else 1
                pady_bottom = 1
                
                # Add extra padding for outer edges
                if j == 0:
                    padx_left = 15
                if j == 8:
                    padx_right = 15
                if i == 0:
                    pady_top = 15
                if i == 8:
                    pady_bottom = 15
                
                cell_frame = ctk.CTkFrame(
                    self.board_frame,
                    fg_color=self.colors['cell_bg'],
                    corner_radius=3,
                    border_width=1,
                    border_color="#555566",
                    width=65,
                    height=65
                )
                cell_frame.grid(
                    row=i, column=j, 
                    padx=(padx_left, padx_right), 
                    pady=(pady_top, pady_bottom), 
                    sticky="nsew"
                )
                cell_frame.grid_propagate(False)
                
                cell_label = ctk.CTkLabel(
                    cell_frame,
                    text="",
                    font=ctk.CTkFont(size=26, weight="bold"),
                    text_color="#FFFFFF"
                )
                cell_label.pack(expand=True)
                
                # Bind click event
                cell_label.bind('<Button-1>', lambda e, row=i, col=j: self.select_cell(row, col))
                cell_frame.bind('<Button-1>', lambda e, row=i, col=j: self.select_cell(row, col))
                
                self.cell_entries[i][j] = {
                    'label': cell_label,
                    'frame': cell_frame
                }
        
        # Number pad
        numpad_container = ctk.CTkFrame(main_container, fg_color="transparent")
        numpad_container.pack(pady=(10, 25))
        
        numpad_label = ctk.CTkLabel(
            numpad_container,
            text="🔢 Number Pad",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=self.colors['primary']
        )
        numpad_label.pack(pady=(0, 15))
        
        numpad_frame = ctk.CTkFrame(
            numpad_container,
            fg_color="#252535",
            corner_radius=15,
            border_width=2,
            border_color="#3F3F55"
        )
        numpad_frame.pack(padx=20, pady=5)
        
        # Create number buttons (1-9)
        for i in range(1, 10):
            btn = ctk.CTkButton(
                numpad_frame,
                text=str(i),
                width=80,
                height=65,
                corner_radius=12,
                font=ctk.CTkFont(size=24, weight="bold"),
                fg_color=self.colors['primary'],
                hover_color="#4F46E5",
                command=lambda num=i: self.enter_number(num)
            )
            btn.grid(row=(i-1)//3, column=(i-1)%3, padx=10, pady=10)
        
        # Erase button
        erase_btn = ctk.CTkButton(
            numpad_frame,
            text="⌫ Erase",
            width=270,
            height=65,
            corner_radius=12,
            font=ctk.CTkFont(size=18, weight="bold"),
            fg_color="#6C757D",
            hover_color="#5A6268",
            command=lambda: self.enter_number(0)
        )
        erase_btn.grid(row=3, column=0, columnspan=3, padx=10, pady=10)
        
        # Control buttons
        control_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        control_frame.pack(fill="x", padx=30, pady=(0, 25))
        
        # Difficulty buttons
        difficulty_frame = ctk.CTkFrame(control_frame, fg_color="transparent")
        difficulty_frame.pack(side="left")
        
        ctk.CTkLabel(
            difficulty_frame,
            text="🎯 New Game:",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#C0C0C0"
        ).pack(side="left", padx=(0, 12))
        
        easy_btn = ctk.CTkButton(
            difficulty_frame,
            text="Easy",
            width=110,
            height=45,
            corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self.colors['success'],
            hover_color="#059669",
            command=lambda: self.start_new_game('easy')
        )
        easy_btn.pack(side="left", padx=5)
        
        medium_btn = ctk.CTkButton(
            difficulty_frame,
            text="Medium",
            width=110,
            height=45,
            corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self.colors['warning'],
            hover_color="#D97706",
            command=lambda: self.start_new_game('medium')
        )
        medium_btn.pack(side="left", padx=5)
        
        hard_btn = ctk.CTkButton(
            difficulty_frame,
            text="Hard",
            width=110,
            height=45,
            corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self.colors['danger'],
            hover_color="#DC2626",
            command=lambda: self.start_new_game('hard')
        )
        hard_btn.pack(side="left", padx=5)
        
        # Action buttons
        action_frame = ctk.CTkFrame(control_frame, fg_color="transparent")
        action_frame.pack(side="right")
        
        hint_btn = ctk.CTkButton(
            action_frame,
            text="💡 Hint",
            width=120,
            height=45,
            corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self.colors['info'],
            hover_color="#2563EB",
            command=self.give_hint
        )
        hint_btn.pack(side="left", padx=5)
        
        check_btn = ctk.CTkButton(
            action_frame,
            text="✓ Check",
            width=120,
            height=45,
            corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self.colors['secondary'],
            hover_color="#7C3AED",
            command=self.check_solution
        )
        check_btn.pack(side="left", padx=5)
        
        # Keyboard bindings
        self.root.bind('<Key>', self.key_pressed)
        self.root.bind('<Left>', lambda e: self.move_selection(-1, 0))
        self.root.bind('<Right>', lambda e: self.move_selection(1, 0))
        self.root.bind('<Up>', lambda e: self.move_selection(0, -1))
        self.root.bind('<Down>', lambda e: self.move_selection(0, 1))
    
    def start_new_game(self, difficulty):
        """Start a new game with selected difficulty"""
        self.mistakes = 0
        self.selected_cell = None
        self.update_mistakes()
        
        # Get puzzle
        puzzle = copy.deepcopy(self.puzzles[difficulty])
        self.board = copy.deepcopy(puzzle)
        
        # Solve to get solution
        self.solution = copy.deepcopy(puzzle)
        self.solve_sudoku(self.solution)
        
        # Mark fixed cells
        self.fixed_cells = [[self.board[i][j] != 0 for j in range(9)] for i in range(9)]
        
        # Update display
        self.update_board()
        
        messagebox.showinfo("New Game", f"New {difficulty.capitalize()} game started!\n\nGood luck! 🎮")
    
    def solve_sudoku(self, board):
        """Solve sudoku puzzle using backtracking"""
        empty = self.find_empty(board)
        if not empty:
            return True
        
        row, col = empty
        for num in range(1, 10):
            if self.is_valid(board, num, row, col):
                board[row][col] = num
                
                if self.solve_sudoku(board):
                    return True
                
                board[row][col] = 0
        
        return False
    
    def find_empty(self, board):
        """Find empty cell in board"""
        for i in range(9):
            for j in range(9):
                if board[i][j] == 0:
                    return (i, j)
        return None
    
    def is_valid(self, board, num, row, col):
        """Check if number is valid in position"""
        # Check row
        if num in board[row]:
            return False
        
        # Check column
        if num in [board[i][col] for i in range(9)]:
            return False
        
        # Check 3x3 box
        box_row, box_col = (row // 3) * 3, (col // 3) * 3
        for i in range(box_row, box_row + 3):
            for j in range(box_col, box_col + 3):
                if board[i][j] == num:
                    return False
        
        return True
    
    def select_cell(self, row, col):
        """Select a cell"""
        # Don't select fixed cells
        if self.fixed_cells[row][col]:
            return
        
        # Deselect previous cell
        if self.selected_cell:
            prev_row, prev_col = self.selected_cell
            prev_frame = self.cell_entries[prev_row][prev_col]['frame']
            if self.fixed_cells[prev_row][prev_col]:
                prev_frame.configure(
                    fg_color=self.colors['cell_fixed'],
                    border_color="#555566",
                    border_width=1
                )
            else:
                prev_frame.configure(
                    fg_color=self.colors['cell_bg'],
                    border_color="#555566",
                    border_width=1
                )
        
        # Select new cell
        self.selected_cell = (row, col)
        self.cell_entries[row][col]['frame'].configure(
            fg_color=self.colors['cell_selected'],
            border_color="#818CF8",
            border_width=3
        )
    
    def enter_number(self, num):
        """Enter number in selected cell"""
        if not self.selected_cell:
            messagebox.showwarning("No Selection", "Please select a cell first!")
            return
        
        row, col = self.selected_cell
        
        if self.fixed_cells[row][col]:
            return
        
        # Update board
        self.board[row][col] = num
        
        # Update display
        label = self.cell_entries[row][col]['label']
        frame = self.cell_entries[row][col]['frame']
        
        if num == 0:
            label.configure(text="", text_color="#FFFFFF")
            frame.configure(fg_color=self.colors['cell_selected'])
        else:
            # Check if valid
            if self.is_valid_placement(num, row, col):
                label.configure(text=str(num), text_color="#60A5FA")
                frame.configure(fg_color=self.colors['cell_selected'])
            else:
                label.configure(text=str(num), text_color="#FCA5A5")
                frame.configure(fg_color="#3F1F1F")
                self.mistakes += 1
                self.update_mistakes()
                
                if self.mistakes >= self.max_mistakes:
                    messagebox.showerror("Game Over", "Too many mistakes! Game Over!\n\nTry a new game.")
                    self.start_new_game('easy')
                    return
        
        # Check if solved
        if self.is_board_complete() and self.is_board_correct():
            messagebox.showinfo("Congratulations! 🎉", "You solved the puzzle!\n\nAmazing work!")
    
    def is_valid_placement(self, num, row, col):
        """Check if current number placement is valid"""
        # Temporarily remove the number to check
        temp = self.board[row][col]
        self.board[row][col] = 0
        valid = self.is_valid(self.board, num, row, col)
        self.board[row][col] = temp
        return valid
    
    def is_board_complete(self):
        """Check if board is completely filled"""
        for i in range(9):
            for j in range(9):
                if self.board[i][j] == 0:
                    return False
        return True
    
    def is_board_correct(self):
        """Check if board matches solution"""
        for i in range(9):
            for j in range(9):
                if self.board[i][j] != self.solution[i][j]:
                    return False
        return True
    
    def update_board(self):
        """Update board display"""
        for i in range(9):
            for j in range(9):
                label = self.cell_entries[i][j]['label']
                frame = self.cell_entries[i][j]['frame']
                
                if self.board[i][j] == 0:
                    label.configure(text="", text_color="#FFFFFF")
                    frame.configure(
                        fg_color=self.colors['cell_bg'],
                        border_color="#555566",
                        border_width=1
                    )
                else:
                    label.configure(text=str(self.board[i][j]))
                    if self.fixed_cells[i][j]:
                        label.configure(text_color="#F3F4F6")
                        frame.configure(
                            fg_color=self.colors['cell_fixed'],
                            border_color="#555566",
                            border_width=1
                        )
                    else:
                        label.configure(text_color="#60A5FA")
                        frame.configure(
                            fg_color=self.colors['cell_bg'],
                            border_color="#555566",
                            border_width=1
                        )
    
    def update_mistakes(self):
        """Update mistakes counter"""
        self.mistakes_label.configure(text=f"❌ Mistakes: {self.mistakes}/{self.max_mistakes}")
    
    def give_hint(self):
        """Provide a hint by filling one cell"""
        empty_cells = []
        for i in range(9):
            for j in range(9):
                if self.board[i][j] == 0:
                    empty_cells.append((i, j))
        
        if not empty_cells:
            messagebox.showinfo("Hint", "Board is already complete!")
            return
        
        # Select random empty cell
        row, col = random.choice(empty_cells)
        self.board[row][col] = self.solution[row][col]
        
        # Update display
        self.cell_entries[row][col]['label'].configure(
            text=str(self.solution[row][col]),
            text_color=self.colors['success']
        )
        self.cell_entries[row][col]['frame'].configure(
            fg_color=self.colors['cell_bg'],
            border_color="#10B981",
            border_width=2
        )
        
        messagebox.showinfo("Hint", f"Filled cell at Row {row+1}, Column {col+1}")
    
    def check_solution(self):
        """Check if current solution is correct"""
        if not self.is_board_complete():
            messagebox.showinfo("Incomplete", "Please fill all cells before checking!")
            return
        
        if self.is_board_correct():
            messagebox.showinfo("Correct! 🎉", "Perfect! Your solution is correct!\n\nCongratulations!")
        else:
            messagebox.showwarning("Incorrect", "Some numbers are incorrect.\n\nKeep trying!")
            self.mistakes += 1
            self.update_mistakes()
    
    def key_pressed(self, event):
        """Handle keyboard input"""
        if event.char.isdigit() and '1' <= event.char <= '9':
            self.enter_number(int(event.char))
        elif event.char == '0' or event.keysym == 'BackSpace' or event.keysym == 'Delete':
            self.enter_number(0)
    
    def move_selection(self, dx, dy):
        """Move selection with arrow keys"""
        if not self.selected_cell:
            self.select_cell(0, 0)
            return
        
        row, col = self.selected_cell
        new_col = (col + dx) % 9
        new_row = (row + dy) % 9
        self.select_cell(new_row, new_col)


def main():
    app = ctk.CTk()
    sudoku_game = SudokuGame(app)
    app.mainloop()


if __name__ == "__main__":
    main()
