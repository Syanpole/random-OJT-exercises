import tkinter as tk
import random
import time
import sys

# ── Color Palette (dark modern theme) ────────────────────────────────────────
BG         = "#1a1d23"   # window / outer background
PANEL_BG   = "#22262e"   # top panel background
BORDER     = "#0d0f13"   # outer border / shadow
SEP        = "#2e3440"   # separator line

CELL_UP    = "#353c47"   # unrevealed cell face
CELL_LITE  = "#4a5260"   # cell bevel highlight (top-left)
CELL_DARK  = "#1c2028"   # cell bevel shadow   (bottom-right)
CELL_DOWN  = "#272c35"   # revealed cell face
CELL_HOVER = "#424a58"   # hover tint
MINE_HIT   = "#7f1d1d"   # exploded mine
MINE_SHOW  = "#2d1515"   # other mines revealed on loss
FLAG_BG    = "#2a2030"   # flagged cell tint
WIN_MINE   = "#14281e"   # mine cell on win

LED_BG     = "#0d1117"   # LED display surround
LED_FG     = "#ff3b3b"   # LED digit colour
LED_DIM    = "#2a0a0a"   # LED "off" segment colour

DIFF_NORMAL   = "#2e3440"
DIFF_HOVER    = "#3b4455"
DIFF_ACTIVE   = "#4c566a"
DIFF_TEXT     = "#d8dee9"
DIFF_ACTIVE_T = "#88c0d0"

NUM_COLORS = {
    1: "#60b8ff", 2: "#88e09a", 3: "#ff7c7c",
    4: "#9b8fe8", 5: "#ffaa60", 6: "#60dde8",
    7: "#f48fb1", 8: "#90a0b0",
}

CELL      = 32   # px per cell
BV        = 3    # bevel thickness
PAD       = 10   # outer padding

DIFFICULTIES = {
    "Easy":   {"rows": 9,  "cols": 9,  "mines": 10},
    "Medium": {"rows": 16, "cols": 16, "mines": 40},
    "Hard":   {"rows": 16, "cols": 30, "mines": 99},
}


