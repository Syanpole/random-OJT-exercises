import pygame
import sys
import copy
import threading
import time
import math
import json
import os
import subprocess
import urllib.parse
import urllib.request
from typing import Optional, Tuple, List, Dict, Any
from collections import defaultdict

# ── Pygame init ───────────────────────────────────────────────────────────────
pygame.init()
pygame.mixer.init()

# ── Layout constants ──────────────────────────────────────────────────────────
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 750
BOARD_SIZE = 700
SQUARE_SIZE = BOARD_SIZE // 8
BOARD_X = 30
BOARD_Y = 25
PANEL_X = BOARD_X + BOARD_SIZE + 25
PANEL_W = WINDOW_WIDTH - PANEL_X - 15

# ── Chess.com Style Colours ───────────────────────────────────────────────────
# Board colors (chess.com green theme)
LIGHT_SQ = (238, 238, 210)   # Chess.com light green-beige
DARK_SQ = (118, 150, 86)     # Chess.com green

# Alternative blue theme (toggleable)
LIGHT_SQ_BLUE = (206, 211, 219)
DARK_SQ_BLUE = (106, 135, 141)

# UI Colors
PANEL_BG = (25, 25, 25)
PANEL_SECONDARY = (35, 35, 35)
BTN_NORMAL = (56, 135, 72)      # Chess.com green
BTN_HOVER = (76, 175, 92)
BTN_DANGER = (180, 50, 50)
BTN_DANGER_HOVER = (220, 70, 70)
TEXT_DIM = (120, 120, 120)
TEXT_BRIGHT = (235, 235, 235)
TEXT_GOLD = (255, 200, 80)
HINT_COLOR = (0, 200, 200)
LAST_MOVE_LIGHT = (247, 247, 105)
LAST_MOVE_DARK = (205, 210, 106)
SELECTED_COLOR = (186, 202, 68)
CHECK_COLOR = (224, 77, 77)
ARROW_COLOR = (100, 180, 100, 180)

# ── Unicode chess glyphs ──────────────────────────────────────────────────────
GLYPHS = {
    'wK': '♔', 'wQ': '♕', 'wR': '♖', 'wB': '♗', 'wN': '♘', 'wP': '♙',
    'bK': '♚', 'bQ': '♛', 'bR': '♜', 'bB': '♝', 'bN': '♞', 'bP': '♟',
}

# ── Starting position ─────────────────────────────────────────────────────────
START_BOARD = [
    ['bR', 'bN', 'bB', 'bQ', 'bK', 'bB', 'bN', 'bR'],
    ['bP', 'bP', 'bP', 'bP', 'bP', 'bP', 'bP', 'bP'],
    [None] * 8, [None] * 8, [None] * 8, [None] * 8,
    ['wP', 'wP', 'wP', 'wP', 'wP', 'wP', 'wP', 'wP'],
    ['wR', 'wN', 'wB', 'wQ', 'wK', 'wB', 'wN', 'wR'],
]

# Opening recognition (UCI move-order prefixes)
OPENING_BOOK: List[Tuple[str, str]] = [
    ("e2e4", "King's Pawn Game"),
    ("d2d4", "Queen's Pawn Game"),
    ("c2c4", "English Opening"),
    ("g1f3", "Zukertort Opening"),
    ("e2e4 e7e5", "Open Game"),
    ("e2e4 c7c5", "Sicilian Defense"),
    ("e2e4 e7e6", "French Defense"),
    ("e2e4 c7c6", "Caro-Kann Defense"),
    ("e2e4 d7d6", "Pirc Defense"),
    ("e2e4 g7g6", "Modern Defense"),
    ("d2d4 d7d5", "Closed Game"),
    ("d2d4 g8f6", "Indian Defense"),
    ("d2d4 d7d5 c2c4", "Queen's Gambit"),
    ("d2d4 d7d5 c2c4 e7e6", "Queen's Gambit Declined"),
    ("d2d4 d7d5 c2c4 d5c4", "Queen's Gambit Accepted"),
    ("d2d4 f7f5", "Dutch Defense"),
    ("e2e4 e7e5 g1f3 b8c6 f1b5", "Ruy Lopez"),
    ("e2e4 e7e5 g1f3 b8c6 f1c4", "Italian Game"),
    ("e2e4 e7e5 g1f3 b8c6 f1c4 f8c5", "Giuoco Piano"),
    ("e2e4 e7e5 g1f3 b8c6 f1c4 g8f6", "Two Knights Defense"),
    ("e2e4 e7e5 g1f3 d7d6", "Philidor Defense"),
    ("e2e4 e7e5 g1f3 b8c6 d2d4", "Scotch Game"),
    ("e2e4 e7e5 g1f3 b8c6 d2d4 e5d4", "Scotch Game, Schmidt Variation"),
    ("e2e4 c7c5 g1f3", "Sicilian Defense, Open"),
    ("e2e4 c7c5 g1f3 d7d6", "Sicilian Defense, Najdorf Setup"),
    ("e2e4 c7c5 g1f3 b8c6", "Sicilian Defense, Classical Setup"),
    ("e2e4 c7c5 g1f3 e7e6", "Sicilian Defense, Taimanov Setup"),
    ("e2e4 e7e6 d2d4 d7d5", "French Defense"),
    ("e2e4 c7c6 d2d4 d7d5", "Caro-Kann Defense"),
    ("d2d4 g8f6 c2c4 g7g6", "King's Indian Defense"),
    ("d2d4 g8f6 c2c4 e7e6", "Nimzo/Queen's Indian Setup"),
    ("d2d4 g8f6 c2c4 e7e6 b1c3 f8b4", "Nimzo-Indian Defense"),
    ("d2d4 g8f6 c2c4 e7e6 g1f3 b7b6", "Queen's Indian Defense"),
    ("d2d4 d7d5 c2c4 c7c6", "Slav Defense"),
    ("d2d4 d7d5 c2c4 e7e6 b1c3 g8f6", "Queen's Gambit Declined"),
    ("g1f3 d7d5 g2g3", "King's Fianchetto Opening"),
]

ANIM_SECS = 0.15
FPS = 60

# ─────────────────────────────────────────────────────────────────────────────
#  Sound Manager
# ─────────────────────────────────────────────────────────────────────────────
class SoundManager:
    def __init__(self):
        self.sounds = {}
        self.enabled = True
        self._load_sounds()
    
    def _load_sounds(self):
        sound_files = {
            'move': 'move.wav',
            'capture': 'capture.wav',
            'check': 'check.wav',
            'invalid': 'invalid.wav',
            'start': 'start.wav',
        }
        for name, filepath in sound_files.items():
            try:
                import os
                if os.path.exists(filepath):
                    self.sounds[name] = pygame.mixer.Sound(filepath)
                    self.sounds[name].set_volume(0.25)
            except Exception:
                pass
    
    def play(self, sound_name: str):
        if not self.enabled:
            return
        if sound_name in self.sounds:
            try:
                self.sounds[sound_name].play()
            except Exception:
                pass
    
    def toggle(self) -> bool:
        self.enabled = not self.enabled
        return self.enabled


# ─────────────────────────────────────────────────────────────────────────────
#  Transposition Table for AI
# ─────────────────────────────────────────────────────────────────────────────
class TranspositionTable:
    def __init__(self):
        self.table: Dict[int, Tuple[int, int, Optional[Tuple[int, int, int, int]]]] = {}
        self.MAX_SIZE = 300000
    
    def store(self, hash_key: int, depth: int, value: int, move: Optional[Tuple[int, int, int, int]]):
        if len(self.table) >= self.MAX_SIZE:
            self.table.clear()
        self.table[hash_key] = (depth, value, move)
    
    def lookup(self, hash_key: int, depth: int) -> Optional[Tuple[int, Optional[Tuple[int, int, int, int]]]]:
        if hash_key in self.table:
            stored_depth, value, move = self.table[hash_key]
            if stored_depth >= depth:
                return (value, move)
        return None
    
    def clear(self):
        self.table.clear()


