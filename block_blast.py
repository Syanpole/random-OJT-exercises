import customtkinter as ctk
from tkinter import messagebox
import random
import copy
import winsound
import threading

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class BlockBlastGame:
    def __init__(self, root):
        self.root = root
        self.root.title("💥 Block Blast - Modern Puzzle Game")
        self.root.geometry("1100x850")
        self.root.minsize(1000, 800)
        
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
            'cell_empty': '#252535',
            'cell_filled': '#6366F1',
            'cell_hover': '#4F46E5',
            'block_colors': ['#EF4444', '#F59E0B', '#10B981', '#3B82F6', '#8B5CF6', '#EC4899', '#14B8A6']
        }
        
        # Game state
        self.grid_size = 8
        self.cell_size = 55
        self.grid = [[0] * self.grid_size for _ in range(self.grid_size)]
        self.grid_cells = [[None] * self.grid_size for _ in range(self.grid_size)]
        self.score = 0
        self.high_score = 0
        self.current_pieces = []
        self.selected_piece = None
        self.drag_data = {
            'piece_idx': None,
            'widget': None,
            'start_x': 0,
            'start_y': 0
        }
        self.drag_preview = None
        self.hover_cells = []
        self.particle_labels = []
        self.sound_enabled = True
        self.lines_cleared_this_move = False
        
        # Sound frequencies for different events
        self.sounds = {
            'place': (800, 50),
            'clear': (1200, 100),
            'combo': (1500, 150),
            'gameover': (400, 300)
        }
        
        # Block shapes (relative coordinates)
        self.block_shapes = [
            # Single block
            [(0, 0)],
            # 2x1 horizontal
            [(0, 0), (1, 0)],
            # 2x1 vertical
            [(0, 0), (0, 1)],
            # 3x1 horizontal
            [(0, 0), (1, 0), (2, 0)],
            # 3x1 vertical
            [(0, 0), (0, 1), (0, 2)],
            # 2x2 square
            [(0, 0), (1, 0), (0, 1), (1, 1)],
            # L-shape
            [(0, 0), (0, 1), (1, 1)],
            # L-shape mirrored
            [(0, 0), (1, 0), (1, 1)],
            # T-shape
            [(0, 0), (1, 0), (2, 0), (1, 1)],
            # 3x3 square
            [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2), (2, 2)],
            # Plus shape
            [(1, 0), (0, 1), (1, 1), (2, 1), (1, 2)],
        ]
        
        self.setup_ui()
        self.generate_new_pieces()
        self.update_display()
    
    def setup_ui(self):
        """Setup modern UI"""
        
        # Header
        header_frame = ctk.CTkFrame(self.root, fg_color="transparent", height=70)
        header_frame.pack(fill="x", padx=30, pady=(20, 10))
        
        title_label = ctk.CTkLabel(
            header_frame,
            text="💥 Block Blast",
            font=ctk.CTkFont(size=32, weight="bold"),
            text_color=self.colors['primary']
        )
        title_label.pack(side="left")
        
        subtitle = ctk.CTkLabel(
            header_frame,
            text="Place blocks & clear lines to score!",
            font=ctk.CTkFont(size=12),
            text_color="#808080"
        )
        subtitle.pack(side="left", padx=20)
        
        # Score display
        score_container = ctk.CTkFrame(header_frame, fg_color="transparent")
        score_container.pack(side="right")
        
        score_frame = ctk.CTkFrame(
            score_container,
            fg_color=self.colors['card_dark'],
            corner_radius=12,
            border_width=2,
            border_color=self.colors['primary']
        )
        score_frame.pack(side="left", padx=10)
        
        ctk.CTkLabel(
            score_frame,
            text="Score",
            font=ctk.CTkFont(size=12),
            text_color="#A0A0A0"
        ).pack(padx=20, pady=(8, 0))
        
        self.score_label = ctk.CTkLabel(
            score_frame,
            text="0",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=self.colors['primary']
        )
        self.score_label.pack(padx=20, pady=(0, 8))
        
        high_score_frame = ctk.CTkFrame(
            score_container,
            fg_color=self.colors['card_dark'],
            corner_radius=12,
            border_width=2,
            border_color=self.colors['warning']
        )
        high_score_frame.pack(side="left")
        
        ctk.CTkLabel(
            high_score_frame,
            text="Best",
            font=ctk.CTkFont(size=12),
            text_color="#A0A0A0"
        ).pack(padx=20, pady=(8, 0))
        
        self.high_score_label = ctk.CTkLabel(
            high_score_frame,
            text="0",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=self.colors['warning']
        )
        self.high_score_label.pack(padx=20, pady=(0, 8))
        
        # Main container
        main_container = ctk.CTkFrame(self.root, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=30, pady=10)
        
        # Left panel - Game grid
        left_panel = ctk.CTkFrame(
            main_container,
            fg_color=self.colors['card_dark'],
            corner_radius=20,
            border_width=2,
            border_color="#374151"
        )
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 15))
        
        # Grid title
        grid_title = ctk.CTkLabel(
            left_panel,
            text="🎯 Game Board",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self.colors['primary']
        )
        grid_title.pack(pady=(20, 15))
        
        # Game grid
        self.grid_frame = ctk.CTkFrame(
            left_panel,
            fg_color=self.colors['dark_bg'],
            corner_radius=15,
            border_width=4,
            border_color=self.colors['primary']
        )
        self.grid_frame.pack(padx=30, pady=(0, 30))
        
        # Create grid cells
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                cell = ctk.CTkFrame(
                    self.grid_frame,
                    width=self.cell_size,
                    height=self.cell_size,
                    fg_color=self.colors['cell_empty'],
                    corner_radius=5,
                    border_width=1,
                    border_color="#3F3F55"
                )
                cell.grid(row=i, column=j, padx=2, pady=2)
                cell.grid_propagate(False)
                self.grid_cells[i][j] = cell
        
        # Right panel - Pieces and controls
        right_panel = ctk.CTkFrame(
            main_container,
            fg_color=self.colors['card_dark'],
            corner_radius=20,
            border_width=2,
            border_color="#374151",
            width=350
        )
        right_panel.pack(side="right", fill="both", padx=(15, 0))
        right_panel.pack_propagate(False)
        
        # Available pieces section
        pieces_title = ctk.CTkLabel(
            right_panel,
            text="🧩 Available Pieces",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self.colors['primary']
        )
        pieces_title.pack(pady=(20, 15))
        
        # Pieces container
        self.pieces_container = ctk.CTkFrame(
            right_panel,
            fg_color=self.colors['dark_bg'],
            corner_radius=15,
            border_width=2,
            border_color="#3F3F55"
        )
        self.pieces_container.pack(padx=20, pady=(0, 20), fill="x")
        
        # Game stats
        stats_frame = ctk.CTkFrame(
            right_panel,
            fg_color=self.colors['dark_bg'],
            corner_radius=15,
            border_width=2,
            border_color="#3F3F55"
        )
        stats_frame.pack(padx=20, pady=(0, 20), fill="x")
        
        stats_title = ctk.CTkLabel(
            stats_frame,
            text="📊 Game Stats",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self.colors['info']
        )
        stats_title.pack(pady=(15, 10))
        
        self.lines_label = ctk.CTkLabel(
            stats_frame,
            text="Lines Cleared: 0",
            font=ctk.CTkFont(size=14),
            text_color="#C0C0C0"
        )
        self.lines_label.pack(pady=5)
        
        self.moves_label = ctk.CTkLabel(
            stats_frame,
            text="Moves: 0",
            font=ctk.CTkFont(size=14),
            text_color="#C0C0C0"
        )
        self.moves_label.pack(pady=5)
        
        self.combo_label = ctk.CTkLabel(
            stats_frame,
            text="🔥 Combo: 0x",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self.colors['warning']
        )
        self.combo_label.pack(pady=(5, 15))
        
        # Control buttons
        control_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        control_frame.pack(padx=20, pady=(0, 20), fill="x")
        
        new_game_btn = ctk.CTkButton(
            control_frame,
            text="🔄 New Game",
            height=50,
            corner_radius=12,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color=self.colors['success'],
            hover_color="#059669",
            command=self.new_game
        )
        new_game_btn.pack(fill="x", pady=5)
        
        hint_btn = ctk.CTkButton(
            control_frame,
            text="💡 Show Hint",
            height=45,
            corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self.colors['info'],
            hover_color="#2563EB",
            command=self.show_hint
        )
        hint_btn.pack(fill="x", pady=5)
        
        sound_btn = ctk.CTkButton(
            control_frame,
            text="🔊 Sound: ON",
            height=45,
            corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self.colors['secondary'],
            hover_color="#7C3AED",
            command=self.toggle_sound
        )
        sound_btn.pack(fill="x", pady=5)
        self.sound_btn = sound_btn
        
        # Instructions
        inst_frame = ctk.CTkFrame(
            right_panel,
            fg_color=self.colors['dark_bg'],
            corner_radius=15,
            border_width=2,
            border_color="#3F3F55"
        )
        inst_frame.pack(padx=20, pady=(0, 20), fill="both", expand=True)
        
        inst_title = ctk.CTkLabel(
            inst_frame,
            text="ℹ️ How to Play",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self.colors['secondary']
        )
        inst_title.pack(pady=(15, 10))
        
        instructions = [
            "• Drag pieces from below",
            "• Drop them on the grid",
            "• Clear rows/columns to score",
            "• Keep clearing to build combos!",
            "• 3 non-clearing moves breaks combo",
        ]
        
        for inst in instructions:
            ctk.CTkLabel(
                inst_frame,
                text=inst,
                font=ctk.CTkFont(size=13),
                text_color="#A0A0A0",
                anchor="w"
            ).pack(padx=20, pady=3, anchor="w")
        
        self.lines_cleared = 0
        self.moves_made = 0
        self.combo_count = 0
        self.non_clearing_moves = 0  # Track consecutive moves without line clears
        self.piece_frames = []  # Store piece frames for layout management
    
    def generate_new_pieces(self):
        """Generate 3 random pieces"""
        self.current_pieces = []
        for _ in range(3):
            shape = random.choice(self.block_shapes)
            color = random.choice(self.colors['block_colors'])
            self.current_pieces.append({
                'shape': shape,
                'color': color,
                'used': False
            })
        self.update_pieces_display()
    
    def update_pieces_display(self):
        """Update the display of available pieces"""
        # Clear previous pieces
        for widget in self.pieces_container.winfo_children():
            widget.destroy()
        
        self.piece_frames = []
        
        # Create container for pieces
        pieces_row = ctk.CTkFrame(self.pieces_container, fg_color="transparent")
        pieces_row.pack(pady=20, padx=10)
        
        for idx, piece in enumerate(self.current_pieces):
            if piece['used']:
                continue
            
            # Create piece frame
            piece_frame = ctk.CTkFrame(
                pieces_row,
                fg_color="#1E1E2E",
                corner_radius=12,
                border_width=2,
                border_color="#3F3F55",
                cursor="hand2"
            )
            piece_frame.pack(side="left", padx=8, pady=10)
            self.piece_frames.append(piece_frame)
            
            # Calculate piece bounds
            min_x = min(coord[0] for coord in piece['shape'])
            max_x = max(coord[0] for coord in piece['shape'])
            min_y = min(coord[1] for coord in piece['shape'])
            max_y = max(coord[1] for coord in piece['shape'])
            
            width = max_x - min_x + 1
            height = max_y - min_y + 1
            
            # Create mini grid for piece preview
            piece_grid = ctk.CTkFrame(piece_frame, fg_color="transparent")
            piece_grid.pack(padx=15, pady=15)
            
            for i in range(height):
                for j in range(width):
                    if (j + min_x, i + min_y) in piece['shape']:
                        cell = ctk.CTkFrame(
                            piece_grid,
                            width=30,
                            height=30,
                            fg_color=piece['color'],
                            corner_radius=5,
                            border_width=1,
                            border_color="#FFFFFF"
                        )
                    else:
                        cell = ctk.CTkFrame(
                            piece_grid,
                            width=30,
                            height=30,
                            fg_color="transparent",
                            corner_radius=5
                        )
                    cell.grid(row=i, column=j, padx=1, pady=1)
                    cell.grid_propagate(False)
            
            # Bind drag events
            piece_frame.bind('<ButtonPress-1>', lambda e, p=idx, f=piece_frame: self.start_drag(e, p, f))
            piece_frame.bind('<B1-Motion>', lambda e, p=idx: self.on_drag(e, p))
            piece_frame.bind('<ButtonRelease-1>', lambda e, p=idx: self.end_drag(e, p))
            
            piece_grid.bind('<ButtonPress-1>', lambda e, p=idx, f=piece_frame: self.start_drag(e, p, f))
            piece_grid.bind('<B1-Motion>', lambda e, p=idx: self.on_drag(e, p))
            piece_grid.bind('<ButtonRelease-1>', lambda e, p=idx: self.end_drag(e, p))
            
            for child in piece_grid.winfo_children():
                child.bind('<ButtonPress-1>', lambda e, p=idx, f=piece_frame: self.start_drag(e, p, f))
                child.bind('<B1-Motion>', lambda e, p=idx: self.on_drag(e, p))
                child.bind('<ButtonRelease-1>', lambda e, p=idx: self.end_drag(e, p))
    
    def start_drag(self, event, piece_idx, frame):
        """Start dragging a piece"""
        if self.current_pieces[piece_idx]['used']:
            return
        
        self.drag_data['piece_idx'] = piece_idx
        self.drag_data['widget'] = frame
        self.drag_data['start_x'] = event.x_root
        self.drag_data['start_y'] = event.y_root
        
        # Visual feedback - lift the piece with scale effect
        frame.configure(border_color=self.colors['primary'], border_width=4)
        frame.lift()
        
        # Play pickup sound
        self.play_sound(600, 30)
        
    def on_drag(self, event, piece_idx):
        """Handle piece dragging"""
        if self.drag_data['piece_idx'] != piece_idx:
            return
        
        # Move the frame
        frame = self.drag_data['widget']
        if frame:
            dx = event.x_root - self.drag_data['start_x']
            dy = event.y_root - self.drag_data['start_y']
            
            x = frame.winfo_x() + dx
            y = frame.winfo_y() + dy
            frame.place(x=x, y=y)
            
            self.drag_data['start_x'] = event.x_root
            self.drag_data['start_y'] = event.y_root
            
            # Show preview on grid
            self.show_drag_preview(event.x_root, event.y_root, piece_idx)
    
    def show_drag_preview(self, x, y, piece_idx):
        """Show preview of where piece will be placed"""
        # Clear previous hover effect
        self.clear_hover_effect()
        
        # Find which grid cell the cursor is over
        grid_x = self.grid_frame.winfo_rootx()
        grid_y = self.grid_frame.winfo_rooty()
        
        # Calculate grid position
        rel_x = x - grid_x
        rel_y = y - grid_y
        
        col = (rel_x - 2) // (self.cell_size + 4)
        row = (rel_y - 2) // (self.cell_size + 4)
        
        # Check if within bounds
        if 0 <= row < self.grid_size and 0 <= col < self.grid_size:
            piece = self.current_pieces[piece_idx]
            if self.can_place_piece(row, col, piece['shape']):
                # Show valid placement preview
                for dx, dy in piece['shape']:
                    new_row = row + dy
                    new_col = col + dx
                    if 0 <= new_row < self.grid_size and 0 <= new_col < self.grid_size:
                        cell = self.grid_cells[new_row][new_col]
                        cell.configure(
                            border_color=self.colors['success'],
                            border_width=3,
                            fg_color=piece['color']
                        )
                        self.hover_cells.append((new_row, new_col))
            else:
                # Show invalid placement
                for dx, dy in piece['shape']:
                    new_row = row + dy
                    new_col = col + dx
                    if 0 <= new_row < self.grid_size and 0 <= new_col < self.grid_size:
                        cell = self.grid_cells[new_row][new_col]
                        cell.configure(
                            border_color=self.colors['danger'],
                            border_width=3
                        )
                        self.hover_cells.append((new_row, new_col))
    
    def clear_hover_effect(self):
        """Clear hover preview effect"""
        for row, col in self.hover_cells:
            cell = self.grid_cells[row][col]
            if self.grid[row][col] == 0:
                cell.configure(
                    fg_color=self.colors['cell_empty'],
                    border_color="#3F3F55",
                    border_width=1
                )
            else:
                cell.configure(
                    fg_color=self.grid[row][col],
                    border_color="#FFFFFF",
                    border_width=1
                )
        self.hover_cells = []
    
    def end_drag(self, event, piece_idx):
        """End dragging and place piece"""
        if self.drag_data['piece_idx'] != piece_idx:
            return
        
        frame = self.drag_data['widget']
        if not frame:
            return
        
        # Get grid position
        grid_x = self.grid_frame.winfo_rootx()
        grid_y = self.grid_frame.winfo_rooty()
        
        rel_x = event.x_root - grid_x
        rel_y = event.y_root - grid_y
        
        col = (rel_x - 2) // (self.cell_size + 4)
        row = (rel_y - 2) // (self.cell_size + 4)
        
        # Clear hover effect
        self.clear_hover_effect()
        
        # Try to place piece
        placed = False
        if 0 <= row < self.grid_size and 0 <= col < self.grid_size:
            placed = self.place_piece_drag(row, col, piece_idx)
        
        # Always refresh pieces display to reset positions
        if not placed:
            # Show "invalid" feedback
            frame.configure(border_color=self.colors['danger'], border_width=4)
            self.root.after(200, lambda: self.update_pieces_display())
        else:
            self.root.after(300, lambda: self.update_pieces_display())
        
        # Reset drag data
        self.drag_data = {
            'piece_idx': None,
            'widget': None,
            'start_x': 0,
            'start_y': 0
        }
    
    def place_piece_drag(self, row, col, piece_idx):
        """Try to place dragged piece at position"""
        piece = self.current_pieces[piece_idx]
        if piece['used']:
            return False
        
        # Check if placement is valid
        if not self.can_place_piece(row, col, piece['shape']):
            return False
        
        # Place the piece with animation
        cells_to_animate = []
        for dx, dy in piece['shape']:
            new_row = row + dy
            new_col = col + dx
            self.grid[new_row][new_col] = piece['color']
            cells_to_animate.append((new_row, new_col))
        
        # Mark piece as used
        piece['used'] = True
        self.moves_made += 1
        
        # Play placement sound
        self.play_sound(*self.sounds['place'])
        
        # Animate placement with scale effect
        self.animate_placement_advanced(cells_to_animate, piece['color'])
        
        # Create particle burst at placement
        self.create_particle_burst(row, col, piece['color'])
        
        # Store flag to check if lines were cleared
        self.lines_cleared_this_move = False
        
        # Clear lines
        self.root.after(400, self.check_and_clear_lines)
        
        # Update display
        self.root.after(600, self.update_after_move)
        
        return True
    
    def can_place_piece(self, row, col, shape):
        """Check if piece can be placed at position"""
        for dx, dy in shape:
            new_row = row + dy
            new_col = col + dx
            
            # Check bounds
            if new_row < 0 or new_row >= self.grid_size or new_col < 0 or new_col >= self.grid_size:
                return False
            
            # Check if cell is occupied
            if self.grid[new_row][new_col] != 0:
                return False
        
        return True
    
    def animate_placement_advanced(self, cells, color):
        """Animate piece placement with pop effect"""
        for row, col in cells:
            cell = self.grid_cells[row][col]
            
            # Pop animation sequence
            cell.configure(
                fg_color="#FFFFFF",
                border_color=self.colors['success'],
                border_width=4
            )
            
            # Scale effect
            self.root.after(50, lambda c=cell: c.configure(
                border_width=6
            ))
            
            self.root.after(150, lambda c=cell, clr=color: c.configure(
                fg_color=clr,
                border_width=3
            ))
            
            self.root.after(250, lambda c=cell: c.configure(
                border_color="#FFFFFF",
                border_width=1
            ))
    
    def check_and_clear_lines(self):
        """Check for complete lines and clear them"""
        lines_to_clear = []
        
        # Check rows
        for i in range(self.grid_size):
            if all(self.grid[i][j] != 0 for j in range(self.grid_size)):
                lines_to_clear.append(('row', i))
        
        # Check columns
        for j in range(self.grid_size):
            if all(self.grid[i][j] != 0 for i in range(self.grid_size)):
                lines_to_clear.append(('col', j))
        
        if lines_to_clear:
            # Lines were cleared - reset non-clearing counter and mark for combo continuation
            self.lines_cleared_this_move = True
            self.non_clearing_moves = 0
            
            # Animate clearing
            self.animate_clear(lines_to_clear)
            
            # Clear lines
            self.root.after(400, lambda: self.clear_lines(lines_to_clear))
        else:
            # No lines cleared - increment non-clearing counter
            self.non_clearing_moves += 1
            
            # Break combo only after 3 consecutive non-clearing moves
            if self.non_clearing_moves >= 3 and self.combo_count > 0:
                self.show_combo_break_message()
                self.combo_count = 0
                self.non_clearing_moves = 0  # Reset counter after breaking
            self.update_stats()
    
    def animate_clear(self, lines):
        """Animate line clearing with fade effect"""
        # First phase - highlight
        for line_type, index in lines:
            if line_type == 'row':
                for j in range(self.grid_size):
                    cell = self.grid_cells[index][j]
                    cell.configure(
                        border_color=self.colors['warning'],
                        border_width=4,
                        fg_color="#FEF3C7"
                    )
            else:  # column
                for i in range(self.grid_size):
                    cell = self.grid_cells[i][index]
                    cell.configure(
                        border_color=self.colors['warning'],
                        border_width=4,
                        fg_color="#FEF3C7"
                    )
        
        # Second phase - pulse
        self.root.after(150, lambda: self.pulse_clear_lines(lines))
    
    def pulse_clear_lines(self, lines):
        """Pulse effect for clearing lines"""
        for line_type, index in lines:
            if line_type == 'row':
                for j in range(self.grid_size):
                    cell = self.grid_cells[index][j]
                    cell.configure(
                        fg_color="#FFFFFF",
                        border_width=5
                    )
            else:  # column
                for i in range(self.grid_size):
                    cell = self.grid_cells[i][index]
                    cell.configure(
                        fg_color="#FFFFFF",
                        border_width=5
                    )
    
    def clear_lines(self, lines):
        """Clear the specified lines"""
        for line_type, index in lines:
            if line_type == 'row':
                for j in range(self.grid_size):
                    self.grid[index][j] = 0
            else:  # column
                for i in range(self.grid_size):
                    self.grid[i][index] = 0
        
        # Update score with combo multiplier - Lines cleared = Combo continues!
        num_lines = len(lines)
        self.lines_cleared += num_lines
        
        # Increment combo since lines were cleared
        self.combo_count += 1
        
        # Base points with combo multiplier
        base_points = num_lines * 100
        combo_multiplier = 1 + (self.combo_count * 0.5)  # 1x, 1.5x, 2x, 2.5x...
        points = int(base_points * combo_multiplier)
        
        # Extra bonus for multiple lines at once
        if num_lines > 1:
            multi_line_bonus = (num_lines - 1) * 100
            points += multi_line_bonus
        
        # Show combo message
        self.show_combo_message(self.combo_count, points, num_lines)
        
        # Play combo sound with increasing pitch
        sound_freq = 1000 + (self.combo_count * 200)
        self.play_sound(sound_freq, 150)
        
        # Create explosion particles at cleared lines
        self.create_line_explosion(lines)
        
        self.add_score(points)
        
        # Update display
        self.update_display()
        self.update_stats()
    
    def show_combo_message(self, combo, points, num_lines):
        """Show combo message with animation"""
        # Choose emoji based on combo count
        emojis = ['🔥', '⚡', '💥', '✨', '💫', '🌟', '⭐', '🎆', '🎇']
        emoji = emojis[min(combo - 1, len(emojis) - 1)]
        
        # Choose color based on combo
        if combo >= 7:
            color = '#EC4899'  # Pink
            prefix = "LEGENDARY"
        elif combo >= 5:
            color = '#8B5CF6'  # Purple
            prefix = "AMAZING"
        elif combo >= 3:
            color = '#F59E0B'  # Orange
            prefix = "GREAT"
        else:
            color = '#10B981'  # Green
            prefix = "NICE"
        
        # Create animated combo label
        combo_text = f"{emoji} {prefix} {combo}x COMBO! {emoji}\n+{points} pts"
        if num_lines > 1:
            combo_text += f" ({num_lines} lines!)"
        
        combo_label = ctk.CTkLabel(
            self.root,
            text=combo_text,
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=color,
            fg_color=self.colors['dark_bg'],
            corner_radius=20,
            width=350,
            height=90
        )
        combo_label.place(relx=0.5, rely=0.35, anchor="center")
        
        # Animate: grow, shake, then fade
        self.animate_combo_label(combo_label, combo)
    
    def add_score(self, points):
        """Add points to score"""
        self.score += points
        if self.score > self.high_score:
            self.high_score = self.score
        self.score_label.configure(text=str(self.score))
        self.high_score_label.configure(text=str(self.high_score))
        
        # Animate score
        self.animate_score(points)
    
    def animate_score(self, points):
        """Animate score increase with bounce effect"""
        # Create floating score popup
        original_color = self.score_label.cget('text_color')
        original_size = 28
        
        # Bounce effect sequence
        self.score_label.configure(
            text_color=self.colors['success'],
            font=ctk.CTkFont(size=original_size + 8, weight="bold")
        )
        
        self.root.after(100, lambda: self.score_label.configure(
            font=ctk.CTkFont(size=original_size + 12, weight="bold")
        ))
        
        self.root.after(200, lambda: self.score_label.configure(
            font=ctk.CTkFont(size=original_size + 4, weight="bold")
        ))
        
        self.root.after(300, lambda: self.score_label.configure(
            text_color=original_color,
            font=ctk.CTkFont(size=original_size, weight="bold")
        ))
    
    def update_after_move(self):
        """Update game state after a move"""
        self.update_display()
        self.update_stats()
        
        # Check if all pieces are used
        if all(piece['used'] for piece in self.current_pieces):
            # Bonus for clearing all pieces
            bonus = 500
            self.add_score(bonus)
            self.show_bonus_message(f"✨ ALL CLEAR! +{bonus}")
            self.play_sound(1800, 200)
            self.generate_new_pieces()
        
        # Check for game over
        if self.is_game_over():
            # Reset combo on game over
            self.combo_count = 0
            self.play_sound(*self.sounds['gameover'])
            self.game_over()
    
    def update_stats(self):
        """Update statistics display"""
        self.lines_label.configure(text=f"Lines Cleared: {self.lines_cleared}")
        self.moves_label.configure(text=f"Moves: {self.moves_made}")
        
        # Update combo with color based on count
        if self.combo_count == 0:
            combo_color = "#6B7280"  # Gray - no streak
            combo_text = "🔥 Combo: --"
        elif self.combo_count >= 7:
            combo_color = "#EC4899"  # Pink
            combo_text = f"🔥 Combo: {self.combo_count}x"
        elif self.combo_count >= 5:
            combo_color = "#8B5CF6"  # Purple
            combo_text = f"🔥 Combo: {self.combo_count}x"
        elif self.combo_count >= 3:
            combo_color = "#F59E0B"  # Orange
            combo_text = f"🔥 Combo: {self.combo_count}x"
        else:
            combo_color = "#10B981"  # Green
            combo_text = f"🔥 Combo: {self.combo_count}x"
        
        self.combo_label.configure(
            text=combo_text,
            text_color=combo_color
        )
    
    def is_game_over(self):
        """Check if game is over (no valid moves)"""
        for piece in self.current_pieces:
            if piece['used']:
                continue
            
            # Try to place piece anywhere on the grid
            for i in range(self.grid_size):
                for j in range(self.grid_size):
                    if self.can_place_piece(i, j, piece['shape']):
                        return False
        
        return True
    
    def game_over(self):
        """Handle game over with enhanced dialog"""
        # Create custom game over window
        game_over_window = ctk.CTkToplevel(self.root)
        game_over_window.title("Game Over")
        game_over_window.geometry("400x350")
        game_over_window.resizable(False, False)
        game_over_window.transient(self.root)
        game_over_window.grab_set()
        
        # Center window
        game_over_window.update_idletasks()
        x = (game_over_window.winfo_screenwidth() // 2) - (400 // 2)
        y = (game_over_window.winfo_screenheight() // 2) - (350 // 2)
        game_over_window.geometry(f"400x350+{x}+{y}")
        
        # Title
        title_frame = ctk.CTkFrame(game_over_window, fg_color=self.colors['danger'], corner_radius=0)
        title_frame.pack(fill="x", pady=0)
        
        ctk.CTkLabel(
            title_frame,
            text="💥 GAME OVER",
            font=ctk.CTkFont(size=32, weight="bold"),
            text_color="#FFFFFF"
        ).pack(pady=20)
        
        # Stats frame
        stats_frame = ctk.CTkFrame(game_over_window, fg_color=self.colors['card_dark'], corner_radius=15)
        stats_frame.pack(padx=30, pady=20, fill="both", expand=True)
        
        # Score
        ctk.CTkLabel(
            stats_frame,
            text="Final Score",
            font=ctk.CTkFont(size=14),
            text_color="#A0A0A0"
        ).pack(pady=(20, 5))
        
        ctk.CTkLabel(
            stats_frame,
            text=str(self.score),
            font=ctk.CTkFont(size=48, weight="bold"),
            text_color=self.colors['primary']
        ).pack(pady=5)
        
        # New high score indicator
        if self.score == self.high_score and self.score > 0:
            ctk.CTkLabel(
                stats_frame,
                text="🎉 NEW HIGH SCORE!",
                font=ctk.CTkFont(size=16, weight="bold"),
                text_color=self.colors['warning']
            ).pack(pady=10)
        
        # Other stats
        ctk.CTkLabel(
            stats_frame,
            text=f"Lines Cleared: {self.lines_cleared}  |  Moves: {self.moves_made}",
            font=ctk.CTkFont(size=13),
            text_color="#C0C0C0"
        ).pack(pady=(10, 20))
        
        # Buttons
        btn_frame = ctk.CTkFrame(game_over_window, fg_color="transparent")
        btn_frame.pack(padx=30, pady=(0, 20), fill="x")
        
        ctk.CTkButton(
            btn_frame,
            text="🔄 Play Again",
            height=50,
            corner_radius=12,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color=self.colors['success'],
            hover_color="#059669",
            command=lambda: [game_over_window.destroy(), self.new_game()]
        ).pack(fill="x", pady=5)
        
        ctk.CTkButton(
            btn_frame,
            text="❌ Close",
            height=45,
            corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#6C757D",
            hover_color="#5A6268",
            command=game_over_window.destroy
        ).pack(fill="x", pady=5)
    
    def new_game(self):
        """Start a new game"""
        self.grid = [[0] * self.grid_size for _ in range(self.grid_size)]
        self.score = 0
        self.lines_cleared = 0
        self.moves_made = 0
        self.combo_count = 0
        self.non_clearing_moves = 0
        
        # Clear any lingering particles
        for particle in self.particle_labels:
            try:
                particle.destroy()
            except:
                pass
        self.particle_labels = []
        self.selected_piece = None
        self.score_label.configure(text="0")
        self.generate_new_pieces()
        self.update_display()
        self.update_stats()
    
    def show_hint(self):
        """Show a hint for placing a piece"""
        # Find first available piece
        available_piece = None
        for idx, piece in enumerate(self.current_pieces):
            if not piece['used']:
                available_piece = (idx, piece)
                break
        
        if not available_piece:
            messagebox.showinfo("Hint", "No pieces available!", parent=self.root)
            return
        
        idx, piece = available_piece
        
        # Find valid placement
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                if self.can_place_piece(i, j, piece['shape']):
                    # Highlight cells
                    for dx, dy in piece['shape']:
                        cell = self.grid_cells[i + dy][j + dx]
                        cell.configure(border_color=self.colors['success'], border_width=3)
                    
                    # Reset after 2 seconds
                    self.root.after(2000, self.update_display)
                    
                    messagebox.showinfo("Hint", f"Try placing the piece at row {i+1}, column {j+1}!", parent=self.root)
                    return
        
        messagebox.showinfo("Hint", "No valid placement found for this piece!", parent=self.root)
    
    def update_display(self):
        """Update the grid display"""
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                cell = self.grid_cells[i][j]
                if self.grid[i][j] == 0:
                    cell.configure(
                        fg_color=self.colors['cell_empty'],
                        border_color="#3F3F55",
                        border_width=1
                    )
                else:
                    cell.configure(
                        fg_color=self.grid[i][j],
                        border_color="#FFFFFF",
                        border_width=1
                    )
    
    def play_sound(self, frequency, duration):
        """Play a sound effect in a separate thread"""
        if not self.sound_enabled:
            return
        
        def play():
            try:
                winsound.Beep(frequency, duration)
            except:
                pass  # Ignore if sound fails
        
        thread = threading.Thread(target=play, daemon=True)
        thread.start()
    
    def toggle_sound(self):
        """Toggle sound on/off"""
        self.sound_enabled = not self.sound_enabled
        if self.sound_enabled:
            self.sound_btn.configure(text="🔊 Sound: ON")
            self.play_sound(1000, 100)
        else:
            self.sound_btn.configure(text="🔇 Sound: OFF")
    
    def create_particle_burst(self, row, col, color):
        """Create particle burst animation at placement"""
        # Get cell position
        cell = self.grid_cells[row][col]
        cell_x = cell.winfo_rootx() - self.root.winfo_rootx()
        cell_y = cell.winfo_rooty() - self.root.winfo_rooty()
        
        # Create multiple particles
        for i in range(8):
            angle = i * 45  # 8 directions
            particle = ctk.CTkLabel(
                self.root,
                text="●",
                font=ctk.CTkFont(size=16, weight="bold"),
                text_color=color
            )
            particle.place(x=cell_x + 25, y=cell_y + 25)
            self.particle_labels.append(particle)
            
            # Animate particle outward
            self.animate_particle(particle, angle, cell_x + 25, cell_y + 25)
    
    def animate_particle(self, particle, angle, start_x, start_y):
        """Animate a single particle"""
        import math
        
        distance = 40
        end_x = start_x + int(distance * math.cos(math.radians(angle)))
        end_y = start_y + int(distance * math.sin(math.radians(angle)))
        
        steps = 10
        for step in range(steps):
            progress = step / steps
            x = start_x + int((end_x - start_x) * progress)
            y = start_y + int((end_y - start_y) * progress)
            
            delay = step * 30
            self.root.after(delay, lambda p=particle, px=x, py=y: p.place(x=px, y=py))
        
        # Fade and destroy
        self.root.after(300, lambda: self.fade_particle(particle))
    
    def fade_particle(self, particle):
        """Fade out and destroy particle"""
        try:
            particle.destroy()
            if particle in self.particle_labels:
                self.particle_labels.remove(particle)
        except:
            pass
    
    def create_line_explosion(self, lines):
        """Create explosion effect for cleared lines"""
        for line_type, index in lines:
            if line_type == 'row':
                # Create explosion across row
                for j in range(0, self.grid_size, 2):
                    cell = self.grid_cells[index][j]
                    self.create_mini_explosion(cell)
            else:
                # Create explosion across column
                for i in range(0, self.grid_size, 2):
                    cell = self.grid_cells[i][index]
                    self.create_mini_explosion(cell)
    
    def create_mini_explosion(self, cell):
        """Create mini explosion at cell"""
        cell_x = cell.winfo_rootx() - self.root.winfo_rootx()
        cell_y = cell.winfo_rooty() - self.root.winfo_rooty()
        
        explosion = ctk.CTkLabel(
            self.root,
            text="💥",
            font=ctk.CTkFont(size=24)
        )
        explosion.place(x=cell_x + 15, y=cell_y + 15)
        self.particle_labels.append(explosion)
        
        # Grow and fade
        self.root.after(100, lambda: explosion.configure(font=ctk.CTkFont(size=32)))
        self.root.after(200, lambda: explosion.configure(font=ctk.CTkFont(size=20)))
        self.root.after(300, lambda: self.fade_particle(explosion))
    
    def animate_combo_label(self, label, combo):
        """Animate combo label with bounce effect"""
        # Grow effect
        sizes = [28, 36, 40, 36, 32, 28]
        for i, size in enumerate(sizes):
            self.root.after(i * 50, lambda s=size, l=label: l.configure(
                font=ctk.CTkFont(size=s, weight="bold")
            ))
        
        # Shake effect
        if combo >= 5:
            for i in range(6):
                offset = 5 if i % 2 == 0 else -5
                self.root.after(300 + i * 30, lambda o=offset, l=label: l.place(
                    relx=0.5 + o/1000, rely=0.35, anchor="center"
                ))
        
        # Fade out by moving up and destroying
        self.root.after(1200, lambda: label.place(relx=0.5, rely=0.30, anchor="center"))
        self.root.after(1500, lambda: label.place(relx=0.5, rely=0.25, anchor="center"))
        self.root.after(1800, lambda: label.destroy())
    
    def show_combo_break_message(self):
        """Show message when combo breaks"""
        break_label = ctk.CTkLabel(
            self.root,
            text=f"💔 COMBO BROKEN!\nStreak: {self.combo_count}x",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self.colors['danger'],
            fg_color=self.colors['dark_bg'],
            corner_radius=15,
            width=250,
            height=70
        )
        break_label.place(relx=0.5, rely=0.35, anchor="center")
        
        # Play break sound
        self.play_sound(300, 200)
        
        # Shake effect
        for i in range(8):
            offset = 8 if i % 2 == 0 else -8
            self.root.after(i * 40, lambda o=offset, l=break_label: l.place(
                relx=0.5 + o/1000, rely=0.35, anchor="center"
            ))
        
        # Fade out
        self.root.after(1200, break_label.destroy)
    
    def show_bonus_message(self, text):
        """Show bonus message"""
        bonus_label = ctk.CTkLabel(
            self.root,
            text=text,
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=self.colors['success'],
            fg_color=self.colors['dark_bg'],
            corner_radius=15
        )
        bonus_label.place(relx=0.5, rely=0.5, anchor="center")
        
        # Pulse animation
        for i in range(4):
            size = 22 + (i % 2) * 6
            self.root.after(i * 100, lambda s=size, l=bonus_label: l.configure(
                font=ctk.CTkFont(size=s, weight="bold")
            ))
        
        self.root.after(1000, bonus_label.destroy)


def main():
    app = ctk.CTk()
    block_blast = BlockBlastGame(app)
    app.mainloop()


if __name__ == "__main__":
    main()