# ── LED-style 7-segment canvas display ───────────────────────────────────────
class LEDDisplay(tk.Canvas):
    """Draws a fixed-width digit string in a 7-segment LCD style."""
    SEGS = {   # segment index → (x1,y1,x2,y2) fractions of (w,h)
        'a': (0.15, 0.02, 0.85, 0.02),   # top
        'b': (0.90, 0.05, 0.90, 0.48),   # top-right
        'c': (0.90, 0.52, 0.90, 0.95),   # bot-right
        'd': (0.15, 0.98, 0.85, 0.98),   # bottom
        'e': (0.10, 0.52, 0.10, 0.95),   # bot-left
        'f': (0.10, 0.05, 0.10, 0.48),   # top-left
        'g': (0.15, 0.50, 0.85, 0.50),   # middle
    }
    DIGITS = {
        '0': 'abcdef',  '1': 'bc',      '2': 'abdeg',  '3': 'abcdg',
        '4': 'bcfg',    '5': 'acdfg',   '6': 'acdefg', '7': 'abc',
        '8': 'abcdefg', '9': 'abcdfg',  '-': 'g',      ' ': '',
    }
    DW, DH = 22, 38   # digit box size

    def __init__(self, parent, digits=3, **kw):
        self.ndigits = digits
        w = digits * self.DW + (digits - 1) * 4 + 10
        super().__init__(parent, width=w, height=self.DH + 10,
                         bg=LED_BG, highlightthickness=0, **kw)
        self._draw("   ")

    def set(self, value):
        s = str(max(-99, min(999, int(value)))).rjust(self.ndigits)
        if len(s) > self.ndigits:
            s = "8" * self.ndigits
        self._draw(s)

    def _draw(self, text):
        self.delete("all")
        x0 = 5
        for ch in text[-self.ndigits:]:
            self._digit(ch, x0, 5, self.DW, self.DH)
            x0 += self.DW + 4

    def _digit(self, ch, ox, oy, w, h):
        on = self.DIGITS.get(ch, '')
        sw = max(2, w // 10)
        for sid, (x1f, y1f, x2f, y2f) in self.SEGS.items():
            x1 = ox + int(x1f * w)
            y1 = oy + int(y1f * h)
            x2 = ox + int(x2f * w)
            y2 = oy + int(y2f * h)
            color = LED_FG if sid in on else LED_DIM
            self.create_line(x1, y1, x2, y2, fill=color,
                             width=sw, capstyle="round")


# ── Main Game ─────────────────────────────────────────────────────────────────
class Minesweeper:
    def __init__(self, root):
        self.root = root
        self.root.title("  Minesweeper")
        self.root.resizable(False, False)
        self.root.configure(bg=BG)

        self._difficulty = "Easy"
        self._hover = None
        self._tick_id = None

        self._build_chrome()
        self.start_game("Easy")

    # ── Chrome (persistent UI shell) ──────────────────────────────────────────
    def _build_chrome(self):
        # ── title bar area ──
        title_bar = tk.Frame(self.root, bg=BG)
        title_bar.pack(fill="x", padx=PAD, pady=(PAD, 4))
        tk.Label(title_bar, text="💣  MINESWEEPER", font=("Segoe UI", 13, "bold"),
                 bg=BG, fg="#c8cdd6").pack(side="left")

        quit_btn = tk.Label(title_bar, text="✕", font=("Segoe UI", 12, "bold"),
                            bg=BG, fg="#666c78", cursor="hand2")
        quit_btn.pack(side="right")
        quit_btn.bind("<Button-1>", lambda e: self.root.quit())
        quit_btn.bind("<Enter>", lambda e: quit_btn.config(fg="#ff5f57"))
        quit_btn.bind("<Leave>", lambda e: quit_btn.config(fg="#666c78"))

        # ── difficulty selector ──
        diff_bar = tk.Frame(self.root, bg=BG)
        diff_bar.pack(fill="x", padx=PAD, pady=(0, 6))
        self._diff_btns = {}
        for diff in DIFFICULTIES:
            btn = tk.Label(diff_bar, text=diff,
                           font=("Segoe UI", 9, "bold"),
                           bg=DIFF_NORMAL, fg=DIFF_TEXT,
                           padx=12, pady=4, cursor="hand2")
            btn.pack(side="left", padx=(0, 3))
            btn.bind("<Button-1>", lambda e, d=diff: self.start_game(d))
            btn.bind("<Enter>",    lambda e, b=btn, d=diff: self._diff_hover(b, d, True))
            btn.bind("<Leave>",    lambda e, b=btn, d=diff: self._diff_hover(b, d, False))
            self._diff_btns[diff] = btn

        # ── panel (LED + reset) ──
        panel = tk.Frame(self.root, bg=PANEL_BG, pady=10)
        panel.pack(fill="x", padx=PAD)

        led_l = tk.Frame(panel, bg=LED_BG, padx=4, pady=4, relief="sunken", bd=1)
        led_l.pack(side="left", padx=(10, 0))
        self._mine_led = LEDDisplay(led_l, digits=3)
        self._mine_led.pack()

        self._reset_btn = tk.Label(panel, text="😊", font=("Segoe UI Emoji", 20),
                                   bg=PANEL_BG, cursor="hand2")
        self._reset_btn.pack(side="left", expand=True)
        self._reset_btn.bind("<Button-1>", lambda e: self.start_game(self._difficulty))

        led_r = tk.Frame(panel, bg=LED_BG, padx=4, pady=4, relief="sunken", bd=1)
        led_r.pack(side="right", padx=(0, 10))
        self._time_led = LEDDisplay(led_r, digits=3)
        self._time_led.pack()

        # ── canvas placeholder ──
        self._canvas_frame = tk.Frame(self.root, bg=BG)
        self._canvas_frame.pack(padx=PAD, pady=PAD)

        # ── status bar ──
        self._status = tk.Label(self.root, text="Click any cell to start",
                                font=("Segoe UI", 8), bg=BG, fg="#555d6b", anchor="w")
        self._status.pack(fill="x", padx=PAD, pady=(0, PAD // 2))

    def _diff_hover(self, btn, diff, entering):
        if diff == self._difficulty:
            return
        btn.config(bg=DIFF_HOVER if entering else DIFF_NORMAL)

    def _update_diff_buttons(self):
        for diff, btn in self._diff_btns.items():
            if diff == self._difficulty:
                btn.config(bg=DIFF_ACTIVE, fg=DIFF_ACTIVE_T)
            else:
                btn.config(bg=DIFF_NORMAL, fg=DIFF_TEXT)

    # ── Game reset ────────────────────────────────────────────────────────────
    def start_game(self, difficulty):
        self._difficulty = difficulty
        cfg = DIFFICULTIES[difficulty]
        self.rows   = cfg["rows"]
        self.cols   = cfg["cols"]
        self.total_mines = cfg["mines"]

        self.board    = [[0]     * self.cols for _ in range(self.rows)]
        self.mines    = set()
        self.revealed = [[False] * self.cols for _ in range(self.rows)]
        self.flagged  = [[False] * self.cols for _ in range(self.rows)]
        self.game_over  = False
        self.first_click = True
        self.start_time  = None
        self.elapsed     = 0
        self.flags_used  = 0

        if self._tick_id:
            self.root.after_cancel(self._tick_id)
            self._tick_id = None

        self._reset_btn.config(text="😊")
        self._mine_led.set(self.total_mines)
        self._time_led.set(0)
        self._status.config(text="Click any cell to start  •  Right-click to flag")
        self._update_diff_buttons()
        self._build_canvas()

    # ── Canvas grid ───────────────────────────────────────────────────────────
    def _build_canvas(self):
        for w in self._canvas_frame.winfo_children():
            w.destroy()

        cw = self.cols * CELL
        ch = self.rows * CELL

        outer = tk.Frame(self._canvas_frame, bg=BORDER, bd=2, relief="flat")
        outer.pack()

        self.canvas = tk.Canvas(outer, width=cw, height=ch,
                                bg=BG, highlightthickness=0)
        self.canvas.pack()

        self._draw_all_cells()

        self.canvas.bind("<Motion>",         self._on_motion)
        self.canvas.bind("<Leave>",          self._on_leave)
        self.canvas.bind("<Button-1>",       self._on_left)
        self.canvas.bind("<Button-3>",       self._on_right)

    def _rc(self, event):
        """Convert canvas event to (row, col)."""
        return event.y // CELL, event.x // CELL

    def _cell_rect(self, r, c):
        return c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL

    def _draw_cell(self, r, c):
        x1, y1, x2, y2 = self._cell_rect(r, c)
        is_flagged  = self.flagged[r][c]
        is_revealed = self.revealed[r][c]
        is_hover    = (self._hover == (r, c) and not is_revealed
                       and not is_flagged and not self.game_over)
        val = self.board[r][c]

        if is_revealed:
            if val == -1:
                face = MINE_HIT if self._hit == (r, c) else MINE_SHOW
            else:
                face = CELL_DOWN
        elif is_flagged:
            face = FLAG_BG
        elif is_hover:
            face = CELL_HOVER
        else:
            face = CELL_UP

        # face
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=face, outline="")

        if is_revealed:
            # sunken bevel (dark top-left, nothing bottom-right)
            self.canvas.create_line(x1, y1, x2, y1, fill=CELL_DARK, width=1)
            self.canvas.create_line(x1, y1, x1, y2, fill=CELL_DARK, width=1)
            # subtle grid line
            self.canvas.create_rectangle(x1, y1, x2, y2,
                                         outline=CELL_DARK, width=1)
        else:
            # raised bevel
            self.canvas.create_line(x1, y1, x2 - 1, y1, fill=CELL_LITE, width=BV)
            self.canvas.create_line(x1, y1, x1, y2 - 1, fill=CELL_LITE, width=BV)
            self.canvas.create_line(x2, y1, x2, y2,     fill=CELL_DARK, width=BV)
            self.canvas.create_line(x1, y2, x2, y2,     fill=CELL_DARK, width=BV)

        # content
        cx = (x1 + x2) // 2
        cy = (y1 + y2) // 2

        if is_revealed and val > 0:
            self.canvas.create_text(cx, cy, text=str(val),
                                    font=("Segoe UI", 11, "bold"),
                                    fill=NUM_COLORS.get(val, "#ffffff"))
        elif is_revealed and val == -1:
            # mine glyph: outer circle + inner dot
            r2 = CELL // 2 - 5
            self.canvas.create_oval(cx - r2, cy - r2, cx + r2, cy + r2,
                                    fill="#ff4444", outline="#ff8080", width=1)
            self.canvas.create_oval(cx - 3, cy - 3, cx + 3, cy + 3,
                                    fill="#ff9090", outline="")
            # spikes
            for dx, dy in [(r2+2,0),(-r2-2,0),(0,r2+2),(0,-r2-2),
                           (r2,r2),(-r2,-r2),(r2,-r2),(-r2,r2)]:
                self.canvas.create_line(cx, cy, cx+dx, cy+dy,
                                        fill="#ff6060", width=1)
        elif is_flagged:
            # flag pole
            self.canvas.create_line(cx, cy - 9, cx, cy + 8,
                                    fill="#ccc", width=2)
            # flag triangle
            self.canvas.create_polygon(cx, cy - 9, cx + 9, cy - 4, cx, cy + 1,
                                       fill="#e74c3c", outline="#ff6b6b")
            # base
            self.canvas.create_line(cx - 5, cy + 8, cx + 5, cy + 8,
                                    fill="#aaa", width=2)

    def _draw_all_cells(self):
        self.canvas.delete("all")
        self._hit = (-1, -1)
        for r in range(self.rows):
            for c in range(self.cols):
                self._draw_cell(r, c)

    def _redraw_cell(self, r, c):
        if 0 <= r < self.rows and 0 <= c < self.cols:
            x1, y1, x2, y2 = self._cell_rect(r, c)
            self.canvas.delete(self.canvas.find_overlapping(x1, y1, x2, y2))
            self._draw_cell(r, c)

    # ── Events ────────────────────────────────────────────────────────────────
    def _on_motion(self, event):
        nr, nc = self._rc(event)
        prev = self._hover
        if not (0 <= nr < self.rows and 0 <= nc < self.cols):
            nr, nc = None, None
        self._hover = (nr, nc) if nr is not None else None
        if prev != self._hover:
            if prev:
                self._redraw_cell(*prev)
            if self._hover:
                self._redraw_cell(*self._hover)

    def _on_leave(self, event):
        prev = self._hover
        self._hover = None
        if prev:
            self._redraw_cell(*prev)

    def _on_left(self, event):
        r, c = self._rc(event)
        if not (0 <= r < self.rows and 0 <= c < self.cols):
            return
        if self.game_over or self.flagged[r][c] or self.revealed[r][c]:
            return
        if self.first_click:
            self.first_click = False
            self._place_mines(r, c)
            self.start_time = time.time()
            self._tick()
            self._status.config(text=f"{self.total_mines} mines  •  Right-click to flag")
        self._reveal(r, c)

    def _on_right(self, event):
        r, c = self._rc(event)
        if not (0 <= r < self.rows and 0 <= c < self.cols):
            return
        if self.game_over or self.revealed[r][c]:
            return
        if self.flagged[r][c]:
            self.flagged[r][c] = False
            self.flags_used -= 1
        else:
            self.flagged[r][c] = True
            self.flags_used += 1
        self._mine_led.set(self.total_mines - self.flags_used)
        self._redraw_cell(r, c)

    # ── Mine placement ────────────────────────────────────────────────────────
    def _place_mines(self, safe_r, safe_c):
        safe = {(safe_r + dr, safe_c + dc)
                for dr in range(-1, 2) for dc in range(-1, 2)}
        pool = [(r, c) for r in range(self.rows) for c in range(self.cols)
                if (r, c) not in safe]
        self.mines = set(random.sample(pool, self.total_mines))
        for r, c in self.mines:
            self.board[r][c] = -1
        for r in range(self.rows):
            for c in range(self.cols):
                if self.board[r][c] != -1:
                    self.board[r][c] = sum(
                        (r + dr, c + dc) in self.mines
                        for dr in range(-1, 2) for dc in range(-1, 2)
                    )

    # ── Reveal / flood-fill ───────────────────────────────────────────────────
    def _reveal(self, r, c):
        stack = [(r, c)]
        while stack:
            cr, cc = stack.pop()
            if not (0 <= cr < self.rows and 0 <= cc < self.cols):
                continue
            if self.revealed[cr][cc] or self.flagged[cr][cc]:
                continue
            self.revealed[cr][cc] = True
            self._redraw_cell(cr, cc)

            if self.board[cr][cc] == -1:
                self._hit = (cr, cc)
                self._game_lost(cr, cc)
                return

            if self.board[cr][cc] == 0:
                for dr in range(-1, 2):
                    for dc in range(-1, 2):
                        if dr or dc:
                            stack.append((cr + dr, cc + dc))

        self._check_win()

    # ── Win / loss ────────────────────────────────────────────────────────────
    def _check_win(self):
        hidden = sum(not self.revealed[r][c]
                     for r in range(self.rows) for c in range(self.cols))
        if hidden == self.total_mines:
            self.game_over = True
            self._reset_btn.config(text="😎")
            for r, c in self.mines:
                if not self.flagged[r][c]:
                    self.flagged[r][c] = True
                self.board[r][c] = -2   # mark as "win mine"
                # paint green
                self._draw_win_mine(r, c)
            self._status.config(text=f"🎉  Cleared!  Time: {self.elapsed}s")
            self._show_overlay(win=True)

    def _draw_win_mine(self, r, c):
        x1, y1, x2, y2 = self._cell_rect(r, c)
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=WIN_MINE, outline="")
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        self.canvas.create_line(cx, cy - 9, cx, cy + 8, fill="#aaa", width=2)
        self.canvas.create_polygon(cx, cy - 9, cx + 9, cy - 4, cx, cy + 1,
                                   fill="#27ae60", outline="#2ecc71")
        self.canvas.create_line(cx - 5, cy + 8, cx + 5, cy + 8, fill="#aaa", width=2)

    def _game_lost(self, hit_r, hit_c):
        self.game_over = True
        self._reset_btn.config(text="😵")
        for r, c in self.mines:
            if not self.revealed[r][c]:
                self.revealed[r][c] = True
                self._redraw_cell(r, c)
        # Wrong flags
        for r in range(self.rows):
            for c in range(self.cols):
                if self.flagged[r][c] and (r, c) not in self.mines:
                    x1, y1, x2, y2 = self._cell_rect(r, c)
                    cx, cy = (x1+x2)//2, (y1+y2)//2
                    self.canvas.create_line(x1+4, y1+4, x2-4, y2-4,
                                            fill="#e74c3c", width=3)
                    self.canvas.create_line(x2-4, y1+4, x1+4, y2-4,
                                            fill="#e74c3c", width=3)
        self._status.config(text="💥  Boom! You hit a mine.")
        self._show_overlay(win=False)

    # ── In-canvas result overlay ───────────────────────────────────────────────
    def _show_overlay(self, win):
        cw = self.cols * CELL
        ch = self.rows * CELL
        cx, cy = cw // 2, ch // 2
        bw, bh = min(260, cw - 20), 100

        # dim background
        self.canvas.create_rectangle(0, 0, cw, ch,
                                     fill="#000000", stipple="gray50",
                                     outline="", tags="overlay")
        # card
        self.canvas.create_rectangle(cx - bw//2, cy - bh//2,
                                     cx + bw//2, cy + bh//2,
                                     fill="#1e2329", outline="#3a4149",
                                     width=2, tags="overlay")
        if win:
            emoji, msg, col = "🎉", f"Cleared in {self.elapsed}s!", "#27ae60"
        else:
            emoji, msg, col = "💥", "You hit a mine!", "#e74c3c"

        self.canvas.create_text(cx, cy - 22, text=emoji,
                                font=("Segoe UI Emoji", 22),
                                fill=col, tags="overlay")
        self.canvas.create_text(cx, cy + 14, text=msg,
                                font=("Segoe UI", 11, "bold"),
                                fill="#c8cdd6", tags="overlay")
        self.canvas.create_text(cx, cy + 36, text="Click 😊 to play again",
                                font=("Segoe UI", 8),
                                fill="#555d6b", tags="overlay")

    # ── Timer ─────────────────────────────────────────────────────────────────
    def _tick(self):
        if self.game_over or self.first_click:
            return
        self.elapsed = int(time.time() - self.start_time)
        self._time_led.set(min(self.elapsed, 999))
        self._tick_id = self.root.after(1000, self._tick)


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    root.configure(bg=BG)
    app = Minesweeper(root)
    root.mainloop()