# ─────────────────────────────────────────────────────────────────────────────
#  Chess Engine
# ─────────────────────────────────────────────────────────────────────────────
class ChessGame:
    def __init__(self):
        self.reset()
    
    def reset(self):
        self.board = [row[:] for row in START_BOARD]
        self.turn = 'w'
        self.selected: Optional[Tuple[int, int]] = None
        self.valid_moves: List[Tuple[int, int]] = []
        self.last_move: Optional[Tuple[Tuple[int, int], Tuple[int, int]]] = None
        self.ep_target: Optional[Tuple[int, int]] = None
        self.castle = {
            'w': {'K': True, 'Q': True},
            'b': {'K': True, 'Q': True},
        }
        self.game_over = False
        self.winner: Optional[str] = None
        self.status = "White's turn"
        self.history: List[str] = []
        self.captured = {'w': [], 'b': []}
        self.in_check = False
        self.promo_pend: Optional[Tuple[int, int, str]] = None
        self.state_stack: List[Dict[str, Any]] = []
        self.halfmove_clock = 0  # For 50-move rule
        self.fullmove_number = 1
        self.move_list: List[Dict] = []  # Detailed move history
        self.position_history: List[str] = [self.position_key()]
    
    def snapshot(self) -> Dict[str, Any]:
        return {
            'board': [row[:] for row in self.board],
            'turn': self.turn,
            'last_move': self.last_move,
            'ep_target': self.ep_target,
            'castle': {'w': dict(self.castle['w']), 'b': dict(self.castle['b'])},
            'game_over': self.game_over,
            'winner': self.winner,
            'status': self.status,
            'history': self.history[:],
            'captured': {'w': self.captured['w'][:], 'b': self.captured['b'][:]},
            'in_check': self.in_check,
            'promo_pend': self.promo_pend,
            'halfmove_clock': self.halfmove_clock,
            'fullmove_number': self.fullmove_number,
            'move_list': copy.deepcopy(self.move_list),
            'position_history': self.position_history[:],
        }
    
    def restore(self, snap: Dict[str, Any]):
        self.board = [row[:] for row in snap['board']]
        self.turn = snap['turn']
        self.last_move = snap['last_move']
        self.ep_target = snap['ep_target']
        self.castle = {'w': dict(snap['castle']['w']), 'b': dict(snap['castle']['b'])}
        self.game_over = snap['game_over']
        self.winner = snap['winner']
        self.status = snap['status']
        self.history = snap['history'][:]
        self.captured = {'w': snap['captured']['w'][:], 'b': snap['captured']['b'][:]}
        self.in_check = snap['in_check']
        self.promo_pend = snap['promo_pend']
        self.halfmove_clock = snap.get('halfmove_clock', 0)
        self.fullmove_number = snap.get('fullmove_number', 1)
        self.move_list = copy.deepcopy(snap.get('move_list', []))
        self.position_history = snap.get('position_history', [self.position_key()])[:]
        self.selected = None
        self.valid_moves = []

    def insufficient_material(self) -> bool:
        """Return True if neither side has mating material."""
        pieces: List[str] = []
        bishops_w: List[Tuple[int, int]] = []
        bishops_b: List[Tuple[int, int]] = []
        knights_w = 0
        knights_b = 0

        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if not p:
                    continue
                pieces.append(p)
                if p == 'wB':
                    bishops_w.append((r, c))
                elif p == 'bB':
                    bishops_b.append((r, c))
                elif p == 'wN':
                    knights_w += 1
                elif p == 'bN':
                    knights_b += 1
                elif p[1] in ('P', 'R', 'Q'):
                    return False

        # Kings only
        if len(pieces) == 2:
            return True

        # K+minor vs K
        if len(pieces) == 3 and (knights_w + knights_b + len(bishops_w) + len(bishops_b) == 1):
            return True

        # K+B vs K+B with same-colored bishops
        if len(pieces) == 4 and len(bishops_w) == 1 and len(bishops_b) == 1 and knights_w == 0 and knights_b == 0:
            bw = (bishops_w[0][0] + bishops_w[0][1]) % 2
            bb = (bishops_b[0][0] + bishops_b[0][1]) % 2
            return bw == bb

        return False

    def position_key(self) -> str:
        """FEN-like position key without move clocks (for threefold detection)."""
        rows = []
        for r in range(8):
            empty = 0
            fen_row = []
            for c in range(8):
                piece = self.board[r][c]
                if not piece:
                    empty += 1
                    continue
                if empty:
                    fen_row.append(str(empty))
                    empty = 0
                p = piece[1]
                fen_row.append(p.upper() if piece[0] == 'w' else p.lower())
            if empty:
                fen_row.append(str(empty))
            rows.append(''.join(fen_row))

        board_part = '/'.join(rows)
        active = 'w' if self.turn == 'w' else 'b'

        castle = ''
        if self.castle['w']['K']:
            castle += 'K'
        if self.castle['w']['Q']:
            castle += 'Q'
        if self.castle['b']['K']:
            castle += 'k'
        if self.castle['b']['Q']:
            castle += 'q'
        if not castle:
            castle = '-'

        ep = '-'
        if self.ep_target:
            er, ec = self.ep_target
            ep = f"{'abcdefgh'[ec]}{8-er}"
        return f"{board_part} {active} {castle} {ep}"

    def can_claim_threefold(self) -> bool:
        key = self.position_key()
        return self.position_history.count(key) >= 3

    def claim_threefold_draw(self) -> bool:
        if not self.can_claim_threefold() or self.game_over:
            return False
        self.game_over = True
        self.winner = 'draw'
        self.status = "Draw by threefold repetition!"
        return True
    
    def push_state(self):
        self.state_stack.append(self.snapshot())
        if len(self.state_stack) > 500:
            self.state_stack.pop(0)
    
    def undo_move(self) -> bool:
        if not self.move_list:
            return False

        # Primary path: restore exact previous position captured before the last move.
        if self.state_stack:
            snap = self.state_stack.pop()
            self.restore(snap)
            # Ensure stale analysis fields don't linger after undo.
            for m in self.move_list:
                m.pop('analysis_tag', None)
                m.pop('analysis_note', None)
                m.pop('analysis_loss_cp', None)
                m.pop('analysis_candidates', None)
                m.pop('analysis_best_eval_cp', None)
                m.pop('analysis_played_eval_cp', None)
            return True

        # Fallback path for legacy/edge cases: rebuild from remaining move_list.
        remaining = copy.deepcopy(self.move_list[:-1])
        rebuilt = ChessGame()
        ok = True
        for item in remaining:
            fr, fc = item.get('from', (None, None))
            tr, tc = item.get('to', (None, None))
            if None in (fr, fc, tr, tc):
                ok = False
                break
            if not rebuilt.make_move(fr, fc, tr, tc):
                ok = False
                break
            promo = item.get('promotion')
            if rebuilt.promo_pend:
                rebuilt.promote((promo or 'Q')[0].upper())

        if not ok:
            return False

        self.restore(rebuilt.snapshot())
        return True
    
    def get_color(self, piece: Optional[str]) -> Optional[str]:
        return piece[0] if piece else None
    
    def opp(self, color: str) -> str:
        return 'b' if color == 'w' else 'w'
    
    def copy_board(self, board: List[List[Optional[str]]]) -> List[List[Optional[str]]]:
        return [row[:] for row in board]
    
    def king_pos(self, board: List[List[Optional[str]]], color: str) -> Optional[Tuple[int, int]]:
        for r in range(8):
            for c in range(8):
                if board[r][c] == color + 'K':
                    return (r, c)
        return None
    
    def raw_moves(self, board: List[List[Optional[str]]], row: int, col: int,
                  ep: Optional[Tuple[int, int]], castle: Dict) -> List[Tuple[int, int]]:
        piece = board[row][col]
        if not piece:
            return []
        
        color, ptype = piece[0], piece[1]
        moves = []
        
        def inside(r: int, c: int) -> bool:
            return 0 <= r < 8 and 0 <= c < 8
        
        if ptype == 'P':
            direction = -1 if color == 'w' else 1
            start_row = 6 if color == 'w' else 1
            new_row = row + direction
            
            if inside(new_row, col) and not board[new_row][col]:
                moves.append((new_row, col))
                if row == start_row and not board[new_row + direction][col]:
                    moves.append((new_row + direction, col))
            
            for dc in (-1, 1):
                nc = col + dc
                if inside(new_row, nc):
                    target = board[new_row][nc]
                    if target and self.get_color(target) != color:
                        moves.append((new_row, nc))
                    if ep == (new_row, nc):
                        moves.append((new_row, nc))
        
        elif ptype == 'N':
            for dr, dc in ((-2, -1), (-2, 1), (-1, -2), (-1, 2),
                          (1, -2), (1, 2), (2, -1), (2, 1)):
                r2, c2 = row + dr, col + dc
                if inside(r2, c2) and self.get_color(board[r2][c2]) != color:
                    moves.append((r2, c2))
        
        elif ptype in ('B', 'R', 'Q'):
            directions = []
            if ptype in ('B', 'Q'):
                directions += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
            if ptype in ('R', 'Q'):
                directions += [(-1, 0), (1, 0), (0, -1), (0, 1)]
            
            for dr, dc in directions:
                r2, c2 = row + dr, col + dc
                while inside(r2, c2):
                    if not board[r2][c2]:
                        moves.append((r2, c2))
                    elif self.get_color(board[r2][c2]) != color:
                        moves.append((r2, c2))
                        break
                    else:
                        break
                    r2 += dr
                    c2 += dc
        
        elif ptype == 'K':
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    r2, c2 = row + dr, col + dc
                    if inside(r2, c2) and self.get_color(board[r2][c2]) != color:
                        moves.append((r2, c2))
            
            back_rank = 7 if color == 'w' else 0
            if row == back_rank and col == 4:
                if castle[color]['K'] and not board[back_rank][5] and not board[back_rank][6]:
                    if not self.sq_attacked(board, back_rank, 4, color) and \
                       not self.sq_attacked(board, back_rank, 5, color):
                        moves.append((back_rank, 6))
                
                if castle[color]['Q'] and not board[back_rank][3] and \
                   not board[back_rank][2] and not board[back_rank][1]:
                    if not self.sq_attacked(board, back_rank, 4, color) and \
                       not self.sq_attacked(board, back_rank, 3, color):
                        moves.append((back_rank, 2))
        
        return moves
    
    def sq_attacked(self, board: List[List[Optional[str]]], row: int, col: int,
                    by_color: str) -> bool:
        opponent = self.opp(by_color)
        no_castle = {'w': {'K': False, 'Q': False}, 'b': {'K': False, 'Q': False}}
        
        for r in range(8):
            for c in range(8):
                if self.get_color(board[r][c]) == opponent:
                    if (row, col) in self.raw_moves(board, r, c, None, no_castle):
                        return True
        return False
    
    def in_check_state(self, board: List[List[Optional[str]]], color: str) -> bool:
        kp = self.king_pos(board, color)
        return kp is None or self.sq_attacked(board, kp[0], kp[1], color)
    
    def apply_move(self, board: List[List[Optional[str]]], fr: int, fc: int,
                   tr: int, tc: int, ep: Optional[Tuple[int, int]]):
        piece = board[fr][fc]
        color, ptype = piece[0], piece[1]
        board[tr][tc] = piece
        board[fr][fc] = None
        
        if ptype == 'P' and ep == (tr, tc):
            board[fr][tc] = None
        
        if ptype == 'K':
            back_rank = 7 if color == 'w' else 0
            if fc == 4 and tc == 6 and fr == back_rank:
                board[back_rank][5] = color + 'R'
                board[back_rank][7] = None
            elif fc == 4 and tc == 2 and fr == back_rank:
                board[back_rank][3] = color + 'R'
                board[back_rank][0] = None
    
    def legal_moves(self, row: int, col: int) -> List[Tuple[int, int]]:
        piece = self.board[row][col]
        if not piece:
            return []
        
        color = piece[0]
        result = []
        
        for (tr, tc) in self.raw_moves(self.board, row, col, self.ep_target, self.castle):
            nb = self.copy_board(self.board)
            self.apply_move(nb, row, col, tr, tc, self.ep_target)
            if not self.in_check_state(nb, color):
                result.append((tr, tc))
        
        return result
    
    def all_legal_moves(self) -> List[Tuple[int, int, int, int]]:
        """Get all legal moves for current player."""
        moves = []
        for r in range(8):
            for c in range(8):
                if self.get_color(self.board[r][c]) == self.turn:
                    for (tr, tc) in self.legal_moves(r, c):
                        moves.append((r, c, tr, tc))
        return moves
    
    def make_move(self, fr: int, fc: int, tr: int, tc: int):
        self.push_state()
        
        piece = self.board[fr][fc]
        color, ptype = piece[0], piece[1]
        opponent = self.opp(color)
        
        captured = self.board[tr][tc]
        ep_capture = None
        
        # Track if this is a capture or pawn move (for 50-move rule)
        is_capture_or_pawn = (ptype == 'P' or captured is not None)
        
        if ptype == 'P' and self.ep_target == (tr, tc):
            captured = self.board[fr][tc]
            ep_capture = captured
        
        self.apply_move(self.board, fr, fc, tr, tc, self.ep_target)
        
        if ptype == 'P' and self.ep_target == (tr, tc):
            self.board[fr][tc] = None
        
        if captured:
            self.captured[color].append(captured)
        
        # Update castling rights
        if ptype == 'K':
            self.castle[color]['K'] = self.castle[color]['Q'] = False
        if ptype == 'R':
            back_rank = 7 if color == 'w' else 0
            if fr == back_rank and fc == 7:
                self.castle[color]['K'] = False
            if fr == back_rank and fc == 0:
                self.castle[color]['Q'] = False
        
        opp_rank = 0 if color == 'w' else 7
        if tr == opp_rank and tc == 7:
            self.castle[opponent]['K'] = False
        if tr == opp_rank and tc == 0:
            self.castle[opponent]['Q'] = False
        
        # En passant target
        self.ep_target = ((fr + tr) // 2, fc) if ptype == 'P' and abs(tr - fr) == 2 else None
        
        # Update 50-move clock
        if is_capture_or_pawn:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1
        
        # Update fullmove number
        if color == 'b':
            self.fullmove_number += 1
        
        # Move notation
        files = 'abcdefgh'
        notation = self._get_notation(fr, fc, tr, tc, piece, captured, ep_capture)
        self.history.append(notation)
        self.last_move = ((fr, fc), (tr, tc))
        self.move_list.append({
            'from': (fr, fc),
            'to': (tr, tc),
            'piece': piece,
            'captured': captured,
            'notation': notation,
            'color': color,
        })
        
        # Pawn promotion
        if ptype == 'P' and (tr == 0 or tr == 7):
            self.promo_pend = (tr, tc, color)
        else:
            self.end_turn()
        return True
    
    def _get_notation(self, fr: int, fc: int, tr: int, tc: int, 
                      piece: str, captured, ep_capture) -> str:
        files = 'abcdefgh'
        ptype = piece[1]
        
        if ptype == 'K' and abs(fc - tc) == 2:
            return 'O-O' if tc > fc else 'O-O-O'
        
        notation = ''
        if ptype != 'P':
            notation += ptype
        
        # Add disambiguation if needed
        if ptype != 'P':
            same_piece_moves = []
            for r in range(8):
                for c in range(8):
                    if (r, c) != (fr, fc) and self.get_color(self.board[r][c]) == piece[0]:
                        if self.board[r][c] == piece:
                            if (tr, tc) in self.raw_moves(self.board, r, c, self.ep_target, self.castle):
                                nb = self.copy_board(self.board)
                                self.apply_move(nb, r, c, tr, tc, self.ep_target)
                                if not self.in_check_state(nb, piece[0]):
                                    same_piece_moves.append((r, c))
            
            if same_piece_moves:
                same_file = any(c == fc for _, c in same_piece_moves)
                same_rank = any(r == fr for r, _ in same_piece_moves)
                if not same_file:
                    notation += files[fc]
                elif not same_rank:
                    notation += str(8 - fr)
                else:
                    notation += files[fc] + str(8 - fr)
        
        elif captured or ep_capture:
            notation += files[fc]
        
        if captured or ep_capture:
            notation += 'x'
        
        notation += files[tc] + str(8 - tr)
        
        return notation
    
    def promote(self, piece_type: str):
        if self.promo_pend:
            r, c, color = self.promo_pend
            old_piece = self.board[r][c]
            self.board[r][c] = color + piece_type
            self.promo_pend = None
            # Update last move notation with promotion
            if self.move_list:
                self.move_list[-1]['promotion'] = piece_type
                self.history[-1] += '=' + piece_type
            self.end_turn()
    
    def end_turn(self):
        self.turn = self.opp(self.turn)
        self.selected = None
        self.valid_moves = []
        self.in_check = self.in_check_state(self.board, self.turn)
        self.position_history.append(self.position_key())
        
        any_legal = any(
            self.legal_moves(r, c)
            for r in range(8) for c in range(8)
            if self.get_color(self.board[r][c]) == self.turn
        )
        
        # Check for 50-move rule
        if self.halfmove_clock >= 100:
            self.game_over = True
            self.winner = 'draw'
            self.status = "Draw by 50-move rule!"
            return

        # Check for insufficient material
        if self.insufficient_material():
            self.game_over = True
            self.winner = 'draw'
            self.status = "Draw by insufficient material!"
            return

        if not any_legal:
            self.game_over = True
            if self.in_check:
                self.winner = self.opp(self.turn)
                winner_name = 'White' if self.winner == 'w' else 'Black'
                self.status = f"Checkmate! {winner_name} wins!"
            else:
                self.winner = 'draw'
                self.status = "Stalemate! It's a draw!"
        else:
            who = 'White' if self.turn == 'w' else 'Black'
            self.status = f"{who} is in Check!" if self.in_check else f"{who}'s turn"
            if self.can_claim_threefold():
                self.status += " | Threefold claim available"

    def to_fen(self) -> str:
        rows = []
        for r in range(8):
            empty = 0
            fen_row = []
            for c in range(8):
                piece = self.board[r][c]
                if not piece:
                    empty += 1
                    continue
                if empty:
                    fen_row.append(str(empty))
                    empty = 0
                p = piece[1]
                fen_row.append(p.upper() if piece[0] == 'w' else p.lower())
            if empty:
                fen_row.append(str(empty))
            rows.append(''.join(fen_row))

        board_part = '/'.join(rows)
        active = 'w' if self.turn == 'w' else 'b'

        castle = ''
        if self.castle['w']['K']:
            castle += 'K'
        if self.castle['w']['Q']:
            castle += 'Q'
        if self.castle['b']['K']:
            castle += 'k'
        if self.castle['b']['Q']:
            castle += 'q'
        if not castle:
            castle = '-'

        ep = '-'
        if self.ep_target:
            er, ec = self.ep_target
            ep = f"{'abcdefgh'[ec]}{8-er}"

        return f"{board_part} {active} {castle} {ep} {self.halfmove_clock} {self.fullmove_number}"


# ─────────────────────────────────────────────────────────────────────────────
#  Enhanced Move Advisor (Strong AI)
# ─────────────────────────────────────────────────────────────────────────────
class MoveAdvisor:
    PIECE_VAL = {'P': 100, 'N': 320, 'B': 330, 'R': 500, 'Q': 900, 'K': 20000}
    
    # Piece-square tables (optimized for middle game)
    PST_MG = {
        'P': [
            [0,  0,  0,  0,  0,  0,  0,  0],
            [50, 50, 50, 50, 50, 50, 50, 50],
            [10, 10, 20, 30, 30, 20, 10, 10],
            [5,  5, 10, 25, 25, 10,  5,  5],
            [0,  0,  0, 20, 20,  0,  0,  0],
            [5, -5, -10,  0,  0, -10, -5,  5],
            [5, 10, 10, -20, -20, 10, 10,  5],
            [0,  0,  0,  0,  0,  0,  0,  0],
        ],
        'N': [
            [-50, -40, -30, -30, -30, -30, -40, -50],
            [-40, -20,  0,  0,  0,  0, -20, -40],
            [-30,  0, 10, 15, 15, 10,  0, -30],
            [-30,  5, 15, 20, 20, 15,  5, -30],
            [-30,  0, 15, 20, 20, 15,  0, -30],
            [-30,  5, 10, 15, 15, 10,  5, -30],
            [-40, -20,  0,  5,  5,  0, -20, -40],
            [-50, -40, -30, -30, -30, -30, -40, -50],
        ],
        'B': [
            [-20, -10, -10, -10, -10, -10, -10, -20],
            [-10,  0,  0,  0,  0,  0,  0, -10],
            [-10,  0,  5, 10, 10,  5,  0, -10],
            [-10,  5,  5, 10, 10,  5,  5, -10],
            [-10,  0, 10, 10, 10, 10,  0, -10],
            [-10, 10, 10, 10, 10, 10, 10, -10],
            [-10,  5,  0,  0,  0,  0,  5, -10],
            [-20, -10, -10, -10, -10, -10, -10, -20],
        ],
        'R': [
            [0,  0,  0,  0,  0,  0,  0,  0],
            [5, 10, 10, 10, 10, 10, 10,  5],
            [-5,  0,  0,  0,  0,  0,  0, -5],
            [-5,  0,  0,  0,  0,  0,  0, -5],
            [-5,  0,  0,  0,  0,  0,  0, -5],
            [-5,  0,  0,  0,  0,  0,  0, -5],
            [-5,  0,  0,  0,  0,  0,  0, -5],
            [0,  0,  0,  5,  5,  0,  0,  0],
        ],
        'Q': [
            [-20, -10, -10, -5, -5, -10, -10, -20],
            [-10,  0,  0,  0,  0,  0,  0, -10],
            [-10,  0,  5,  5,  5,  5,  0, -10],
            [-5,  0,  5,  5,  5,  5,  0, -5],
            [0,  0,  5,  5,  5,  5,  0, -5],
            [-10,  5,  5,  5,  5,  5,  0, -10],
            [-10,  0,  5,  0,  0,  0,  0, -10],
            [-20, -10, -10, -5, -5, -10, -10, -20],
        ],
        'K': [
            [-30, -40, -40, -50, -50, -40, -40, -30],
            [-30, -40, -40, -50, -50, -40, -40, -30],
            [-30, -40, -40, -50, -50, -40, -40, -30],
            [-30, -40, -40, -50, -50, -40, -40, -30],
            [-20, -30, -30, -40, -40, -30, -30, -20],
            [-10, -20, -20, -20, -20, -20, -20, -10],
            [20, 20,  0,  0,  0,  0, 20, 20],
            [20, 30, 10,  0,  0, 10, 30, 20],
        ],
    }
    
    # Endgame king PST (king should be active in endgame)
    PST_KING_EG = [
        [-50, -40, -30, -20, -20, -30, -40, -50],
        [-30, -20, -10,  0,   0, -10, -20, -30],
        [-30, -10,  20,  30,  30,  20, -10, -30],
        [-30, -10,  30,  40,  40,  30, -10, -30],
        [-30, -10,  30,  40,  40,  30, -10, -30],
        [-30, -10,  20,  30,  30,  20, -10, -30],
        [-30, -30,  0,   0,   0,   0, -30, -30],
        [-50, -30, -30, -30, -30, -30, -30, -50],
    ]
    
    def __init__(self):
        self.transposition_table = TranspositionTable()
        self.nodes_searched = 0
        self.search_start_time = 0
        self.max_search_time = 2.5  # seconds
    
    def _hash_board(self, game: ChessGame) -> int:
        """Generate a hash key for the current position."""
        hash_key = 0
        for r in range(8):
            for c in range(8):
                piece = game.board[r][c]
                if piece:
                    piece_hash = hash(piece + str(r) + str(c))
                    hash_key ^= piece_hash
        hash_key ^= hash(game.turn)
        hash_key ^= hash(str(game.castle))
        if game.ep_target:
            hash_key ^= hash(str(game.ep_target))
        return hash_key & 0xFFFFFFFFFFFFFFFF
    
    def evaluate(self, game: ChessGame) -> int:
        """Enhanced evaluation with mobility, king safety, and pawn structure."""
        score = 0
        white_material = 0
        black_material = 0
        white_mobility = 0
        black_mobility = 0
        white_pawn_structure = 0
        black_pawn_structure = 0
        
        # Count pieces for endgame detection
        piece_count = sum(1 for r in range(8) for c in range(8) if game.board[r][c])
        is_endgame = piece_count <= 12
        
        for r in range(8):
            for c in range(8):
                p = game.board[r][c]
                if not p:
                    continue
                
                color, ptype = p[0], p[1]
                val = self.PIECE_VAL[ptype]
                
                # Piece-square table
                if ptype == 'K' and is_endgame:
                    pst_r = r if color == 'w' else (7 - r)
                    pst = self.PST_KING_EG[pst_r][c]
                else:
                    pst_r = (7 - r) if color == 'w' else r
                    pst = self.PST_MG[ptype][pst_r][c]
                
                piece_score = val + pst
                
                if color == 'w':
                    score += piece_score
                    white_material += val
                    # Mobility (use pseudo-legal moves for speed in evaluation)
                    if ptype in ('N', 'B', 'R', 'Q', 'K'):
                        white_mobility += len(game.raw_moves(game.board, r, c, game.ep_target, game.castle))
                    # Pawn structure bonuses
                    if ptype == 'P':
                        # Central pawns
                        if 2 <= c <= 5:
                            white_pawn_structure += 10
                        # Connected pawns
                        if c > 0 and game.board[r][c-1] == 'wP':
                            white_pawn_structure += 15
                        if c < 7 and game.board[r][c+1] == 'wP':
                            white_pawn_structure += 15
                        # Passed pawn bonus
                        is_passed = True
                        for rr in range(r):
                            if game.board[rr][c] == 'bP':
                                is_passed = False
                                break
                            if c > 0 and game.board[rr][c-1] == 'bP':
                                is_passed = False
                                break
                            if c < 7 and game.board[rr][c+1] == 'bP':
                                is_passed = False
                                break
                        if is_passed:
                            white_pawn_structure += 20 * (7 - r)
                else:
                    score -= piece_score
                    black_material += val
                    if ptype in ('N', 'B', 'R', 'Q', 'K'):
                        black_mobility += len(game.raw_moves(game.board, r, c, game.ep_target, game.castle))
                    if ptype == 'P':
                        if 2 <= c <= 5:
                            black_pawn_structure += 10
                        if c > 0 and game.board[r][c-1] == 'bP':
                            black_pawn_structure += 15
                        if c < 7 and game.board[r][c+1] == 'bP':
                            black_pawn_structure += 15
                        is_passed = True
                        for rr in range(r, 8):
                            if game.board[rr][c] == 'wP':
                                is_passed = False
                                break
                            if c > 0 and game.board[rr][c-1] == 'wP':
                                is_passed = False
                                break
                            if c < 7 and game.board[rr][c+1] == 'wP':
                                is_passed = False
                                break
                        if is_passed:
                            black_pawn_structure += 20 * r
        
        # Add mobility bonus (more important in middlegame)
        mobility_bonus = 3 if not is_endgame else 1
        score += (white_mobility - black_mobility) * mobility_bonus
        
        # Add pawn structure bonus
        score += (white_pawn_structure - black_pawn_structure)
        
        # King safety (castled kings are safer)
        if game.castle['w']['K'] or game.castle['w']['Q']:
            score += 15
        if game.castle['b']['K'] or game.castle['b']['Q']:
            score -= 15
        
        # Check bonus
        if game.in_check:
            if game.turn == 'w':
                score -= 20
            else:
                score += 20
        
        # Tempo bonus
        if game.turn == 'w':
            score += 5
        else:
            score -= 5
        
        return score
    
    def _clone(self, game: ChessGame) -> ChessGame:
        g = object.__new__(ChessGame)
        g.board = [row[:] for row in game.board]
        g.turn = game.turn
        g.ep_target = game.ep_target
        g.castle = {'w': dict(game.castle['w']), 'b': dict(game.castle['b'])}
        g.game_over = game.game_over
        g.winner = game.winner
        g.in_check = game.in_check
        g.selected = None
        g.valid_moves = []
        g.last_move = None
        g.status = ''
        g.history = []
        g.captured = {'w': [], 'b': []}
        g.promo_pend = None
        g.halfmove_clock = game.halfmove_clock
        g.fullmove_number = game.fullmove_number
        g.position_history = game.position_history[:] if hasattr(game, 'position_history') else [g.position_key()]
        g.move_list = []
        g.state_stack = []
        return g
    
    def _get_move_data(self, game: ChessGame, fr: int, fc: int,
                       tr: int, tc: int) -> Dict[str, Any]:
        piece = game.board[fr][fc]
        captured = game.board[tr][tc]
        color, ptype = piece[0], piece[1]
        
        move_data = {
            'from': (fr, fc),
            'to': (tr, tc),
            'piece': piece,
            'captured': captured,
            'ep': game.ep_target,
            'castle': {'w': dict(game.castle['w']), 'b': dict(game.castle['b'])},
            'ep_capture': None,
            'castle_rook': None,
            'turn': game.turn,
            'game_over': game.game_over,
            'winner': game.winner,
            'in_check': game.in_check,
        }
        
        if ptype == 'P' and game.ep_target == (tr, tc):
            move_data['ep_capture'] = game.board[fr][tc]
        
        if ptype == 'K':
            back_rank = 7 if color == 'w' else 0
            if fc == 4 and tc == 6 and fr == back_rank:
                move_data['castle_rook'] = ((back_rank, 7), color + 'R')
            elif fc == 4 and tc == 2 and fr == back_rank:
                move_data['castle_rook'] = ((back_rank, 0), color + 'R')
        
        return move_data
    
    def _make_move(self, game: ChessGame, fr: int, fc: int, tr: int, tc: int) -> None:
        game.apply_move(game.board, fr, fc, tr, tc, game.ep_target)
        piece = game.board[tr][tc]
        if not piece:
            return
        
        color, ptype = piece[0], piece[1]
        opponent = self.opp(color)
        
        if ptype == 'K':
            game.castle[color]['K'] = game.castle[color]['Q'] = False
        if ptype == 'R':
            back_rank = 7 if color == 'w' else 0
            if fr == back_rank and fc == 7:
                game.castle[color]['K'] = False
            if fr == back_rank and fc == 0:
                game.castle[color]['Q'] = False
        
        orank = 0 if color == 'w' else 7
        if tr == orank and tc == 7:
            game.castle[opponent]['K'] = False
        if tr == orank and tc == 0:
            game.castle[opponent]['Q'] = False
        
        game.ep_target = ((fr + tr) // 2, fc) if ptype == 'P' and abs(tr - fr) == 2 else None
        
        # Auto-promote to Queen for search
        if ptype == 'P' and (tr == 0 or tr == 7):
            game.board[tr][tc] = color + 'Q'
        
        game.turn = opponent
        game.in_check = game.in_check_state(game.board, opponent)
        
        any_legal = any(
            game.legal_moves(r, col)
            for r in range(8) for col in range(8)
            if game.get_color(game.board[r][col]) == opponent
        )
        if not any_legal:
            game.game_over = True
            game.winner = color if game.in_check else 'draw'
    
    def _unmake_move(self, game: ChessGame, move_data: Dict[str, Any]) -> None:
        fr, fc = move_data['from']
        tr, tc = move_data['to']
        
        game.board[fr][fc] = move_data['piece']
        game.board[tr][tc] = move_data['captured']
        
        if move_data.get('ep_capture'):
            game.board[fr][tc] = move_data['ep_capture']
        
        if move_data.get('castle_rook'):
            rook_pos, rook_piece = move_data['castle_rook']
            game.board[rook_pos[0]][rook_pos[1]] = rook_piece
        
        game.ep_target = move_data['ep']
        game.castle = move_data['castle']
        game.turn = move_data['turn']
        game.game_over = move_data['game_over']
        game.winner = move_data['winner']
        game.in_check = game.in_check_state(game.board, game.turn)
    
    def opp(self, color: str) -> str:
        return 'b' if color == 'w' else 'w'
    
    def _mvv_lva_score(self, game: ChessGame, move: Tuple[int, int, int, int]) -> int:
        """Most Valuable Victim - Least Valuable Attacker ordering."""
        fr, fc, tr, tc = move
        attacker = game.board[fr][fc]
        victim = game.board[tr][tc]

        def piece_value(piece) -> int:
            if not piece:
                return 0
            # Board pieces are usually like 'wP'/'bQ', but keep this robust.
            ptype = piece[1] if isinstance(piece, str) and len(piece) > 1 else piece[0]
            return self.PIECE_VAL.get(ptype, 0)
        
        if not victim:
            # Check for en passant
            if attacker and attacker[1] == 'P' and game.ep_target == (tr, tc):
                victim = 'bP' if attacker[0] == 'w' else 'wP'
            else:
                return 0
        
        attacker_val = piece_value(attacker)
        victim_val = piece_value(victim)
        
        return victim_val * 10 - attacker_val
    
    def _all_moves(self, game: ChessGame) -> List[Tuple[int, int, int, int]]:
        color = game.turn
        moves = []
        for r in range(8):
            for c in range(8):
                if game.get_color(game.board[r][c]) == color:
                    for (tr, tc) in game.legal_moves(r, c):
                        moves.append((r, c, tr, tc))
        
        # Sort by MVV-LVA for better alpha-beta pruning
        moves.sort(key=lambda m: self._mvv_lva_score(game, m), reverse=True)
        
        # Add killer moves from transposition table
        hash_key = self._hash_board(game)
        lookup = self.transposition_table.lookup(hash_key, 1)
        if lookup and lookup[1]:
            best = lookup[1]
            if best in moves:
                moves.remove(best)
                moves.insert(0, best)
        
        return moves
    
    def _quiescence(self, game: ChessGame, alpha: int, beta: int, maximizing: bool) -> int:
        """Quiescence search to avoid horizon effect."""
        # Time check
        if time.time() - self.search_start_time > self.max_search_time:
            return self.evaluate(game)
        
        stand_pat = self.evaluate(game)
        
        if maximizing:
            if stand_pat >= beta:
                return beta
            if alpha < stand_pat:
                alpha = stand_pat
        else:
            if stand_pat <= alpha:
                return alpha
            if beta > stand_pat:
                beta = stand_pat
        
        color = game.turn
        # Only search captures in quiescence
        for r in range(8):
            for c in range(8):
                if game.get_color(game.board[r][c]) == color:
                    for (tr, tc) in game.legal_moves(r, c):
                        if game.board[tr][tc] or (game.board[r][c][1] == 'P' and game.ep_target == (tr, tc)):
                            move_data = self._get_move_data(game, r, c, tr, tc)
                            self._make_move(game, r, c, tr, tc)
                            
                            score = self._quiescence(game, alpha, beta, not maximizing)
                            
                            self._unmake_move(game, move_data)
                            
                            if maximizing:
                                if score >= beta:
                                    return beta
                                if score > alpha:
                                    alpha = score
                            else:
                                if score <= alpha:
                                    return alpha
                                if score < beta:
                                    beta = score
        
        return alpha if maximizing else beta
    
    def _time_up(self) -> bool:
        return time.time() - self.search_start_time > self.max_search_time
    
    def minimax(self, game: ChessGame, depth: int, alpha: int, beta: int,
                maximizing: bool, root: bool = False) -> Tuple[int, Optional[Tuple[int, int, int, int]]]:
        """Minimax with alpha-beta pruning, iterative deepening ready."""
        self.nodes_searched += 1
        
        # Time check
        if self._time_up():
            return self.evaluate(game), None
        
        # Check transposition table
        if not root:
            hash_key = self._hash_board(game)
            lookup = self.transposition_table.lookup(hash_key, depth)
            if lookup:
                return lookup[0], lookup[1]
        
        if depth == 0 or game.game_over:
            return self._quiescence(game, alpha, beta, maximizing), None
        
        moves = self._all_moves(game)
        if not moves:
            in_check = game.in_check_state(game.board, game.turn)
            if in_check:
                mate_score = 30000 - depth
                return (-mate_score if maximizing else mate_score), None
            return 0, None
        
        best_move = moves[0]
        best_val = -99999 if maximizing else 99999
        
        for m in moves:
            if self._time_up():
                break
            
            move_data = self._get_move_data(game, *m)
            self._make_move(game, *m)
            
            val, _ = self.minimax(game, depth - 1, alpha, beta, not maximizing, root=False)
            
            self._unmake_move(game, move_data)
            
            if maximizing:
                if val > best_val:
                    best_val, best_move = val, m
                alpha = max(alpha, best_val)
            else:
                if val < best_val:
                    best_val, best_move = val, m
                beta = min(beta, best_val)
            
            if beta <= alpha:
                break
        
        # Store in transposition table
        if not root:
            hash_key = self._hash_board(game)
            self.transposition_table.store(hash_key, depth, best_val, best_move)
        
        return best_val, best_move
    
    def iterative_deepening(self, game: ChessGame, max_depth: int) -> Tuple[Optional[Tuple[int, int, int, int]], int]:
        """Iterative deepening search - searches deeper until time runs out."""
        self.search_start_time = time.time()
        self.nodes_searched = 0
        self.transposition_table.clear()
        
        best_move = None
        best_score = 0
        maximizing = (game.turn == 'w')
        
        for depth in range(1, max_depth + 1):
            score, move = self.minimax(game, depth, -99999, 99999, maximizing, root=True)

            # Keep the best fully computed move so far.
            if move:
                best_move = move
                best_score = score
            
            if self._time_up():
                break
            
            # If we found a very good move, we can stop early
            if abs(best_score) > 15000:  # Checkmate or near
                break
        
        return best_move, best_score
    
    def best_move(self, game: ChessGame, depth: int = 4) -> Tuple[Optional[Tuple[int, int, int, int]], int]:
        """Find the best move using iterative deepening."""
        return self.iterative_deepening(game, max_depth=depth)


# ─────────────────────────────────────────────────────────────────────────────
#  UI / Renderer (Chess.com Style)
# ─────────────────────────────────────────────────────────────────────────────
class ChessUI:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Chess - Enhanced")
        self.clock = pygame.time.Clock()
        self.game = ChessGame()
        self.sound_manager = SoundManager()
        
        # Fonts
        glyph_families = "segoeuisymbol,symbola,noto sans symbols,freesans"
        self.f_piece = pygame.font.SysFont(glyph_families, SQUARE_SIZE - 8)
        self.f_piece_large = pygame.font.SysFont(glyph_families, SQUARE_SIZE - 2)
        self.f_cap = pygame.font.SysFont(glyph_families, 22)
        self.f_tiny = pygame.font.SysFont("segoeui,arial", 16)
        self.f_small = pygame.font.SysFont("segoeui,arial", 18)
        self.f_med = pygame.font.SysFont("segoeui,arial", 24, bold=True)
        self.f_big = pygame.font.SysFont("segoeui,arial", 38, bold=True)
        self.f_title = pygame.font.SysFont("segoeui,arial", 52, bold=True)
        self.f_rating = pygame.font.SysFont("segoeui,arial", 28, bold=True)
        self.piece_images = self._load_piece_images()
        
        # Reusable surfaces
        self.hl_sq = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        self.dot_sq = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        self.arrow_surface = pygame.Surface((BOARD_SIZE, BOARD_SIZE), pygame.SRCALPHA)
        
        # Animation state
        self.animating = False
        self.anim_piece: Optional[str] = None
        self.anim_fp = self.anim_tp = (0, 0)
        self.anim_t = 0.0
        self.anim_cb = None
        
        # Promotion UI
        self.promo_rects: Dict[str, pygame.Rect] = {}
        
        # Buttons - compact layout
        btn_w = PANEL_W
        btn_h = 40
        btn_gap = 6
        btn_step = btn_h + btn_gap
        btn_y_start = 180
        # Core gameplay buttons
        self.btn_new = pygame.Rect(PANEL_X, btn_y_start, btn_w, btn_h)
        self.btn_undo = pygame.Rect(PANEL_X, btn_y_start + btn_step, btn_w, btn_h)
        self.btn_hint = pygame.Rect(PANEL_X, btn_y_start + btn_step * 2, btn_w, btn_h)
        # Settings panel toggle
        self.btn_settings = pygame.Rect(PANEL_X + PANEL_W - 50, 15, 40, 40)
        self.settings_shown = False
        # Advanced settings buttons (only shown when settings_shown)
        self.btn_mode = pygame.Rect(PANEL_X, btn_y_start + btn_step * 3, btn_w, btn_h)
        self.btn_side = pygame.Rect(PANEL_X, btn_y_start + btn_step * 4, btn_w, btn_h)
        self.btn_diff = pygame.Rect(PANEL_X, btn_y_start + btn_step * 5, btn_w, btn_h)
        self.btn_engine = pygame.Rect(PANEL_X, btn_y_start + btn_step * 6, btn_w, btn_h)
        self.btn_theme = pygame.Rect(PANEL_X, btn_y_start + btn_step * 7, btn_w, btn_h)
        self.btn_elo = pygame.Rect(PANEL_X, btn_y_start + btn_step * 8, btn_w, btn_h)
        self.btn_time = pygame.Rect(PANEL_X, btn_y_start + btn_step * 9, btn_w, btn_h)
        self.btn_timer_toggle = pygame.Rect(PANEL_X, btn_y_start + btn_step * 10, btn_w, btn_h)
        self.btn_claim_draw = pygame.Rect(PANEL_X, btn_y_start + btn_step * 11, btn_w, btn_h)
        self.btn_resign = pygame.Rect(PANEL_X, btn_y_start + btn_step * 11, btn_w, btn_h)

        # Game-over action row
        self.btn_go_rematch = pygame.Rect(0, 0, 0, 0)
        self.btn_go_analyze = pygame.Rect(0, 0, 0, 0)
        self.btn_go_export = pygame.Rect(0, 0, 0, 0)
        
        # Game settings
        self.mode = 'pvai'
        self.ai_color = 'b'
        self.ai_difficulty = 'Master'
        self.ai_depths = {
            'Easy': 3,
            'Medium': 4,
            'Hard': 5,
            'Expert': 6,
            'Master': 8,
        }
        self.ai_time_budgets = {
            'Easy': 0.6,
            'Medium': 1.0,
            'Hard': 1.6,
            'Expert': 2.2,
            'Master': 3.0,
        }
        self.ai_ratings = {
            'Easy': '1200',
            'Medium': '1500',
            'Hard': '1800',
            'Expert': '2100',
            'Master': '2400',
        }
        self.ai_elo_by_difficulty = {
            'Easy': 1500,
            'Medium': 1800,
            'Hard': 2400,
            'Expert': 2800,
            'Master': 3190,
        }
        self.ai_elo_presets = [1320, 1500, 1800, 2100, 2400, 2700, 3000, 3190]
        self.ai_elo = self.ai_elo_by_difficulty[self.ai_difficulty]
        self.ai_thinking = False
        self.ai_move: Optional[Tuple[int, int, int, int]] = None
        self.ai_move_promo: Optional[str] = None
        self.ai_last_think_secs: Optional[float] = None
        self.ai_last_score: Optional[int] = None
        self.ai_last_uci_depth: Optional[int] = None
        self.ai_last_uci_nodes: Optional[int] = None
        self.ai_last_uci_nps: Optional[int] = None
        self._ai_lock = threading.Lock()
        self._ai_job_id = 0
        self.ai_debug_logs = True
        self.ai_no_move_pending = False
        self.move_logs_enabled = True
        self.stockfish_api_url = 'https://stockfish.online/api/s/v2.php'
        self.stockfish_uci_path = self._detect_stockfish_exe()
        self.ai_backend = 'uci' if self.stockfish_uci_path else 'local'  # 'local', 'api', or 'uci'
        
        self.board_theme = 'green'  # 'green' or 'blue'
        
        # Advisor
        self.advisor = MoveAdvisor()
        self.hint_move: Optional[Tuple[int, int, int, int]] = None
        self.hint_score: Optional[int] = None
        self.hint_thinking = False
        self._hint_lock = threading.Lock()
        
        # Drag and drop
        self.dragging = False
        self.drag_piece: Optional[str] = None
        self.drag_start: Optional[Tuple[int, int]] = None
        self.drag_pos: Optional[Tuple[int, int]] = None
        self.drag_legal_moves: List[Tuple[int, int]] = []
        
        # Player info (chess.com style)
        self.player_names = {
            'w': 'White',
            'b': 'AI' if self.mode == 'pvai' else 'Black',
        }
        self.player_ratings = {
            'w': '1500',
            'b': str(self.ai_elo) if self.mode == 'pvai' else '1500',
        }
        
        # Timers
        self.time_controls = [
            {'name': 'Bullet 1+0', 'base': 60, 'inc': 0},
            {'name': 'Bullet 1+2', 'base': 60, 'inc': 2},
            {'name': 'Blitz 3+0', 'base': 180, 'inc': 0},
            {'name': 'Blitz 3+2', 'base': 180, 'inc': 2},
            {'name': 'Blitz 5+0', 'base': 300, 'inc': 0},
            {'name': 'Rapid 10+0', 'base': 600, 'inc': 0},
        ]
        self.time_control_idx = 5  # Rapid 10+0 default
        tc = self.time_controls[self.time_control_idx]
        self.time_base_seconds = float(tc['base'])
        self.time_increment = float(tc['inc'])
        self.timers = {'w': self.time_base_seconds, 'b': self.time_base_seconds}
        self.timer_enabled = True
        self.timer_running = False
        self.last_tick = time.time()
        self.game.status = "Press Play to start"

        # Visual FX / analysis state
        self.last_move_arrow_phase = 0.0
        self.check_pulse_phase = 0.0
        self.capture_bursts: List[Dict[str, Any]] = []
        self.post_analysis_enabled = False
        self.analysis_busy = False
        self.analysis_start_time = None
        self.eval_trend: List[int] = []
        self.analysis_move_idx = -1
        self.analysis_board: Optional[ChessGame] = None
        self.analysis_show_best = True
        self.btn_an_prev = pygame.Rect(0, 0, 0, 0)
        self.btn_an_next = pygame.Rect(0, 0, 0, 0)
        self.btn_an_best = pygame.Rect(0, 0, 0, 0)
        self.btn_an_exit = pygame.Rect(0, 0, 0, 0)
    
    def is_ai_turn(self) -> bool:
        return (
            self.mode == 'pvai'
            and self.timer_running
            and not self.game.game_over
            and not self.game.promo_pend
            and self.game.turn == self.ai_color
        )

    def _time_control_label(self) -> str:
        return f"Time: {self.time_controls[self.time_control_idx]['name']}"

    def cycle_time_control(self):
        self.time_control_idx = (self.time_control_idx + 1) % len(self.time_controls)
        tc = self.time_controls[self.time_control_idx]
        self.time_base_seconds = float(tc['base'])
        self.time_increment = float(tc['inc'])
        self.timers = {'w': self.time_base_seconds, 'b': self.time_base_seconds}
        self.timer_running = False
        self.last_tick = time.time()
        if not self.game.game_over:
            self.game.status = "Press Play to start"

    def start_game(self):
        if self.game.game_over:
            return
        self.timer_running = True
        self.last_tick = time.time()
        who = 'White' if self.game.turn == 'w' else 'Black'
        self.game.status = f"{who}'s turn"

    def _toggle_timer_enabled(self):
        self.timer_enabled = not self.timer_enabled
        self.timers = {'w': self.time_base_seconds, 'b': self.time_base_seconds}
        self.last_tick = time.time()
        if not self.game.game_over:
            state = 'disabled' if not self.timer_enabled else 'enabled'
            self.game.status = f"Timer {state}. Press Play to start"

    def resign_current_player(self):
        if self.game.game_over:
            return
        loser = self.game.turn
        winner = self.game.opp(loser)
        self.game.game_over = True
        self.game.winner = winner
        self.timer_running = False
        self.cancel_ai_job()
        self.game.selected = None
        self.game.valid_moves = []
        loser_name = 'White' if loser == 'w' else 'Black'
        winner_name = 'White' if winner == 'w' else 'Black'
        self.game.status = f"{loser_name} resigned. {winner_name} wins."

    def claim_threefold_draw(self):
        if self.game.claim_threefold_draw():
            self.timer_running = False
            self.cancel_ai_job()

    def mark_capture_burst(self, tr: int, tc: int):
        self.capture_bursts.append({
            'row': tr,
            'col': tc,
            't': 0.0,
        })

    def export_pgn_text(self) -> str:
        result = '*'
        if self.game.winner == 'w':
            result = '1-0'
        elif self.game.winner == 'b':
            result = '0-1'
        elif self.game.winner == 'draw':
            result = '1/2-1/2'

        lines = [
            '[Event "Local Game"]',
            '[Site "Chess-Enhanced"]',
            f'[Date "{time.strftime("%Y.%m.%d")}"]',
            '[Round "-"]',
            f'[White "{self.player_names.get("w", "White")}"]',
            f'[Black "{self.player_names.get("b", "Black")}"]',
            f'[Result "{result}"]',
            '',
        ]

        move_chunks = []
        hist = self.game.history
        for i in range(0, len(hist), 2):
            move_no = i // 2 + 1
            white_move = hist[i]
            black_move = hist[i + 1] if i + 1 < len(hist) else ''
            move_chunks.append(f"{move_no}. {white_move} {black_move}".rstrip())
        move_text = ' '.join(move_chunks)
        if move_text:
            move_text += f" {result}"
        else:
            move_text = result
        lines.append(move_text)
        return '\n'.join(lines)

    def run_post_game_analysis(self):
        if self.analysis_busy:
            return
        self.analysis_busy = True
        self.game.status = "Analysis: Starting..."

        def _worker():
            try:
                replay = ChessGame()
                initial_eval = self.advisor.evaluate(replay)
                trend: List[int] = [initial_eval]
                
                if initial_eval == 0:
                    self.game.status = "Analysis: Warning - Evaluator returned 0 for start position"
                    print(f"[Warning] Advisor initial eval is 0: {initial_eval}", flush=True)
                
                self.game.status = f"Analysis: Evaluating {len(self.game.move_list)} moves..."
                played_uci_seq = self._played_uci_sequence()

                analysis_depth = 3
                old_time_budget = self.advisor.max_search_time
                self.advisor.max_search_time = 0.45
                eval_samples = []
                try:
                    for idx, item in enumerate(self.game.move_list):
                        item['analysis_tag'] = ''
                        item['analysis_note'] = ''
                        item['analysis_loss_cp'] = 0
                        item['analysis_candidates'] = []
                        item['analysis_best_eval_cp'] = 0
                        item['analysis_played_eval_cp'] = 0

                        fr, fc = item.get('from', (None, None))
                        tr, tc = item.get('to', (None, None))
                        if None in (fr, fc, tr, tc):
                            continue

                        mover = replay.turn
                        legal_moves = replay.all_legal_moves()
                        candidates: List[Tuple[int, str]] = []

                        if not legal_moves:
                            item['analysis_tag'] = 'Analysis Error'
                            item['analysis_note'] = 'No legal moves found (game may be in illegal state)'
                            continue

                        failed_moves = 0
                        for i, mv in enumerate(legal_moves):
                            if not isinstance(mv, (tuple, list)) or len(mv) < 4:
                                continue
                            tmp = self.advisor._clone(replay)
                            result = tmp.make_move(*mv[:4])
                            if not result:
                                failed_moves += 1
                                if i == 0:
                                    print(f"[Debug] First move {mv} failed on cloned board. Board: {tmp.board[0][:2]}, Turn: {tmp.turn}", flush=True)
                                continue
                            if tmp.promo_pend:
                                tmp.promote('Q')
                            eval_cp = self.advisor.evaluate(tmp)
                            side_eval = eval_cp if mover == 'w' else -eval_cp
                            candidates.append((int(side_eval), self._move_to_uci(mv)))

                        if not candidates:
                            item['analysis_tag'] = 'Analysis Error'
                            item['analysis_note'] = f'All {failed_moves}/{len(legal_moves)} moves failed (clone issue?)'
                            continue

                        candidates.sort(key=lambda x: x[0], reverse=True)
                        top_candidates = candidates[:3]
                        item['analysis_candidates'] = [uci for _, uci in top_candidates]
                        best_score = top_candidates[0][0] if top_candidates else 0

                        # Apply played move on replay board.
                        if not replay.make_move(fr, fc, tr, tc):
                            item['analysis_tag'] = 'Analysis Error'
                            item['analysis_note'] = 'Replay mismatch (move history out of sync)'
                            trend.append(self.advisor.evaluate(replay))
                            continue
                        promo = item.get('promotion')
                        if replay.promo_pend:
                            replay.promote((promo or 'Q')[0].upper())

                        played_score = self.advisor.evaluate(replay)
                        trend.append(played_score)

                        best_for_side = best_score if mover == 'w' else -best_score
                        played_for_side = played_score if mover == 'w' else -played_score
                        loss_cp = int(max(0, round(best_for_side - played_for_side)))

                        item['analysis_loss_cp'] = loss_cp
                        item['analysis_best_eval_cp'] = int(round(best_for_side))
                        item['analysis_played_eval_cp'] = int(round(played_for_side))
                        eval_samples.append(played_for_side)

                        # Opening book classification by matching known lines.
                        is_book = False
                        current_prefix = ' '.join(played_uci_seq[:idx + 1])
                        for line, _name in OPENING_BOOK:
                            if current_prefix == line or line.startswith(current_prefix + ' ') or current_prefix.startswith(line + ' '):
                                # Move is considered book if the line includes this exact played prefix.
                                if line.startswith(current_prefix) or current_prefix.startswith(line):
                                    is_book = True
                                    break

                        if is_book:
                            item['analysis_tag'] = 'Book Move'
                        elif loss_cp >= 300:
                            item['analysis_tag'] = 'Blunder'
                        elif loss_cp >= 150:
                            item['analysis_tag'] = 'Mistake'
                        elif loss_cp >= 70:
                            item['analysis_tag'] = 'Inaccuracy'
                        else:
                            piece = str(item.get('piece', ''))
                            captured = item.get('captured')
                            piece_val = self._piece_value(piece if piece else None)
                            cap_val = self._piece_value(captured if isinstance(captured, str) else None)
                            sacrifice_like = piece_val > cap_val + 1

                            if loss_cp <= 10 and sacrifice_like and played_for_side >= best_for_side - 10:
                                item['analysis_tag'] = 'Brilliant Move'
                            elif loss_cp <= 18:
                                item['analysis_tag'] = 'Great Move'
                            else:
                                item['analysis_tag'] = 'Good Move'

                        if best_for_side >= 200 and played_for_side <= 40 and loss_cp >= 120:
                            item['analysis_note'] = 'Missed winning chance'
                        elif loss_cp >= 70 and item.get('analysis_candidates'):
                            item['analysis_note'] = f"Candidates: {', '.join(item['analysis_candidates'][:2])}"
                finally:
                    self.advisor.max_search_time = old_time_budget

                all_zero = all(e == 0 for e in eval_samples) if eval_samples else False
                if all_zero:
                    self.game.status = f"Analysis: WARNING - All evals are 0. Advisor may not be working."
                    print(f"[Warning] All {len(eval_samples)} move evals are 0", flush=True)
                else:
                    self.game.status = f"Analysis: Complete! {len(self.game.move_list)} moves analyzed."
                
                self.eval_trend = trend[:]
            except Exception as ex:
                import traceback
                error_msg = str(ex)
                self.game.status = f"Analysis failed: {error_msg[:80]}"
                print(f"[Analysis Error] {error_msg}", flush=True)
                traceback.print_exc()
                for item in self.game.move_list:
                    if not str(item.get('analysis_tag', '')).strip():
                        item['analysis_tag'] = 'Analysis Error'
                        if not item.get('analysis_note'):
                            item['analysis_note'] = error_msg[:50]
            finally:
                self.analysis_busy = False
                self.analysis_start_time = None

        threading.Thread(target=_worker, daemon=True).start()

    def _apply_increment(self, mover_color: str):
        if self.timer_enabled and self.time_increment > 0:
            self.timers[mover_color] += self.time_increment
    
    def ai_depth(self) -> int:
        return self.ai_depths[self.ai_difficulty]

    def _elo_to_skill(self, elo: int) -> int:
        # Map UCI_Elo range [1320, 3190] onto Skill Level [0, 20].
        clamped = max(1320, min(3190, int(elo)))
        return int(round((clamped - 1320) * 20 / (3190 - 1320)))

    def _move_to_uci(self, move: Optional[Tuple[int, int, int, int]]) -> str:
        if not move or not isinstance(move, (tuple, list)) or len(move) < 4:
            return "(none)"
        try:
            fr, fc, tr, tc = (int(move[0]), int(move[1]), int(move[2]), int(move[3]))
        except (TypeError, ValueError, IndexError):
            return "(none)"
        if not (0 <= fr < 8 and 0 <= fc < 8 and 0 <= tr < 8 and 0 <= tc < 8):
            return "(none)"
        files = "abcdefgh"
        return f"{files[fc]}{8-fr}{files[tc]}{8-tr}"

    def _played_uci_sequence(self) -> List[str]:
        files = "abcdefgh"
        seq: List[str] = []
        for item in self.game.move_list:
            fr, fc = item.get('from', (None, None))
            tr, tc = item.get('to', (None, None))
            if None in (fr, fc, tr, tc):
                continue
            if not all(isinstance(v, int) for v in (fr, fc, tr, tc)):
                continue
            if not (0 <= fr < 8 and 0 <= fc < 8 and 0 <= tr < 8 and 0 <= tc < 8):
                continue

            uci = f"{files[fc]}{8-fr}{files[tc]}{8-tr}"
            promo = item.get('promotion')
            if isinstance(promo, str) and promo:
                uci += promo[0].lower()
            seq.append(uci)
        return seq

    def _detect_opening(self) -> str:
        seq = self._played_uci_sequence()
        if not seq:
            return "Opening: Start Position"

        played = " ".join(seq)
        best_name = "Unrecognized"
        best_len = 0

        for line, name in OPENING_BOOK:
            if played == line or played.startswith(line + " "):
                line_len = len(line.split())
                if line_len > best_len:
                    best_len = line_len
                    best_name = name

        return f"Opening: {best_name}"

    def _uci_to_move(self, uci: str) -> Optional[Tuple[int, int, int, int]]:
        if not uci or len(uci) < 4:
            return None
        files = "abcdefgh"
        f_file, f_rank, t_file, t_rank = uci[0], uci[1], uci[2], uci[3]
        if f_file not in files or t_file not in files or not f_rank.isdigit() or not t_rank.isdigit():
            return None
        fr = 8 - int(f_rank)
        fc = files.index(f_file)
        tr = 8 - int(t_rank)
        tc = files.index(t_file)
        if not (0 <= fr < 8 and 0 <= tr < 8):
            return None
        return (fr, fc, tr, tc)

    def _extract_bestmove_uci(self, raw: Any) -> Optional[str]:
        if not isinstance(raw, str):
            return None
        text = raw.strip()
        if not text:
            return None
        parts = text.split()
        if parts[0].lower() == 'bestmove' and len(parts) >= 2:
            cand = parts[1]
        else:
            cand = parts[0]
        cand = cand.strip().lower()
        if len(cand) < 4:
            return None
        return cand

    def _detect_stockfish_exe(self) -> Optional[str]:
        base = os.path.dirname(os.path.abspath(__file__))
        candidates = [
            os.path.join(base, 'stockfish.exe'),
            os.path.join(base, 'Stockfish-master', 'stockfish.exe'),
            os.path.join(base, 'Stockfish-master', 'src', 'stockfish.exe'),
            os.path.join(base, 'stockfish', 'stockfish.exe'),
            os.path.join(base, 'stockfish', 'src', 'stockfish.exe'),
        ]

        for p in candidates:
            if os.path.isfile(p):
                return p

        search_roots = [
            os.path.join(base, 'Stockfish-master'),
            os.path.join(base, 'stockfish'),
        ]
        for root in search_roots:
            if not os.path.isdir(root):
                continue
            for dirpath, _, files in os.walk(root):
                for f in files:
                    fl = f.lower()
                    if fl.endswith('.exe') and 'stockfish' in fl:
                        return os.path.join(dirpath, f)
        return None

    def _request_stockfish_uci_move(self, snap: ChessGame, depth: int, time_budget: float, force_full_strength: bool = False) -> Tuple[Optional[Tuple[int, int, int, int]], Optional[int], Optional[str]]:
        if not self.stockfish_uci_path or not os.path.isfile(self.stockfish_uci_path):
            self.stockfish_uci_path = self._detect_stockfish_exe()
        if not self.stockfish_uci_path:
            return None, None, None

        fen = snap.to_fen()
        elo = 3190 if force_full_strength else max(1320, min(3190, int(self.ai_elo)))
        skill_level = self._elo_to_skill(elo)
        movetime_ms = max(300, int(time_budget * 1000))
        limit_strength = (elo < 3190) and (not force_full_strength)
        bestmove_uci: Optional[str] = None
        eval_cp: Optional[int] = None
        self.ai_last_uci_depth = None
        self.ai_last_uci_nodes = None
        self.ai_last_uci_nps = None
        proc = subprocess.Popen(
            [self.stockfish_uci_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )

        try:
            if not proc.stdin or not proc.stdout:
                return None, None, None

            def _send(cmd: str):
                proc.stdin.write(cmd + "\n")
                proc.stdin.flush()

            _send('uci')
            _send(f"setoption name UCI_LimitStrength value {'true' if limit_strength else 'false'}")
            _send(f'setoption name UCI_Elo value {elo}')
            _send(f'setoption name Skill Level value {skill_level}')
            _send('setoption name Threads value 1')
            _send('setoption name Hash value 64')
            _send('isready')
            _send('ucinewgame')
            _send(f'position fen {fen}')
            _send(f'go movetime {movetime_ms}')

            deadline = time.time() + max(2.0, time_budget + 1.5)
            while time.time() < deadline:
                line = proc.stdout.readline()
                if not line:
                    if proc.poll() is not None:
                        break
                    continue
                s = line.strip()
                if not s:
                    continue

                if s.startswith('info '):
                    parts = s.split()
                    for i, tok in enumerate(parts):
                        if tok == 'depth' and i + 1 < len(parts):
                            try:
                                self.ai_last_uci_depth = int(parts[i + 1])
                            except ValueError:
                                pass
                        elif tok == 'nodes' and i + 1 < len(parts):
                            try:
                                self.ai_last_uci_nodes = int(parts[i + 1])
                            except ValueError:
                                pass
                        elif tok == 'nps' and i + 1 < len(parts):
                            try:
                                self.ai_last_uci_nps = int(parts[i + 1])
                            except ValueError:
                                pass
                    for i, tok in enumerate(parts):
                        if tok == 'score' and i + 2 < len(parts):
                            kind = parts[i + 1]
                            value = parts[i + 2]
                            if kind == 'cp':
                                try:
                                    eval_cp = int(value)
                                except ValueError:
                                    pass
                            elif kind == 'mate':
                                try:
                                    mate_n = int(value)
                                    eval_cp = 30000 if mate_n > 0 else -30000
                                except ValueError:
                                    pass
                            break
                elif s.startswith('bestmove '):
                    bestmove_uci = self._extract_bestmove_uci(s)
                    break
        finally:
            try:
                if proc.stdin:
                    proc.stdin.write('quit\n')
                    proc.stdin.flush()
            except Exception:
                pass
            try:
                proc.communicate(timeout=2)
            except Exception:
                proc.kill()

        if not bestmove_uci:
            return None, eval_cp, None

        move = self._uci_to_move(bestmove_uci)
        if move is None:
            return None, eval_cp, None

        legal = set(snap.all_legal_moves())
        if move not in legal:
            return None, eval_cp, None

        promo = bestmove_uci[4] if len(bestmove_uci) >= 5 else None
        return move, eval_cp, promo

    def _request_stockfish_api_move(self, snap: ChessGame, depth: int) -> Tuple[Optional[Tuple[int, int, int, int]], Optional[int], Optional[str]]:
        fen = snap.to_fen()
        params = urllib.parse.urlencode({'fen': fen, 'depth': depth})
        url = f"{self.stockfish_api_url}?{params}"
        req = urllib.request.Request(url, headers={'User-Agent': 'ChessUI/1.0'})

        with urllib.request.urlopen(req, timeout=10) as resp:
            payload = json.loads(resp.read().decode('utf-8'))

        if not isinstance(payload, dict):
            return None, None, None

        success = payload.get('success', True)
        if success is False:
            return None, None, None

        bestmove_uci = self._extract_bestmove_uci(payload.get('bestmove'))
        if not bestmove_uci:
            return None, None, None

        move = self._uci_to_move(bestmove_uci)
        if move is None:
            return None, None, None

        legal = set(snap.all_legal_moves())
        if move not in legal:
            return None, None, None

        eval_cp: Optional[int] = None
        ev = payload.get('evaluation')
        if isinstance(ev, (int, float)):
            eval_cp = int(float(ev) * 100)

        promo = bestmove_uci[4] if len(bestmove_uci) >= 5 else None
        return move, eval_cp, promo

    def _log_completed_move(self, mover_color: str, fr: int, fc: int, tr: int, tc: int):
        if not self.move_logs_enabled:
            return
        move_no = max(1, (len(self.game.history) + 1) // 2)
        prefix = f"{move_no}." if mover_color == 'w' else f"{move_no}..."
        side_name = 'White' if mover_color == 'w' else 'Black'
        actor = 'AI' if self.mode == 'pvai' and mover_color == self.ai_color else 'Player'
        uci = self._move_to_uci((fr, fc, tr, tc))
        notation = self.game.history[-1] if self.game.history else uci
        print(f"[MOVE] {prefix} {actor} ({side_name}) {uci} | SAN={notation}", flush=True)
    
    def cycle_ai_difficulty(self):
        order = ['Easy', 'Medium', 'Hard', 'Expert', 'Master']
        i = order.index(self.ai_difficulty)
        self.ai_difficulty = order[(i + 1) % len(order)]
        self.ai_elo = self.ai_elo_by_difficulty[self.ai_difficulty]
        self.player_ratings['b'] = str(self.ai_elo)

    def cycle_ai_elo(self):
        try:
            i = self.ai_elo_presets.index(self.ai_elo)
        except ValueError:
            i = 0
        self.ai_elo = self.ai_elo_presets[(i + 1) % len(self.ai_elo_presets)]
        self.player_ratings['b'] = str(self.ai_elo)

    def toggle_ai_backend(self):
        order = ['local', 'api', 'uci']
        i = order.index(self.ai_backend) if self.ai_backend in order else 0
        self.ai_backend = order[(i + 1) % len(order)]
        if self.ai_backend == 'uci' and not self.stockfish_uci_path:
            self.stockfish_uci_path = self._detect_stockfish_exe()

    def _engine_label(self) -> str:
        if self.ai_backend == 'local':
            return 'Engine: Local'
        if self.ai_backend == 'api':
            return 'Engine: API'
        if not self.stockfish_uci_path:
            return 'Engine: UCI (no exe)'
        return f'Engine: UCI ({self.ai_elo})'
    
    def toggle_ai_color(self):
        self.ai_color = 'w' if self.ai_color == 'b' else 'b'
        self.player_names['b'] = 'AI'
    
    def toggle_board_theme(self):
        self.board_theme = 'blue' if self.board_theme == 'green' else 'green'
    
    def cancel_ai_job(self):
        with self._ai_lock:
            self._ai_job_id += 1
            self.ai_move = None
            self.ai_move_promo = None
            self.ai_thinking = False
            self.ai_no_move_pending = False

    def _resolve_no_move_state(self):
        """Resolve current turn when no legal moves exist (mate/stalemate)."""
        g = self.game
        g.in_check = g.in_check_state(g.board, g.turn)
        any_legal = any(
            g.legal_moves(r, c)
            for r in range(8) for c in range(8)
            if g.get_color(g.board[r][c]) == g.turn
        )
        if any_legal:
            return False
        g.game_over = True
        if g.in_check:
            g.winner = g.opp(g.turn)
            winner_name = 'White' if g.winner == 'w' else 'Black'
            g.status = f"Checkmate! {winner_name} wins!"
        else:
            g.winner = 'draw'
            g.status = "Stalemate! It's a draw!"
        return True
    
    def reset_game(self):
        self.game = ChessGame()
        self.animating = False
        self.capture_bursts = []
        self.dragging = False
        self.drag_piece = None
        self.drag_start = None
        self.drag_pos = None
        with self._hint_lock:
            self.hint_move = None
            self.hint_score = None
            self.hint_thinking = False
        self.ai_last_think_secs = None
        self.cancel_ai_job()
        self.timers = {'w': self.time_base_seconds, 'b': self.time_base_seconds}
        self.timer_running = False
        self.last_tick = time.time()
        self.player_names['b'] = 'AI' if self.mode == 'pvai' else 'Black'
        self.player_ratings['b'] = str(self.ai_elo) if self.mode == 'pvai' else '1500'
        self.post_analysis_enabled = False
        self.analysis_busy = False
        self.analysis_start_time = None
        self.eval_trend = []
        self.analysis_move_idx = -1
        self.analysis_board = None
        self.game.status = "Press Play to start"
        self.sound_manager.play('start')
    
    def _update_timers(self):
        now = time.time()
        dt = now - self.last_tick
        self.last_tick = now
        
        if self.timer_running and not self.game.game_over and not self.animating and not self.game.promo_pend and self.timer_enabled:
            if self.game.turn == 'w':
                self.timers['w'] = max(0, self.timers['w'] - dt)
            else:
                self.timers['b'] = max(0, self.timers['b'] - dt)

            if self.timers['w'] <= 0:
                self.game.game_over = True
                self.game.winner = 'b'
                self.game.status = 'Time out! Black wins on time.'
                self.timer_running = False
                self.cancel_ai_job()
            elif self.timers['b'] <= 0:
                self.game.game_over = True
                self.game.winner = 'w'
                self.game.status = 'Time out! White wins on time.'
                self.timer_running = False
                self.cancel_ai_job()
    
    def _format_time(self, seconds: float) -> str:
        mins = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{mins}:{secs:02d}"
    
    def request_hint(self):
        if self.game.game_over:
            return
        with self._hint_lock:
            self.hint_move = None
            self.hint_score = None
            self.hint_thinking = True
        
        snap = self.advisor._clone(self.game)
        snap.board = [r[:] for r in self.game.board]
        snap.turn = self.game.turn
        snap.ep_target = self.game.ep_target
        snap.castle = {'w': dict(self.game.castle['w']), 'b': dict(self.game.castle['b'])}
        snap.game_over = self.game.game_over
        snap.in_check = self.game.in_check
        
        def _worker():
            move, score = self.advisor.best_move(snap, depth=5)
            with self._hint_lock:
                self.hint_move = move
                self.hint_score = score
                self.hint_thinking = False
        
        t = threading.Thread(target=_worker, daemon=True)
        t.start()
    
    def request_ai_move(self):
        if not self.is_ai_turn():
            return
        with self._ai_lock:
            if self.ai_thinking or self.ai_move is not None:
                return
            self.ai_thinking = True
            job_id = self._ai_job_id + 1
            self._ai_job_id = job_id
            
            snap = self.advisor._clone(self.game)
            snap.board = [r[:] for r in self.game.board]
            snap.turn = self.game.turn
            snap.ep_target = self.game.ep_target
            snap.castle = {'w': dict(self.game.castle['w']), 'b': dict(self.game.castle['b'])}
            snap.game_over = self.game.game_over
            snap.in_check = self.game.in_check
            
            depth = self.ai_depth()
            time_budget = self.ai_time_budgets[self.ai_difficulty]
            self.advisor.max_search_time = time_budget
            if self.ai_debug_logs:
                print(
                    f"[AI] search start | backend={self.ai_backend} | turn={self.game.turn} | depth={depth} | level={self.ai_difficulty} | elo={self.ai_elo} | time={time_budget:.1f}s",
                    flush=True,
                )
            
            def _worker(local_job_id=job_id):
                t0 = time.perf_counter()
                used_backend = self.ai_backend
                try:
                    if self.ai_backend == 'api':
                        move, score, promo = self._request_stockfish_api_move(snap, depth=depth)
                    elif self.ai_backend == 'uci':
                        move, score, promo = self._request_stockfish_uci_move(snap, depth=depth, time_budget=time_budget)
                        if move is None:
                            move, score, promo = self._request_stockfish_uci_move(
                                snap,
                                depth=depth,
                                time_budget=max(time_budget + 0.8, 1.8),
                                force_full_strength=True,
                            )
                            if move is not None:
                                used_backend = 'uci(full-strength retry)'
                    else:
                        move, score = self.advisor.best_move(snap, depth=depth)
                        promo = None
                except Exception as ex:
                    if self.ai_debug_logs:
                        print(f"[AI] backend failed ({self.ai_backend}): {ex}. Falling back to local.", flush=True)
                    move, score, promo = self.advisor.best_move(snap, depth=depth)
                    used_backend = 'local(fallback)'
                dt = time.perf_counter() - t0
                with self._ai_lock:
                    if local_job_id == self._ai_job_id:
                        self.ai_move = move
                        self.ai_move_promo = promo
                        self.ai_no_move_pending = (move is None)
                        self.ai_last_score = score
                        self.ai_last_think_secs = dt
                        self.ai_thinking = False
                        if self.ai_debug_logs:
                            score_text = 'n/a'
                            if isinstance(score, (int, float)):
                                cp = int(score if snap.turn == 'w' else -score)
                                sign = '+' if cp >= 0 else ''
                                score_text = f"{sign}{cp/100:.2f}"
                            detail_text = f"nodes={self.advisor.nodes_searched}"
                            if used_backend.startswith('uci'):
                                d = self.ai_last_uci_depth if self.ai_last_uci_depth is not None else '?'
                                n = self.ai_last_uci_nodes if self.ai_last_uci_nodes is not None else '?'
                                nps = self.ai_last_uci_nps if self.ai_last_uci_nps is not None else '?'
                                detail_text = f"depth={d} | nodes={n} | nps={nps}"
                            print(
                                f"[AI] backend={used_backend} | best={self._move_to_uci(move)} | eval={score_text} | "
                                f"time={dt:.2f}s | {detail_text}",
                                flush=True,
                            )
            
            threading.Thread(target=_worker, daemon=True).start()
    
    def play_ai_move(self):
        with self._ai_lock:
            move = self.ai_move
            promo = self.ai_move_promo
            self.ai_move = None
            self.ai_move_promo = None
        
        if not move:
            return
        
        fr, fc, tr, tc = move
        moving = self.game.board[fr][fc]
        if not moving:
            return

        if self.ai_debug_logs:
            print(f"[AI] playing {self._move_to_uci(move)}", flush=True)
        
        captured = self.game.board[tr][tc]
        is_capture = captured is not None or (moving[1] == 'P' and self.game.ep_target == (tr, tc))
        
        def finish(piece=moving, r1=fr, c1=fc, r2=tr, c2=tc, cap=is_capture):
            self.game.board[r1][c1] = piece
            self.game.make_move(r1, c1, r2, c2)
            if self.game.promo_pend and promo:
                pt = promo.upper()
                if pt not in ('Q', 'R', 'B', 'N'):
                    pt = 'Q'
                self.game.promote(pt)
            if not self.game.promo_pend:
                self._apply_increment(piece[0])
            self._log_completed_move(piece[0], r1, c1, r2, c2)
            self.animating = False
            with self._hint_lock:
                self.hint_move = None
                self.hint_score = None
            if cap:
                self.mark_capture_burst(r2, c2)
                self.sound_manager.play('capture')
            else:
                self.sound_manager.play('move')
            if self.game.in_check:
                self.sound_manager.play('check')
        self.launch_anim(moving, fr, fc, tr, tc, finish)
        
        self.game.board[fr][fc] = None
    
    def take_back(self):
        if self.animating or self.dragging:
            return
        undone = self.game.undo_move()
        if not undone:
            return
        
        with self._hint_lock:
            self.hint_move = None
            self.hint_score = None
            self.hint_thinking = False
        self.ai_last_think_secs = None
        self.capture_bursts = []
        self.eval_trend = []
        self.post_analysis_enabled = False
        self.analysis_move_idx = -1
        self.analysis_board = None
        self.cancel_ai_job()
    
    def sq_px(self, row: int, col: int) -> Tuple[int, int]:
        return (BOARD_X + col * SQUARE_SIZE, BOARD_Y + row * SQUARE_SIZE)
    
    def px_sq(self, x: int, y: int) -> Optional[Tuple[int, int]]:
        col = (x - BOARD_X) // SQUARE_SIZE
        row = (y - BOARD_Y) // SQUARE_SIZE
        return (row, col) if 0 <= row < 8 and 0 <= col < 8 else None
    
    @staticmethod
    def ease_out_cubic(t: float) -> float:
        return 1 - (1 - t) ** 3
    
    def launch_anim(self, piece: str, fr: int, fc: int, tr: int, tc: int, callback):
        self.animating = True
        self.anim_piece = piece
        self.anim_fp = self.sq_px(fr, fc)
        self.anim_tp = self.sq_px(tr, tc)
        self.anim_t = 0.0
        self.anim_cb = callback

    def _load_piece_images(self) -> Dict[str, pygame.Surface]:
        # Optional PNG set loaded from assets/pieces/{wK,wQ,wR,wB,wN,wP,bK,bQ,bR,bB,bN,bP}.png
        images: Dict[str, pygame.Surface] = {}
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'pieces')
        if not os.path.isdir(base):
            return images

        for code in GLYPHS.keys():
            for filename in (f"{code}.png", f"{code.lower()}.png"):
                path = os.path.join(base, filename)
                if not os.path.isfile(path):
                    continue
                try:
                    images[code] = pygame.image.load(path).convert_alpha()
                    break
                except Exception:
                    continue
        return images
    
    def blit_piece(self, piece: str, px: int, py: int, alpha: int = 255, size_mod: int = 0):
        image = self.piece_images.get(piece)
        if image is not None:
            size = max(12, SQUARE_SIZE + size_mod)
            surf = pygame.transform.smoothscale(image, (size, size))
            if alpha < 255:
                surf = surf.copy()
                surf.set_alpha(alpha)
            off = (size - SQUARE_SIZE) // 2
            self.screen.blit(surf, (px - off, py - off))
            return

        glyph = GLYPHS.get(piece, '?')
        pc_col = (255, 255, 255) if piece[0] == 'w' else (20, 20, 20)
        out_col = (40, 40, 40) if piece[0] == 'w' else (220, 220, 220)
        
        font = self.f_piece_large if size_mod > 0 else self.f_piece
        
        # Drop shadow
        sh = font.render(glyph, True, (0, 0, 0))
        sh.set_alpha(70)
        self.screen.blit(sh, (px + 4, py + 4))
        
        # Outline
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            s = font.render(glyph, True, out_col)
            s.set_alpha(alpha)
            self.screen.blit(s, (px + 2 + dx, py + 2 + dy))
        
        # Main glyph
        s = font.render(glyph, True, pc_col)
        s.set_alpha(alpha)
        self.screen.blit(s, (px + 2, py + 2))
    
    def draw_arrow(self, fr: int, fc: int, tr: int, tc: int, color: Tuple[int, int, int] = (100, 180, 100), width: int = 5):
        """Draw an arrow from one square to another."""
        fx = BOARD_X + fc * SQUARE_SIZE + SQUARE_SIZE // 2
        fy = BOARD_Y + fr * SQUARE_SIZE + SQUARE_SIZE // 2
        tx = BOARD_X + tc * SQUARE_SIZE + SQUARE_SIZE // 2
        ty = BOARD_Y + tr * SQUARE_SIZE + SQUARE_SIZE // 2
        
        # Draw line
        pygame.draw.line(self.screen, color, (fx, fy), (tx, ty), width)
        
        # Draw arrowhead
        angle = math.atan2(ty - fy, tx - fx)
        arrow_len = 15
        for offset in (-0.5, 0.5):
            ax = tx - arrow_len * math.cos(angle - offset * math.pi / 6)
            ay = ty - arrow_len * math.sin(angle - offset * math.pi / 6)
            pygame.draw.line(self.screen, color, (tx, ty), (ax, ay), width)
    
    def get_board_colors(self) -> Tuple[Tuple[int, int, int], Tuple[int, int, int]]:
        if self.board_theme == 'green':
            return LIGHT_SQ, DARK_SQ
        else:
            return LIGHT_SQ_BLUE, DARK_SQ_BLUE
    
    def draw_board(self):
        g = self.analysis_board if self.analysis_active() and self.analysis_board is not None else self.game
        analysis_item = None
        if self.analysis_active() and 0 <= self.analysis_move_idx < len(self.game.move_list):
            analysis_item = self.game.move_list[self.analysis_move_idx]
        light_sq, dark_sq = self.get_board_colors()
        
        # Draw squares
        for r in range(8):
            for c in range(8):
                col = light_sq if (r + c) % 2 == 0 else dark_sq
                pygame.draw.rect(self.screen, col,
                                (BOARD_X + c * SQUARE_SIZE, BOARD_Y + r * SQUARE_SIZE,
                                 SQUARE_SIZE, SQUARE_SIZE))
        
        # Last move highlight
        if g.last_move:
            for i, (r, c) in enumerate(g.last_move):
                self.hl_sq.fill((0, 0, 0, 0))
                highlight = LAST_MOVE_LIGHT if (r + c) % 2 == 0 else LAST_MOVE_DARK
                pygame.draw.rect(self.hl_sq, highlight + (180,),
                                (0, 0, SQUARE_SIZE, SQUARE_SIZE))
                self.screen.blit(self.hl_sq, self.sq_px(r, c))

        # Candidate arrows in analysis mode (possible best moves).
        if self.analysis_active() and analysis_item:
            cand = analysis_item.get('analysis_candidates', [])
            colors = [(90, 185, 235), (110, 205, 130), (220, 190, 90)]
            for i, uci in enumerate(cand[:3]):
                mv = self._uci_to_move(str(uci))
                if not mv:
                    continue
                fr, fc, tr, tc = mv
                self.draw_arrow(fr, fc, tr, tc, color=colors[i], width=4 if i == 0 else 3)
        
        # Selected square
        if g.selected and not self.analysis_active():
            r, c = g.selected
            self.hl_sq.fill((0, 0, 0, 0))
            pygame.draw.rect(self.hl_sq, SELECTED_COLOR + (200,),
                            (0, 0, SQUARE_SIZE, SQUARE_SIZE))
            self.screen.blit(self.hl_sq, self.sq_px(r, c))
        
        # Check highlight
        if g.in_check and not g.game_over:
            kp = g.king_pos(g.board, g.turn)
            if kp:
                self.hl_sq.fill((0, 0, 0, 0))
                pulse_alpha = int(110 + 90 * (0.5 + 0.5 * math.sin(self.check_pulse_phase * 5.0)))
                pygame.draw.rect(self.hl_sq, CHECK_COLOR + (pulse_alpha,),
                                (0, 0, SQUARE_SIZE, SQUARE_SIZE))
                self.screen.blit(self.hl_sq, self.sq_px(*kp))

        # Capture burst particles
        next_bursts: List[Dict[str, Any]] = []
        for burst in self.capture_bursts:
            t = burst.get('t', 0.0)
            if t >= 0.45:
                continue
            r = burst['row']
            c = burst['col']
            cx = BOARD_X + c * SQUARE_SIZE + SQUARE_SIZE // 2
            cy = BOARD_Y + r * SQUARE_SIZE + SQUARE_SIZE // 2
            radius = int(10 + t * 85)
            alpha = max(0, int(190 * (1 - t / 0.45)))
            ring = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
            pygame.draw.circle(ring, (255, 205, 120, alpha), (SQUARE_SIZE // 2, SQUARE_SIZE // 2), min(radius, SQUARE_SIZE // 2 - 2), 3)
            self.screen.blit(ring, self.sq_px(r, c))
            burst['t'] = t + 0.016
            next_bursts.append(burst)
        self.capture_bursts = next_bursts
        
        # Hint highlight
        if not self.analysis_active():
            with self._hint_lock:
                hint = self.hint_move
                if hint and not self.dragging:
                    fr, fc, tr, tc = hint
                    self.draw_arrow(fr, fc, tr, tc)
        
        # Valid move indicators
        if not self.analysis_active():
            for (tr, tc) in g.valid_moves:
                self.dot_sq.fill((0, 0, 0, 0))
                target = g.board[tr][tc]
                if target and g.get_color(target) != g.turn:
                    # Capture indicator (ring)
                    pygame.draw.circle(self.dot_sq, (0, 0, 0, 100),
                                      (SQUARE_SIZE // 2, SQUARE_SIZE // 2),
                                      SQUARE_SIZE // 2 - 4, 6)
                else:
                    # Move indicator (dot)
                    pygame.draw.circle(self.dot_sq, (0, 0, 0, 80),
                                      (SQUARE_SIZE // 2, SQUARE_SIZE // 2),
                                      SQUARE_SIZE // 8)
                self.screen.blit(self.dot_sq, self.sq_px(tr, tc))
        
        # Coordinate labels
        files = 'abcdefgh'
        for i in range(8):
            file_color = (255, 255, 255) if (7 + i) % 2 == 0 else (80, 80, 80)
            rank_color = (255, 255, 255) if (i + 7) % 2 == 0 else (80, 80, 80)
            
            fl = self.f_tiny.render(files[i], True, file_color)
            self.screen.blit(fl, (BOARD_X + i * SQUARE_SIZE + 4,
                                 BOARD_Y + BOARD_SIZE + 4))
            rl = self.f_tiny.render(str(8 - i), True, rank_color)
            self.screen.blit(rl, (BOARD_X - 20, BOARD_Y + i * SQUARE_SIZE + 4))
        
        # Draw pieces (skip dragging piece)
        for r in range(8):
            for c in range(8):
                if self.dragging and self.drag_start == (r, c):
                    continue
                piece = g.board[r][c]
                if piece:
                    self.blit_piece(piece, *self.sq_px(r, c))
    
    def draw_drag_piece(self):
        if not self.dragging or not self.drag_piece or not self.drag_pos:
            return
        x, y = self.drag_pos
        self.blit_piece(self.drag_piece, x - SQUARE_SIZE // 2, y - SQUARE_SIZE // 2, 230, 5)
    
    def draw_anim_piece(self):
        if not self.animating or not self.anim_piece:
            return
        t = self.ease_out_cubic(self.anim_t)
        fx, fy = self.anim_fp
        tx, ty = self.anim_tp
        cx, cy = int(fx + (tx - fx) * t), int(fy + (ty - fy) * t)
        self.blit_piece(self.anim_piece, cx, cy, 255, 5)

    @staticmethod
    def _piece_value(piece: Optional[str]) -> int:
        if not piece or len(piece) < 2:
            return 0
        return {
            'P': 1,
            'N': 3,
            'B': 3,
            'R': 5,
            'Q': 9,
            'K': 0,
        }.get(piece[1], 0)

    def _captured_material_points(self, capturer_color: str) -> int:
        return sum(self._piece_value(p) for p in self.game.captured.get(capturer_color, []))

    def _material_balance_for(self, color: str) -> int:
        opp = 'b' if color == 'w' else 'w'
        return self._captured_material_points(color) - self._captured_material_points(opp)

    def _captured_piece_counts(self, capturer_color: str) -> List[Tuple[str, int]]:
        counts: Dict[str, int] = defaultdict(int)
        for p in self.game.captured.get(capturer_color, []):
            if p and len(p) >= 2:
                counts[p] += 1

        order = {'Q': 0, 'R': 1, 'B': 2, 'N': 3, 'P': 4, 'K': 5}
        items = list(counts.items())
        items.sort(key=lambda kv: (order.get(kv[0][1], 9), kv[0]))
        return items

    def _draw_small_piece_icon(self, piece: str, x: int, y: int, size: int = 14):
        img = self.piece_images.get(piece)
        if img is not None:
            icon = pygame.transform.smoothscale(img, (size, size))
            self.screen.blit(icon, (x, y))
            return
        glyph = GLYPHS.get(piece, '?')
        icon_surf = self.f_tiny.render(glyph, True, (220, 220, 220))
        self.screen.blit(icon_surf, (x, y - 1))
    
    def draw_player_card(self, color: str, y: int, is_active: bool):
        """Draw minimalist player card."""
        name = self.player_names[color]
        rating = self.player_ratings[color]
        timer = self.timers[color]
        
        card_rect = pygame.Rect(PANEL_X, y, PANEL_W, 55)
        
        # Background - subtle
        bg_color = (45, 45, 45) if is_active else (33, 33, 33)
        pygame.draw.rect(self.screen, bg_color, card_rect, border_radius=6)
        
        # Active indicator line
        if is_active:
            pygame.draw.line(self.screen, BTN_NORMAL, (PANEL_X, y), (PANEL_X, y + 55), 3)
        
        # Timer (right side)
        if self.timer_enabled:
            timer_color = (255, 255, 255) if timer > 60 else (255, 200, 50) if timer > 30 else (255, 50, 50)
            timer_text = self._format_time(timer)
        else:
            timer_color = (140, 140, 140)
            timer_text = '—'
        timer_surf = self.f_rating.render(timer_text, True, timer_color)
        self.screen.blit(timer_surf, (PANEL_X + PANEL_W - timer_surf.get_width() - 10, y + 12))
        
        # Name and rating (left side)
        name_surf = self.f_med.render(name, True, TEXT_BRIGHT)
        rating_surf = self.f_small.render(f"{rating}", True, (180, 180, 180))
        self.screen.blit(name_surf, (PANEL_X + 12, y + 8))
        self.screen.blit(rating_surf, (PANEL_X + 12, y + 30))

    def _recent_move_lines(self, max_pairs: int = 4) -> List[str]:
        """Return recent SAN moves formatted as numbered white/black lines."""
        items = self.game.move_list
        if not items:
            return ["No moves yet"]

        total_pairs = (len(items) + 1) // 2
        first_pair = max(0, total_pairs - max_pairs)
        lines: List[str] = []
        for pair_idx in range(first_pair, total_pairs):
            w_idx = pair_idx * 2
            b_idx = w_idx + 1
            w_item = items[w_idx] if w_idx < len(items) else {}
            b_item = items[b_idx] if b_idx < len(items) else {}
            w_move = str(w_item.get('notation', ''))
            b_move = str(b_item.get('notation', ''))
            w_tag = str(w_item.get('analysis_tag', ''))
            b_tag = str(b_item.get('analysis_tag', ''))
            w_suffix = f" [{w_tag}]" if self.post_analysis_enabled and w_tag else ""
            b_suffix = f" [{b_tag}]" if self.post_analysis_enabled and b_tag else ""
            lines.append(f"{pair_idx + 1}. {w_move}{w_suffix} {b_move}{b_suffix}".rstrip())
        return lines

    def _analysis_findings_text(self, limit: int = 2) -> List[str]:
        if not self.post_analysis_enabled or self.analysis_busy:
            return []
        findings = []
        for idx, item in enumerate(self.game.move_list):
            tag = str(item.get('analysis_tag', ''))
            if not tag:
                continue
            loss = int(item.get('analysis_loss_cp', 0) or 0)
            cands = item.get('analysis_candidates', [])
            best_uci = str(cands[0]) if cands else ''
            move_no = idx // 2 + 1
            side = 'W' if idx % 2 == 0 else 'B'
            text = f"{move_no}{side}: {tag} ({loss}cp)"
            if best_uci:
                text += f" best {best_uci}"
            findings.append(text)
        return findings[-limit:]

    def analysis_active(self) -> bool:
        return self.post_analysis_enabled and self.game.game_over and len(self.game.move_list) > 0

    def _analysis_rebuild_board(self):
        if not self.analysis_active():
            self.analysis_board = None
            return
        idx = max(-1, min(self.analysis_move_idx, len(self.game.move_list) - 1))
        self.analysis_move_idx = idx
        replay = ChessGame()
        for i in range(idx + 1):
            item = self.game.move_list[i]
            fr, fc = item.get('from', (None, None))
            tr, tc = item.get('to', (None, None))
            if None in (fr, fc, tr, tc):
                continue
            replay.make_move(fr, fc, tr, tc)
            promo = item.get('promotion')
            if replay.promo_pend:
                replay.promote((promo or 'Q')[0].upper())
        self.analysis_board = replay

    def enter_analysis_mode(self):
        if not self.game.move_list:
            return
        self.post_analysis_enabled = True
        self.analysis_move_idx = -1
        self.analysis_show_best = False
        self._analysis_rebuild_board()
        needs_run = (
            not self.eval_trend
            or any(
                ('analysis_loss_cp' not in m)
                or (not str(m.get('analysis_tag', '')).strip())
                for m in self.game.move_list
            )
        )
        if needs_run and not self.analysis_busy:
            self.analysis_start_time = time.time()
            self.run_post_game_analysis()

    def exit_analysis_mode(self):
        self.post_analysis_enabled = False
        self.analysis_board = None

    def analysis_step(self, delta: int):
        if not self.analysis_active():
            return
        self.analysis_move_idx = max(-1, min(len(self.game.move_list) - 1, self.analysis_move_idx + delta))
        self._analysis_rebuild_board()

    def draw_move_history_overlay(self):
        """Draw a compact move/capture summary in the right panel below the Hint button."""
        w = PANEL_W
        h = 242 if self.analysis_active() else 198
        x = PANEL_X
        y = self.btn_hint.bottom + 10
        rect = pygame.Rect(x, y, w, h)

        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((20, 20, 20, 190))
        self.screen.blit(overlay, (x, y))
        pygame.draw.rect(self.screen, (70, 70, 70), rect, 1, border_radius=8)

        title_txt = "Analysis" if self.analysis_active() else "Moves"
        title = self.f_small.render(title_txt, True, (225, 225, 225))
        self.screen.blit(title, (x + 10, y + 8))

        opening_label = self._detect_opening()
        if len(opening_label) > 42:
            opening_label = opening_label[:39] + "..."
        opening_surf = self.f_tiny.render(opening_label, True, (170, 190, 205))
        self.screen.blit(opening_surf, (x + 10, y + 28))

        w_cap = self._captured_material_points('w')
        b_cap = self._captured_material_points('b')
        cap_text = self.f_tiny.render(f"W cap: +{w_cap}   B cap: +{b_cap}", True, (185, 210, 185))
        self.screen.blit(cap_text, (x + 10, y + 46))

        # Captured icons (captured-by side) and totals
        icon_y = y + 65
        wx = x + 10
        self._draw_small_piece_icon('wP', wx, icon_y, size=12)
        self.screen.blit(self.f_tiny.render('x', True, (170, 170, 170)), (wx + 14, icon_y - 1))
        self.screen.blit(self.f_tiny.render(str(len(self.game.captured.get('w', []))), True, (220, 220, 220)), (wx + 22, icon_y - 1))

        bx = x + 72
        self._draw_small_piece_icon('bP', bx, icon_y, size=12)
        self.screen.blit(self.f_tiny.render('x', True, (170, 170, 170)), (bx + 14, icon_y - 1))
        self.screen.blit(self.f_tiny.render(str(len(self.game.captured.get('b', []))), True, (220, 220, 220)), (bx + 22, icon_y - 1))

        for i, line in enumerate(self._recent_move_lines(max_pairs=3)):
            line_color = (210, 210, 210)
            if self.post_analysis_enabled:
                if 'Blunder' in line:
                    line_color = (238, 120, 120)
                elif 'Analysis Error' in line:
                    line_color = (245, 135, 135)
                elif 'Mistake' in line:
                    line_color = (235, 175, 95)
                elif 'Inaccuracy' in line:
                    line_color = (220, 210, 120)
                elif 'Brilliant Move' in line:
                    line_color = (130, 210, 255)
                elif 'Great Move' in line:
                    line_color = (120, 220, 170)
                elif 'Good Move' in line:
                    line_color = (170, 220, 130)
                elif 'Book Move' in line:
                    line_color = (185, 205, 235)
            surf = self.f_tiny.render(line, True, line_color)
            self.screen.blit(surf, (x + 10, y + 86 + i * 16))

        if self.analysis_active():
            if self.analysis_move_idx < 0:
                l0 = self.f_tiny.render("Start position", True, (205, 225, 235))
                self.screen.blit(l0, (x + 10, y + 140))
                l0b = self.f_tiny.render("Use Next to step through moves", True, (175, 195, 210))
                self.screen.blit(l0b, (x + 10, y + 156))
            elif self.analysis_move_idx < len(self.game.move_list):
                item = self.game.move_list[self.analysis_move_idx]
                move_no = self.analysis_move_idx // 2 + 1
                side = 'White' if item.get('color') == 'w' else 'Black'
                tag = str(item.get('analysis_tag', ''))
                if not tag:
                    tag = 'Computing...'
                loss = int(item.get('analysis_loss_cp', 0) or 0)
                cands = item.get('analysis_candidates', [])
                best_uci = str(cands[0]) if cands else ''
                note = str(item.get('analysis_note', ''))
                played = str(item.get('notation', ''))

                l1 = self.f_tiny.render(f"Move {move_no} ({side}): {played}", True, (230, 230, 230))
                self.screen.blit(l1, (x + 10, y + 140))
                tag_col = (238, 120, 120) if tag == 'Blunder' else (245, 135, 135) if tag == 'Analysis Error' else (235, 175, 95) if tag == 'Mistake' else (220, 210, 120) if tag == 'Inaccuracy' else (130, 210, 255) if tag == 'Brilliant Move' else (120, 220, 170) if tag == 'Great Move' else (170, 220, 130) if tag == 'Good Move' else (185, 205, 235) if tag == 'Book Move' else (200, 200, 120) if tag == 'Computing...' else (160, 225, 170)
                l2 = self.f_tiny.render(f"{tag} | loss {loss}cp", True, tag_col)
                self.screen.blit(l2, (x + 10, y + 156))
                if best_uci and best_uci != '(none)':
                    cand_txt = f"Candidates: {', '.join([str(c) for c in cands[:3]])}"
                    if len(cand_txt) > 46:
                        cand_txt = cand_txt[:43] + '...'
                    l3 = self.f_tiny.render(cand_txt, True, (160, 205, 235))
                    self.screen.blit(l3, (x + 10, y + 172))
                if note:
                    if len(note) > 38:
                        note = note[:35] + '...'
                    l4 = self.f_tiny.render(note, True, (195, 205, 220))
                    self.screen.blit(l4, (x + 10, y + 188))

            # Analysis control row
            row_y = y + h - 40
            gap = 8
            bw = (w - 20 - gap * 2) // 3
            self.btn_an_prev = pygame.Rect(x + 10, row_y, bw, 30)
            self.btn_an_next = pygame.Rect(self.btn_an_prev.right + gap, row_y, bw, 30)
            self.btn_an_exit = pygame.Rect(self.btn_an_next.right + gap, row_y, bw, 30)

            mx, my = pygame.mouse.get_pos()
            controls = [
                (self.btn_an_prev, 'Prev', (72, 92, 110), (92, 112, 130), self.analysis_move_idx <= -1),
                (self.btn_an_next, 'Next', (72, 92, 110), (92, 112, 130), self.analysis_move_idx >= len(self.game.move_list) - 1),
                (self.btn_an_exit, 'Exit', (110, 74, 74), (132, 90, 90), False),
            ]
            for b, txt, base, hover, disabled in controls:
                is_hover = b.collidepoint((mx, my)) and not disabled
                col = hover if is_hover else base
                if disabled:
                    col = (58, 58, 58)
                pygame.draw.rect(self.screen, col, b, border_radius=6)
                ts = self.f_tiny.render(txt, True, (235, 235, 235) if not disabled else (130, 130, 130))
                self.screen.blit(ts, (b.centerx - ts.get_width() // 2, b.centery - ts.get_height() // 2))

        if not self.analysis_active():
            findings = self._analysis_findings_text(limit=2)
            for i, line in enumerate(findings):
                if len(line) > 56:
                    line = line[:53] + "..."
                ds = self.f_tiny.render(line, True, (190, 205, 225))
                self.screen.blit(ds, (x + 10, y + 138 + i * 14))

        # Post-game analysis trend chart
        if self.post_analysis_enabled and self.game.game_over and not self.analysis_active():
            if self.analysis_busy:
                busy = self.f_tiny.render("Analyzing...", True, (200, 200, 120))
                self.screen.blit(busy, (x + w - busy.get_width() - 10, y + 8))
            elif len(self.eval_trend) >= 2:
                graph_w = 120
                graph_h = 44
                gx = x + w - graph_w - 10
                gy = y + h - graph_h - 8
                pygame.draw.rect(self.screen, (30, 30, 30), (gx, gy, graph_w, graph_h), border_radius=5)
                pygame.draw.rect(self.screen, (80, 80, 80), (gx, gy, graph_w, graph_h), 1, border_radius=5)
                vals = [max(-800, min(800, v)) for v in self.eval_trend]
                max_abs = max(1, max(abs(v) for v in vals))
                pts = []
                for i, v in enumerate(vals):
                    px = gx + 4 + int((graph_w - 8) * i / max(1, len(vals) - 1))
                    py = gy + graph_h // 2 - int((graph_h // 2 - 4) * (v / max_abs))
                    pts.append((px, py))
                if len(pts) >= 2:
                    pygame.draw.lines(self.screen, (130, 220, 150), False, pts, 2)
                pygame.draw.line(self.screen, (95, 95, 95), (gx + 3, gy + graph_h // 2), (gx + graph_w - 3, gy + graph_h // 2), 1)

    def _layout_settings_modal(self) -> pygame.Rect:
        modal_w = 540
        modal_h = 430
        modal_x = (WINDOW_WIDTH - modal_w) // 2
        modal_y = (WINDOW_HEIGHT - modal_h) // 2
        modal = pygame.Rect(modal_x, modal_y, modal_w, modal_h)

        row_h = 42
        gap_x = 16
        gap_y = 10
        col_w = (modal_w - 44 - gap_x) // 2
        left_x = modal_x + 22
        right_x = left_x + col_w + gap_x
        row0_y = modal_y + 92

        left_col = [self.btn_mode, self.btn_side, self.btn_diff, self.btn_elo]
        right_col = [self.btn_engine, self.btn_theme, self.btn_time, self.btn_timer_toggle]

        for idx, rect in enumerate(left_col):
            rect.x = left_x
            rect.y = row0_y + idx * (row_h + gap_y)
            rect.w = col_w
            rect.h = row_h
        for idx, rect in enumerate(right_col):
            rect.x = right_x
            rect.y = row0_y + idx * (row_h + gap_y)
            rect.w = col_w
            rect.h = row_h

        action_y = modal.bottom - 56
        action_w = (modal_w - 44 - 10) // 2
        self.btn_claim_draw.x = modal_x + 22
        self.btn_claim_draw.y = action_y
        self.btn_claim_draw.w = action_w
        self.btn_claim_draw.h = 38

        self.btn_resign.x = self.btn_claim_draw.right + 10
        self.btn_resign.y = action_y
        self.btn_resign.w = action_w
        self.btn_resign.h = 38

        return modal

    def draw_settings_modal(self):
        if not self.settings_shown:
            return

        # Backdrop across the whole app for a real modal feel.
        shade = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        self.screen.blit(shade, (0, 0))

        mx = pygame.mouse.get_pos()
        modal = self._layout_settings_modal()
        pygame.draw.rect(self.screen, (34, 34, 34), modal, border_radius=12)
        pygame.draw.rect(self.screen, (95, 95, 95), modal, 2, border_radius=12)

        title = self.f_med.render("Settings", True, TEXT_GOLD)
        self.screen.blit(title, (modal.x + 16, modal.y + 14))

        close_rect = pygame.Rect(modal.right - 42, modal.y + 10, 30, 30)
        pygame.draw.rect(self.screen, (70, 70, 70), close_rect, border_radius=6)
        close_txt = self.f_small.render("X", True, (235, 235, 235))
        self.screen.blit(close_txt, (close_rect.centerx - close_txt.get_width() // 2,
                                     close_rect.centery - close_txt.get_height() // 2))

        left_buttons = [
            (self.btn_mode, "Mode: PvP" if self.mode == 'pvp' else "Mode: PvAI", False),
            (self.btn_side, "AI: White" if self.ai_color == 'w' else "AI: Black", self.mode != 'pvai'),
            (self.btn_diff, f"Difficulty: {self.ai_difficulty}", self.mode != 'pvai'),
            (self.btn_elo, f"ELO: {self.ai_elo}", self.mode != 'pvai'),
        ]
        right_buttons = [
            (self.btn_engine, self._engine_label(), False),
            (self.btn_theme, f"Theme: {self.board_theme.title()}", False),
            (self.btn_time, self._time_control_label(), False),
            (self.btn_timer_toggle, f"Timer: {'ON' if self.timer_enabled else 'OFF'}", False),
        ]

        for rect, label, disabled in left_buttons:
            is_hover = rect.collidepoint(mx) and not disabled
            color = (66, 96, 116) if not is_hover else (84, 114, 134)
            if disabled:
                color = (58, 58, 58)
            pygame.draw.rect(self.screen, color, rect, border_radius=7)
            text = self.f_small.render(label, True, (225, 225, 225) if not disabled else (130, 130, 130))
            self.screen.blit(text, (rect.centerx - text.get_width() // 2,
                                   rect.centery - text.get_height() // 2))

        for rect, label, disabled in right_buttons:
            is_hover = rect.collidepoint(mx) and not disabled
            color = (64, 106, 98) if not is_hover else (82, 124, 116)
            if disabled:
                color = (58, 58, 58)
            pygame.draw.rect(self.screen, color, rect, border_radius=7)
            text = self.f_small.render(label, True, (225, 225, 225) if not disabled else (130, 130, 130))
            self.screen.blit(text, (rect.centerx - text.get_width() // 2,
                                   rect.centery - text.get_height() // 2))

        can_claim = self.game.can_claim_threefold() and not self.game.game_over
        claim_hover = self.btn_claim_draw.collidepoint(mx) and can_claim
        claim_color = (84, 104, 64) if can_claim else (58, 58, 58)
        if claim_hover:
            claim_color = (104, 124, 82)
        pygame.draw.rect(self.screen, claim_color, self.btn_claim_draw, border_radius=8)
        claim_label = "Claim 3-fold" if can_claim else "3-fold unavailable"
        claim_text = self.f_tiny.render(claim_label, True, (235, 235, 235) if can_claim else (130, 130, 130))
        self.screen.blit(claim_text, (self.btn_claim_draw.centerx - claim_text.get_width() // 2,
                                      self.btn_claim_draw.centery - claim_text.get_height() // 2))

        resign_hover = self.btn_resign.collidepoint(mx)
        resign_color = (155, 58, 58) if not resign_hover else (180, 70, 70)
        pygame.draw.rect(self.screen, resign_color, self.btn_resign, border_radius=8)
        resign_text = self.f_small.render("Resign", True, (245, 245, 245))
        self.screen.blit(resign_text, (self.btn_resign.centerx - resign_text.get_width() // 2,
                                       self.btn_resign.centery - resign_text.get_height() // 2))

    def draw_panel(self):
        mx = pygame.mouse.get_pos()
        
        # Panel background
        pygame.draw.rect(self.screen, PANEL_BG,
                        (PANEL_X - 6, 0, WINDOW_WIDTH - PANEL_X + 6, WINDOW_HEIGHT))
        pygame.draw.line(self.screen, (50, 50, 50),
                        (PANEL_X - 6, 0), (PANEL_X - 6, WINDOW_HEIGHT), 3)
        
        # Header with title and settings button
        title = self.f_big.render("Chess", True, TEXT_GOLD)
        self.screen.blit(title, (PANEL_X + 12, 12))
        
        # Settings gear button (always visible)
        settings_hover = self.btn_settings.collidepoint(mx)
        settings_color = (120, 180, 120) if settings_hover else (80, 140, 80)
        pygame.draw.circle(self.screen, settings_color, self.btn_settings.center, 18)
        gear_text = self.f_med.render("⚙", True, TEXT_BRIGHT)
        self.screen.blit(gear_text, (self.btn_settings.centerx - gear_text.get_width() // 2,
                                    self.btn_settings.centery - gear_text.get_height() // 2))
        
        # Player cards (compact)
        is_white_active = self.timer_running and self.game.turn == 'w' and not self.game.game_over
        is_black_active = self.timer_running and self.game.turn == 'b' and not self.game.game_over
        self.draw_player_card('b', 65, is_black_active)
        self.draw_player_card('w', 125, is_white_active)
        
        # Core gameplay buttons (always visible)
        if self.game.game_over:
            play_label = "New Game"
        elif not self.timer_running:
            play_label = "Play"
        else:
            play_label = "Playing..."
        
        core_buttons = [
            (self.btn_new, play_label, BTN_NORMAL, BTN_HOVER),
            (self.btn_undo, "← Undo", BTN_NORMAL, BTN_HOVER),
            (self.btn_hint, "✦ Hint" if not self.hint_thinking else "...", BTN_NORMAL, BTN_HOVER),
        ]
        
        for rect, label, normal_color, hover_color in core_buttons:
            is_hover = rect.collidepoint(mx)
            color = hover_color if is_hover else normal_color
            if self.timer_running and rect == self.btn_new and not self.game.game_over:
                color = (75, 95, 115)
            pygame.draw.rect(self.screen, color, rect, border_radius=6)
            text = self.f_small.render(label, True, (255, 255, 255))
            self.screen.blit(text, (rect.centerx - text.get_width() // 2,
                                   rect.centery - text.get_height() // 2))
        
        # Status message (bottom)
        y = 680
        status_color = (255, 100, 100) if 'Check' in self.game.status and 'mate' not in self.game.status.lower() \
            else TEXT_GOLD if ('wins' in self.game.status or 'draw' in self.game.status.lower()) \
            else (180, 180, 180)
        status = self.f_tiny.render(self.game.status, True, status_color)
        self.screen.blit(status, (PANEL_X + (PANEL_W - status.get_width()) // 2, y))
        
        # Sound toggle indicator
        sound_text = "🔊" if self.sound_manager.enabled else "🔇"
        sound_surf = self.f_med.render(sound_text, True, TEXT_DIM)
        self.screen.blit(sound_surf, (PANEL_X + PANEL_W - 40, WINDOW_HEIGHT - 40))

    def draw_promo(self):
        _, _, color = self.game.promo_pend
        opts = ['Q', 'R', 'B', 'N']
        dw = SQUARE_SIZE * 4 + 24
        dh = SQUARE_SIZE + 50
        dx = BOARD_X + (BOARD_SIZE - dw) // 2
        dy = BOARD_Y + BOARD_SIZE // 2 - dh // 2
        mx = pygame.mouse.get_pos()
        
        # Background
        pygame.draw.rect(self.screen, (30, 30, 30),
                        (dx - 8, dy - 8, dw + 16, dh + 16), border_radius=15)
        pygame.draw.rect(self.screen, (240, 217, 181),
                        (dx, dy, dw, dh), border_radius=12)
        
        # Title
        tl = self.f_med.render("Promote to:", True, (50, 50, 50))
        self.screen.blit(tl, (dx + (dw - tl.get_width()) // 2, dy + 8))
        
        self.promo_rects = {}
        for i, pt in enumerate(opts):
            r = pygame.Rect(dx + 6 + i * (SQUARE_SIZE + 6), dy + 35, SQUARE_SIZE, SQUARE_SIZE)
            self.promo_rects[pt] = r
            bg = (200, 180, 150) if r.collidepoint(mx) else (220, 200, 170)
            pygame.draw.rect(self.screen, bg, r, border_radius=8)
            pygame.draw.rect(self.screen, (100, 80, 60), r, 2, border_radius=8)
            self.blit_piece(color + pt, r.x, r.y)
    
    def draw_game_over(self):
        ov = pygame.Surface((BOARD_SIZE, BOARD_SIZE), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 160))
        self.screen.blit(ov, (BOARD_X, BOARD_Y))
        
        g = self.game
        if g.winner == 'draw':
            m1, c1 = "Draw!", TEXT_GOLD
        else:
            w = 'White' if g.winner == 'w' else 'Black'
            m1, c1 = f"{w} Wins!", TEXT_GOLD
        m2 = g.status
        m3 = self._detect_opening()
        
        cx = BOARD_X + BOARD_SIZE // 2
        cy = BOARD_Y + BOARD_SIZE // 2
        
        t1 = self.f_title.render(m1, True, c1)
        t2 = self.f_med.render(m2, True, (235, 235, 235))
        t3 = self.f_small.render(m3, True, (180, 205, 220))
        
        self.screen.blit(t1, (cx - t1.get_width() // 2, cy - 70))
        self.screen.blit(t2, (cx - t2.get_width() // 2, cy + 5))
        self.screen.blit(t3, (cx - t3.get_width() // 2, cy + 42))

        # Game-over action row
        row_y = cy + 88
        btn_h = 36
        gap = 10
        btn_w = (BOARD_SIZE - 80 - 2 * gap) // 3
        x0 = BOARD_X + 40
        self.btn_go_rematch = pygame.Rect(x0, row_y, btn_w, btn_h)
        self.btn_go_analyze = pygame.Rect(x0 + btn_w + gap, row_y, btn_w, btn_h)
        self.btn_go_export = pygame.Rect(x0 + 2 * (btn_w + gap), row_y, btn_w, btn_h)

        mx, my = pygame.mouse.get_pos()
        items = [
            (self.btn_go_rematch, "Rematch", (58, 122, 68), (76, 152, 88)),
            (self.btn_go_analyze, "Analyze: ON" if self.post_analysis_enabled else "Analyze", (68, 94, 126), (88, 116, 148)),
            (self.btn_go_export, "Export PGN", (110, 88, 58), (130, 106, 76)),
        ]
        for rect, label, base, hover in items:
            color = hover if rect.collidepoint((mx, my)) else base
            pygame.draw.rect(self.screen, color, rect, border_radius=7)
            txt = self.f_small.render(label, True, (245, 245, 245))
            self.screen.blit(txt, (rect.centerx - txt.get_width() // 2,
                                   rect.centery - txt.get_height() // 2))

    def draw_analysis_loading(self):
        """Draw loading screen overlay while analysis is running."""
        if not (self.post_analysis_enabled and self.analysis_busy):
            return
        
        # Semi-transparent dark overlay
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))
        
        # Center UI
        cx = WINDOW_WIDTH // 2
        cy = WINDOW_HEIGHT // 2
        
        # Animated spinner - rotating dots in circle
        current_time = time.time()
        if self.analysis_start_time:
            elapsed = current_time - self.analysis_start_time
        else:
            elapsed = 0
        
        spinner_angle = (elapsed * 360) % 360
        spinner_rad = math.radians(spinner_angle)
        
        # Draw rotating spinner with 8 dots
        num_dots = 8
        radius = 40
        
        for i in range(num_dots):
            angle_offset = (i * 2 * math.pi) / num_dots
            dot_angle = spinner_rad + angle_offset
            
            dot_x = cx + int(radius * math.cos(dot_angle))
            dot_y = cy + int(radius * math.sin(dot_angle))
            
            # Fade out further dots
            fade = int(200 * (1 - i / num_dots))
            dot_radius = max(2, int(5 * (1 - i / num_dots)))
            pygame.draw.circle(self.screen, (100, 180, 255), (dot_x, dot_y), dot_radius)
        
        # Text
        title = self.f_big.render("Analyzing Game...", True, (200, 220, 255))
        self.screen.blit(title, (cx - title.get_width() // 2, cy - 80))
        
        # Show elapsed time
        if self.analysis_start_time:
            elapsed_text = f"Analyzing for {elapsed:.1f}s"
            elapsed_surf = self.f_small.render(elapsed_text, True, (160, 190, 240))
            self.screen.blit(elapsed_surf, (cx - elapsed_surf.get_width() // 2, cy + 60))
        
        # Progress hint
        hint = self.f_tiny.render("Evaluating all moves... Please wait", True, (140, 170, 220))
        self.screen.blit(hint, (cx - hint.get_width() // 2, cy + 100))
    
    def handle_click(self, pos: Tuple[int, int]):
        g = self.game

        if g.game_over and not self.analysis_active():
            if self.btn_go_rematch.collidepoint(pos):
                self.reset_game()
                return
            if self.btn_go_analyze.collidepoint(pos):
                if self.post_analysis_enabled:
                    self.exit_analysis_mode()
                else:
                    self.enter_analysis_mode()
                return
            if self.btn_go_export.collidepoint(pos):
                try:
                    out_name = f"game_{time.strftime('%Y%m%d_%H%M%S')}.pgn"
                    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), out_name)
                    with open(out_path, 'w', encoding='utf-8') as f:
                        f.write(self.export_pgn_text())
                    self.game.status = f"PGN exported: {out_name}"
                except Exception as ex:
                    self.game.status = f"PGN export failed: {ex}"
                return

        if self.analysis_active():
            if self.btn_an_prev.collidepoint(pos):
                self.analysis_step(-1)
                return
            if self.btn_an_next.collidepoint(pos):
                self.analysis_step(1)
                return
            if self.btn_an_exit.collidepoint(pos):
                self.exit_analysis_mode()
                return
        
        # Settings button (always active)
        if self.btn_settings.collidepoint(pos):
            self.settings_shown = not self.settings_shown
            return

        if self.settings_shown:
            modal = self._layout_settings_modal()
            close_rect = pygame.Rect(modal.right - 42, modal.y + 10, 30, 30)
            if close_rect.collidepoint(pos):
                self.settings_shown = False
                return
            if not modal.collidepoint(pos):
                self.settings_shown = False
                return
        
        # Button clicks
        if self.btn_new.collidepoint(pos):
            if self.game.game_over:
                self.reset_game()
            elif not self.timer_running:
                self.start_game()
            return
        if self.btn_undo.collidepoint(pos):
            self.take_back()
            return
        if self.btn_hint.collidepoint(pos):
            self.request_hint()
            return
        if self.btn_mode.collidepoint(pos) and self.settings_shown:
            self.mode = 'pvai' if self.mode == 'pvp' else 'pvp'
            self.reset_game()
            return
        if self.btn_side.collidepoint(pos) and self.settings_shown:
            if self.mode == 'pvai':
                self.toggle_ai_color()
                self.reset_game()
            return
        if self.btn_diff.collidepoint(pos) and self.settings_shown:
            self.cycle_ai_difficulty()
            self.cancel_ai_job()
            return
        if self.btn_engine.collidepoint(pos) and self.settings_shown:
            self.toggle_ai_backend()
            self.cancel_ai_job()
            return
        if self.btn_theme.collidepoint(pos) and self.settings_shown:
            self.toggle_board_theme()
            return
        if self.btn_elo.collidepoint(pos) and self.settings_shown:
            if self.mode == 'pvai':
                self.cycle_ai_elo()
                self.cancel_ai_job()
            return
        if self.btn_time.collidepoint(pos) and self.settings_shown:
            if not self.timer_running:
                self.cycle_time_control()
            return
        if self.btn_timer_toggle.collidepoint(pos) and self.settings_shown:
            if not self.timer_running:
                self._toggle_timer_enabled()
            return
        if self.btn_claim_draw.collidepoint(pos) and self.settings_shown:
            self.claim_threefold_draw()
            return
        if self.btn_resign.collidepoint(pos) and self.settings_shown:
            self.settings_shown = False
            self.resign_current_player()
            return

        if self.settings_shown:
            return
        
        if g.game_over or self.animating or self.dragging:
            return

        if not self.timer_running:
            return
        
        if self.is_ai_turn():
            return
        
        if g.promo_pend:
            for pt, rect in self.promo_rects.items():
                if rect.collidepoint(pos):
                    mover = g.promo_pend[2]
                    g.promote(pt)
                    self._apply_increment(mover)
                    return
        
        sq = self.px_sq(*pos)
        if sq is None:
            return
        
        row, col = sq
        piece = g.board[row][col]
        
        if g.selected:
            sr, sc = g.selected
            if (row, col) in g.valid_moves:
                moving = g.board[sr][sc]
                fr, fc, tr, tc = sr, sc, row, col
                
                captured = g.board[tr][tc]
                is_capture = captured is not None or (moving[1] == 'P' and g.ep_target == (tr, tc))
                
                def finish(piece=moving, r1=fr, c1=fc, r2=tr, c2=tc, cap=is_capture):
                    g.board[r1][c1] = piece
                    g.make_move(r1, c1, r2, c2)
                    if not g.promo_pend:
                        self._apply_increment(piece[0])
                    self._log_completed_move(piece[0], r1, c1, r2, c2)
                    self.animating = False
                    with self._hint_lock:
                        self.hint_move = None
                        self.hint_score = None
                    if cap:
                        self.mark_capture_burst(r2, c2)
                        self.sound_manager.play('capture')
                    else:
                        self.sound_manager.play('move')
                    if g.in_check:
                        self.sound_manager.play('check')
                self.launch_anim(moving, fr, fc, tr, tc, finish)
                
                g.board[fr][fc] = None
            elif piece and g.get_color(piece) == g.turn:
                g.selected = (row, col)
                g.valid_moves = g.legal_moves(row, col)
            else:
                g.selected = None
                g.valid_moves = []
        else:
            if piece and g.get_color(piece) == g.turn:
                g.selected = (row, col)
                g.valid_moves = g.legal_moves(row, col)
    
    def handle_mouse_motion(self, pos: Tuple[int, int]):
        if self.dragging and self.drag_piece:
            self.drag_pos = pos
    
    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            self.last_move_arrow_phase += dt
            self.check_pulse_phase += dt
            self._update_timers()
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    g = self.game
                    sq = self.px_sq(*event.pos)
                    started_drag = False
                    
                    if sq and self.timer_running and not g.game_over and not self.animating and not self.is_ai_turn() and not self.settings_shown:
                        row, col = sq
                        piece = g.board[row][col]
                        if piece and g.get_color(piece) == g.turn:
                            self.drag_legal_moves = g.legal_moves(row, col)
                            g.selected = (row, col)
                            g.valid_moves = self.drag_legal_moves[:]
                            self.dragging = True
                            self.drag_piece = piece
                            self.drag_start = (row, col)
                            self.drag_pos = event.pos
                            g.board[row][col] = None
                            self.sound_manager.play('move')
                            started_drag = True

                    if not started_drag:
                        self.handle_click(event.pos)
                
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    if self.dragging:
                        g = self.game
                        sq = self.px_sq(*event.pos)
                        
                        if sq and self.drag_start:
                            fr, fc = self.drag_start
                            tr, tc = sq
                            
                            if (tr, tc) in self.drag_legal_moves:
                                moving = self.drag_piece
                                captured = g.board[tr][tc]
                                is_capture = captured is not None or \
                                            (moving and moving[1] == 'P' and g.ep_target == (tr, tc))
                                
                                def finish(piece=moving, r1=fr, c1=fc, r2=tr, c2=tc, cap=is_capture):
                                    g.board[r1][c1] = piece
                                    g.make_move(r1, c1, r2, c2)
                                    if not g.promo_pend:
                                        self._apply_increment(piece[0])
                                    self._log_completed_move(piece[0], r1, c1, r2, c2)
                                    self.animating = False
                                    with self._hint_lock:
                                        self.hint_move = None
                                        self.hint_score = None
                                    if cap:
                                        self.mark_capture_burst(r2, c2)
                                        self.sound_manager.play('capture')
                                    else:
                                        self.sound_manager.play('move')
                                    if g.in_check:
                                        self.sound_manager.play('check')
                                self.launch_anim(moving, fr, fc, tr, tc, finish)
                                
                                g.board[fr][fc] = None
                            else:
                                g.board[fr][fc] = self.drag_piece
                                if (tr, tc) != (fr, fc):
                                    self.sound_manager.play('invalid')
                        elif self.drag_start:
                            fr, fc = self.drag_start
                            g.board[fr][fc] = self.drag_piece
                            self.sound_manager.play('invalid')
                        
                        self.dragging = False
                        self.drag_piece = None
                        self.drag_start = None
                        self.drag_pos = None
                        self.drag_legal_moves = []
                
                elif event.type == pygame.MOUSEMOTION:
                    self.handle_mouse_motion(event.pos)
                
                elif event.type == pygame.KEYDOWN:
                    if self.analysis_active() and event.key in (pygame.K_LEFT, pygame.K_a):
                        self.analysis_step(-1)
                    elif self.analysis_active() and event.key in (pygame.K_RIGHT, pygame.K_d):
                        self.analysis_step(1)
                    elif self.analysis_active() and event.key == pygame.K_ESCAPE:
                        self.exit_analysis_mode()
                    if event.key == pygame.K_z and (event.mod & pygame.KMOD_CTRL):
                        self.take_back()
                    elif event.key == pygame.K_h:
                        self.request_hint()
                    elif event.key == pygame.K_n:
                        if self.game.game_over:
                            self.reset_game()
                        elif not self.timer_running:
                            self.start_game()
                    elif event.key == pygame.K_s:
                        self.sound_manager.toggle()
                    elif event.key == pygame.K_l:
                        self.ai_debug_logs = not self.ai_debug_logs
                        state = "ON" if self.ai_debug_logs else "OFF"
                        print(f"[AI] debug logging {state}", flush=True)
            
            # Animation
            if self.animating:
                self.anim_t += dt / ANIM_SECS
                if self.anim_t >= 1.0:
                    self.anim_t = 1.0
                    cb = self.anim_cb
                    self.animating = False
                    self.anim_cb = None
                    if cb:
                        cb()
            
            # AI move
            if self.timer_running and not self.animating and not self.game.game_over and not self.game.promo_pend:
                if self.is_ai_turn():
                    with self._ai_lock:
                        ready = (self.ai_move is not None)
                        busy = self.ai_thinking
                        no_move = self.ai_no_move_pending
                        if no_move:
                            self.ai_no_move_pending = False

                    if no_move:
                        if self._resolve_no_move_state():
                            if self.ai_debug_logs:
                                print("[AI] no legal moves -> game over", flush=True)
                        else:
                            legal = self.game.all_legal_moves()
                            if legal:
                                with self._ai_lock:
                                    self.ai_move = legal[0]
                                if self.ai_debug_logs:
                                    print(
                                        f"[AI] fallback move={self._move_to_uci(legal[0])}",
                                        flush=True,
                                    )
                            elif self.ai_debug_logs:
                                print("[AI] no move returned and no legal moves found", flush=True)
                    
                    if ready:
                        self.play_ai_move()
                    elif not busy:
                        self.request_ai_move()
            
            # Render
            self.screen.fill((18, 18, 18))
            self.draw_board()
            
            if self.dragging:
                self.draw_drag_piece()
            elif self.animating:
                self.draw_anim_piece()
            
            self.draw_panel()
            self.draw_move_history_overlay()
            self.draw_settings_modal()
            
            if self.game.promo_pend:
                self.draw_promo()
            
            if self.game.game_over:
                if self.analysis_active():
                    # Keep board visible for move-by-move analysis mode.
                    pass
                else:
                    self.draw_game_over()
            
            # Draw loading screen overlay if analysis is running
            self.draw_analysis_loading()
            
            pygame.display.flip()


if __name__ == "__main__":
    ChessUI().run()