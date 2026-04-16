import pygame
import sys
import copy
import threading
import time
import os
import math
import random
from typing import Optional, Tuple, List, Dict, Any
from enum import Enum

# ── Pygame init ───────────────────────────────────────────────────────────────
pygame.init()
pygame.mixer.init()

# ── Layout constants ──────────────────────────────────────────────────────────
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 800
BOARD_SIZE = 560
SQUARE_SIZE = BOARD_SIZE // 8
BOARD_X = (WINDOW_WIDTH - BOARD_SIZE) // 2
BOARD_Y = 80
PANEL_X = BOARD_X + BOARD_SIZE + 20
PANEL_W = WINDOW_WIDTH - PANEL_X - 30

# ── Colours (modern chess.com style) ─────────────────────────────────────────
LIGHT_SQ = (240, 217, 181)
DARK_SQ = (181, 136, 99)
PANEL_BG = (30, 30, 35)
PANEL_BG_LIGHT = (45, 45, 52)
BTN_NORMAL = (53, 101, 148)
BTN_HOVER = (70, 130, 200)
BTN_ACTIVE = (40, 80, 120)
TEXT_DIM = (150, 150, 160)
TEXT_BRIGHT = (245, 245, 250)
GOLD = (255, 200, 70)
HINT_COLOR = (100, 200, 255)
LAST_MOVE_COLOR = (150, 180, 100)
SELECTED_COLOR = (80, 160, 255)
CHECK_COLOR = (220, 50, 50)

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

ANIM_SECS = 0.12
FPS = 60

# ── Sound file paths (optional) ───────────────────────────────────────────────
SOUND_FILES = {
    'move': 'move.wav',
    'capture': 'capture.wav',
    'check': 'check.wav',
    'invalid': 'invalid.wav',
}

class GameMode(Enum):
    PVP = "pvp"
    PVA = "pvai"

# ─────────────────────────────────────────────────────────────────────────────
#  Sound Manager
# ─────────────────────────────────────────────────────────────────────────────
class SoundManager:
    def __init__(self):
        self.sounds = {}
        self.enabled = True
        self._load_sounds()
    
    def _load_sounds(self):
        for name, filepath in SOUND_FILES.items():
            try:
                if os.path.exists(filepath):
                    self.sounds[name] = pygame.mixer.Sound(filepath)
                    self.sounds[name].set_volume(0.3)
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
    
    def toggle(self):
        self.enabled = not self.enabled
        return self.enabled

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
        self.halfmove_clock = 0
        self.fullmove_number = 1
    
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
        self.halfmove_clock = snap['halfmove_clock']
        self.fullmove_number = snap['fullmove_number']
        self.selected = None
        self.valid_moves = []
    
    def push_state(self):
        self.state_stack.append(self.snapshot())
        if len(self.state_stack) > 400:
            self.state_stack.pop(0)
    
    def undo_move(self) -> bool:
        if not self.state_stack:
            return False
        snap = self.state_stack.pop()
        self.restore(snap)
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
    
    def make_move(self, fr: int, fc: int, tr: int, tc: int):
        self.push_state()
        
        piece = self.board[fr][fc]
        color, ptype = piece[0], piece[1]
        opponent = self.opp(color)
        
        captured = self.board[tr][tc]
        
        self.apply_move(self.board, fr, fc, tr, tc, self.ep_target)
        
        if captured:
            self.captured[color].append(captured)
            self.halfmove_clock = 0
        elif ptype == 'P':
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1
        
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
        
        self.ep_target = ((fr + tr) // 2, fc) if ptype == 'P' and abs(tr - fr) == 2 else None
        
        files = 'abcdefgh'
        move_str = f"{files[fc]}{8-fr}{files[tc]}{8-tr}"
        if captured:
            move_str = f"{files[fc]}{8-fr}x{files[tc]}{8-tr}"
        self.history.append(move_str)
        self.last_move = ((fr, fc), (tr, tc))
        
        if ptype == 'P' and (tr == 0 or tr == 7):
            self.promo_pend = (tr, tc, color)
        else:
            self.end_turn()
    
    def promote(self, piece_type: str):
        if self.promo_pend:
            r, c, color = self.promo_pend
            self.board[r][c] = color + piece_type
            self.promo_pend = None
            self.end_turn()
    
    def end_turn(self):
        self.turn = self.opp(self.turn)
        if self.turn == 'w':
            self.fullmove_number += 1
        
        self.selected = None
        self.valid_moves = []
        self.in_check = self.in_check_state(self.board, self.turn)
        
        any_legal = any(
            self.legal_moves(r, c)
            for r in range(8) for c in range(8)
            if self.get_color(self.board[r][c]) == self.turn
        )
        
        if not any_legal:
            self.game_over = True
            if self.in_check:
                self.winner = self.opp(self.turn)
                winner_name = 'White' if self.winner == 'w' else 'Black'
                self.status = f"Checkmate! {winner_name} wins!"
            else:
                self.winner = 'draw'
                self.status = "Stalemate! It's a draw!"
        elif self.halfmove_clock >= 100:
            self.game_over = True
            self.winner = 'draw'
            self.status = "Draw by fifty-move rule!"
        else:
            who = 'White' if self.turn == 'w' else 'Black'
            self.status = f"{who} is in Check!" if self.in_check else f"{who}'s turn"

# ─────────────────────────────────────────────────────────────────────────────
#  Enhanced AI with Better Evaluation
# ─────────────────────────────────────────────────────────────────────────────
class EnhancedAI:
    PIECE_VAL = {'P': 100, 'N': 320, 'B': 330, 'R': 500, 'Q': 900, 'K': 20000}
    
    PST = {
        'P': [
            [0, 0, 0, 0, 0, 0, 0, 0],
            [50, 50, 50, 50, 50, 50, 50, 50],
            [10, 10, 20, 30, 30, 20, 10, 10],
            [5, 5, 10, 25, 25, 10, 5, 5],
            [0, 0, 0, 20, 20, 0, 0, 0],
            [5, -5, -10, 0, 0, -10, -5, 5],
            [5, 10, 10, -20, -20, 10, 10, 5],
            [0, 0, 0, 0, 0, 0, 0, 0],
        ],
        'N': [
            [-50, -40, -30, -30, -30, -30, -40, -50],
            [-40, -20, 0, 5, 5, 0, -20, -40],
            [-30, 0, 10, 15, 15, 10, 0, -30],
            [-30, 5, 15, 20, 20, 15, 5, -30],
            [-30, 0, 15, 20, 20, 15, 0, -30],
            [-30, 5, 10, 15, 15, 10, 5, -30],
            [-40, -20, 0, 0, 0, 0, -20, -40],
            [-50, -40, -30, -30, -30, -30, -40, -50],
        ],
        'B': [
            [-20, -10, -10, -10, -10, -10, -10, -20],
            [-10, 5, 0, 0, 0, 0, 5, -10],
            [-10, 10, 10, 10, 10, 10, 10, -10],
            [-10, 0, 10, 10, 10, 10, 0, -10],
            [-10, 5, 5, 10, 10, 5, 5, -10],
            [-10, 0, 5, 10, 10, 5, 0, -10],
            [-10, 0, 0, 0, 0, 0, 0, -10],
            [-20, -10, -10, -10, -10, -10, -10, -20],
        ],
        'R': [
            [0, 0, 0, 5, 5, 0, 0, 0],
            [-5, 0, 0, 0, 0, 0, 0, -5],
            [-5, 0, 0, 0, 0, 0, 0, -5],
            [-5, 0, 0, 0, 0, 0, 0, -5],
            [-5, 0, 0, 0, 0, 0, 0, -5],
            [-5, 0, 0, 0, 0, 0, 0, -5],
            [5, 10, 10, 10, 10, 10, 10, 5],
            [0, 0, 0, 0, 0, 0, 0, 0],
        ],
        'Q': [
            [-20, -10, -10, -5, -5, -10, -10, -20],
            [-10, 0, 5, 5, 5, 5, 0, -10],
            [-10, 5, 5, 5, 5, 5, 5, -10],
            [-5, 0, 5, 5, 5, 5, 0, -5],
            [0, 0, 5, 5, 5, 5, 0, -5],
            [-10, 5, 5, 5, 5, 5, 0, -10],
            [-10, 0, 5, 0, 0, 0, 0, -10],
            [-20, -10, -10, -5, -5, -10, -10, -20],
        ],
        'K': [
            [20, 30, 10, 0, 0, 10, 30, 20],
            [20, 20, 0, 0, 0, 0, 20, 20],
            [-10, -20, -20, -20, -20, -20, -20, -10],
            [-20, -30, -30, -40, -40, -30, -30, -20],
            [-30, -40, -40, -50, -50, -40, -40, -30],
            [-30, -40, -40, -50, -50, -40, -40, -30],
            [-30, -40, -40, -50, -50, -40, -40, -30],
            [-30, -40, -40, -50, -50, -40, -40, -30],
        ],
    }
    
    def __init__(self, difficulty='Medium'):
        self.difficulty = difficulty
        self.depths = {'Easy': 2, 'Medium': 3, 'Hard': 4, 'Expert': 5}
        self.nodes_searched = 0
    
    def set_difficulty(self, difficulty):
        self.difficulty = difficulty
    
    def get_depth(self):
        return self.depths.get(self.difficulty, 3)
    
    def evaluate(self, game: ChessGame) -> int:
        score = 0
        
        for r in range(8):
            for c in range(8):
                p = game.board[r][c]
                if not p:
                    continue
                color, ptype = p[0], p[1]
                val = self.PIECE_VAL[ptype]
                
                pst_r = (7 - r) if color == 'w' else r
                pst = self.PST[ptype][pst_r][c]
                
                if color == 'w':
                    score += (val + pst)
                else:
                    score -= (val + pst)
        
        # Mobility bonus
        if not game.game_over:
            white_moves = 0
            black_moves = 0
            for r in range(8):
                for c in range(8):
                    piece = game.board[r][c]
                    if piece:
                        if piece[0] == 'w':
                            white_moves += len(game.legal_moves(r, c))
                        elif piece[0] == 'b':
                            black_moves += len(game.legal_moves(r, c))
            score += (white_moves - black_moves) * 5
        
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
        opponent = game.opp(color)
        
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
        game.turn = game.opp(game.turn)
        game.game_over = False
        game.winner = None
        game.in_check = False
    
    def _all_moves(self, game: ChessGame) -> List[Tuple[int, int, int, int]]:
        color = game.turn
        moves = []
        for r in range(8):
            for c in range(8):
                if game.get_color(game.board[r][c]) == color:
                    for (tr, tc) in game.legal_moves(r, c):
                        moves.append((r, c, tr, tc))
        
        def move_score(m):
            target = game.board[m[2]][m[3]]
            piece = game.board[m[0]][m[1]]
            score = 0
            if target:
                score += self.PIECE_VAL.get(target[1], 0) * 10
            if piece and piece[1] == 'P' and (m[2] == 0 or m[2] == 7):
                score += 500
            return -score
        
        moves.sort(key=move_score)
        return moves
    
    def _quiescence(self, game: ChessGame, alpha: int, beta: int, maximizing: bool) -> int:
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
        for r in range(8):
            for c in range(8):
                if game.get_color(game.board[r][c]) == color:
                    for (tr, tc) in game.legal_moves(r, c):
                        if game.board[tr][tc]:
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
    
    def minimax(self, game: ChessGame, depth: int, alpha: int, beta: int,
                maximizing: bool) -> Tuple[int, Optional[Tuple[int, int, int, int]]]:
        self.nodes_searched += 1
        
        if depth == 0 or game.game_over:
            return self._quiescence(game, alpha, beta, maximizing), None
        
        moves = self._all_moves(game)
        if not moves:
            return self.evaluate(game), None
        
        best_move = moves[0]
        best_val = -99999 if maximizing else 99999
        
        for m in moves:
            move_data = self._get_move_data(game, *m)
            self._make_move(game, *m)
            
            val, _ = self.minimax(game, depth - 1, alpha, beta, not maximizing)
            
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
        
        return best_val, best_move
    
    def get_best_move(self, game: ChessGame) -> Tuple[Optional[Tuple[int, int, int, int]], int]:
        self.nodes_searched = 0
        maximizing = (game.turn == 'w')
        score, move = self.minimax(game, self.get_depth(), -99999, 99999, maximizing)
        return move, score

# ─────────────────────────────────────────────────────────────────────────────
#  UI / Renderer
# ─────────────────────────────────────────────────────────────────────────────
class ChessUI:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Chess Master - Advanced AI")
        self.clock = pygame.time.Clock()
        self.game = ChessGame()
        self.sound_manager = SoundManager()
        
        glyph_families = "segoeuisymbol,symbola,noto sans symbols,freesans"
        self.f_piece = pygame.font.SysFont(glyph_families, SQUARE_SIZE - 8)
        self.f_cap = pygame.font.SysFont(glyph_families, 18)
        self.f_tiny = pygame.font.SysFont("segoeui,arial", 14)
        self.f_small = pygame.font.SysFont("segoeui,arial", 16)
        self.f_med = pygame.font.SysFont("segoeui,arial", 20, bold=True)
        self.f_big = pygame.font.SysFont("segoeui,arial", 32, bold=True)
        self.f_title = pygame.font.SysFont("segoeui,arial", 44, bold=True)
        
        self.hl_sq = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        self.dot_sq = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        
        self.animating = False
        self.anim_piece: Optional[str] = None
        self.anim_fp = self.anim_tp = (0, 0)
        self.anim_t = 0.0
        self.anim_cb = None
        
        self.promo_rects: Dict[str, pygame.Rect] = {}
        
        self.btn_mode = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 280, PANEL_W, 36)
        self.btn_diff = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 240, PANEL_W, 36)
        self.btn_undo = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 200, PANEL_W, 36)
        self.btn_hint = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 160, PANEL_W, 36)
        self.btn_sound = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 120, PANEL_W, 36)
        self.btn_new = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 80, PANEL_W, 36)
        
        self.mode = GameMode.PVP  # Start in PvP mode so you can test moves
        self.ai_difficulty = 'Medium'
        self.ai = EnhancedAI(self.ai_difficulty)
        self.ai_thinking = False
        self.ai_move: Optional[Tuple[int, int, int, int]] = None
        self.ai_last_think_secs: Optional[float] = None
        self._ai_lock = threading.Lock()
        self._ai_job_id = 0
        
        self.hint_move: Optional[Tuple[int, int, int, int]] = None
        self.hint_score: Optional[int] = None
        self.hint_thinking = False
        self._hint_lock = threading.Lock()
        
        # Drag and drop state
        self.dragging = False
        self.drag_piece: Optional[str] = None
        self.drag_start: Optional[Tuple[int, int]] = None
        self.drag_pos: Optional[Tuple[int, int]] = None
        self.drag_original_piece = None  # Store original piece in case of invalid move
    
    def is_ai_turn(self) -> bool:
        return (self.mode == GameMode.PVA and 
                not self.game.game_over and 
                not self.game.promo_pend and 
                self.game.turn == 'b')
    
    def cycle_ai_difficulty(self):
        order = ['Easy', 'Medium', 'Hard', 'Expert']
        i = order.index(self.ai_difficulty)
        self.ai_difficulty = order[(i + 1) % len(order)]
        self.ai.set_difficulty(self.ai_difficulty)
    
    def cancel_ai_job(self):
        with self._ai_lock:
            self._ai_job_id += 1
            self.ai_move = None
            self.ai_thinking = False
    
    def reset_game(self):
        self.game = ChessGame()
        self.animating = False
        self.dragging = False
        self.drag_piece = None
        self.drag_start = None
        self.drag_pos = None
        self.drag_original_piece = None
        with self._hint_lock:
            self.hint_move = None
            self.hint_score = None
            self.hint_thinking = False
        self.ai_last_think_secs = None
        self.cancel_ai_job()
    
    def request_hint(self):
        if self.game.game_over:
            return
        with self._hint_lock:
            self.hint_move = None
            self.hint_score = None
            self.hint_thinking = True
        
        snap = self.ai._clone(self.game)
        snap.board = [r[:] for r in self.game.board]
        snap.turn = self.game.turn
        snap.ep_target = self.game.ep_target
        snap.castle = {'w': dict(self.game.castle['w']), 'b': dict(self.game.castle['b'])}
        snap.game_over = self.game.game_over
        snap.in_check = self.game.in_check
        
        def _worker():
            move, score = self.ai.get_best_move(snap)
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
            
            snap = self.ai._clone(self.game)
            snap.board = [r[:] for r in self.game.board]
            snap.turn = self.game.turn
            snap.ep_target = self.game.ep_target
            snap.castle = {'w': dict(self.game.castle['w']), 'b': dict(self.game.castle['b'])}
            snap.game_over = self.game.game_over
            snap.in_check = self.game.in_check
            
            def _worker(local_job_id=job_id):
                t0 = time.perf_counter()
                move, _ = self.ai.get_best_move(snap)
                dt = time.perf_counter() - t0
                with self._ai_lock:
                    if local_job_id == self._ai_job_id:
                        self.ai_move = move
                        self.ai_last_think_secs = dt
                        self.ai_thinking = False
            
            threading.Thread(target=_worker, daemon=True).start()
    
    def play_ai_move(self):
        with self._ai_lock:
            move = self.ai_move
            self.ai_move = None
        
        if not move:
            return
        
        fr, fc, tr, tc = move
        moving = self.game.board[fr][fc]
        if not moving:
            return
        
        def finish(piece=moving, r1=fr, c1=fc, r2=tr, c2=tc):
            self.game.board[r1][c1] = piece
            self.game.make_move(r1, c1, r2, c2)
            self.animating = False
            with self._hint_lock:
                self.hint_move = None
                self.hint_score = None
            self.launch_anim(moving, fr, fc, tr, tc, finish)
            self.game.board[fr][fc] = None
        
        self.game.board[fr][fc] = None
    
    def take_back(self):
        if self.animating or self.dragging:
            return
        undone = self.game.undo_move()
        if not undone:
            return
        
        if self.mode == GameMode.PVA and self.game.turn == 'b':
            self.game.undo_move()
        
        with self._hint_lock:
            self.hint_move = None
            self.hint_score = None
            self.hint_thinking = False
        self.ai_last_think_secs = None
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
    
    def blit_piece(self, piece: str, px: int, py: int, alpha: int = 255):
        glyph = GLYPHS.get(piece, '?')
        pc_col = (255, 255, 255) if piece[0] == 'w' else (20, 20, 25)
        out_col = (40, 40, 45) if piece[0] == 'w' else (210, 210, 215)
        
        # Shadow
        sh = self.f_piece.render(glyph, True, (0, 0, 0))
        sh.set_alpha(40)
        self.screen.blit(sh, (px + 3, py + 3))
        
        # Outline
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            s = self.f_piece.render(glyph, True, out_col)
            s.set_alpha(alpha)
            self.screen.blit(s, (px + 1 + dx, py + 1 + dy))
        
        # Main piece
        s = self.f_piece.render(glyph, True, pc_col)
        s.set_alpha(alpha)
        self.screen.blit(s, (px + 1, py + 1))
    
    def draw_board(self):
        g = self.game
        
        # Draw squares
        for r in range(8):
            for c in range(8):
                col = LIGHT_SQ if (r + c) % 2 == 0 else DARK_SQ
                pygame.draw.rect(self.screen, col,
                                (BOARD_X + c * SQUARE_SIZE, BOARD_Y + r * SQUARE_SIZE,
                                 SQUARE_SIZE, SQUARE_SIZE))
        
        # Hint move
        with self._hint_lock:
            hint = self.hint_move
            if hint:
                fr, fc, tr, tc = hint
                for (row, col) in ((fr, fc), (tr, tc)):
                    self.hl_sq.fill((0, 0, 0, 0))
                    pygame.draw.rect(self.hl_sq, HINT_COLOR + (100,),
                                    (0, 0, SQUARE_SIZE, SQUARE_SIZE))
                    self.screen.blit(self.hl_sq, self.sq_px(row, col))
        
        # Last move highlight
        if g.last_move:
            for (r, c) in g.last_move:
                self.hl_sq.fill((0, 0, 0, 0))
                pygame.draw.rect(self.hl_sq, LAST_MOVE_COLOR + (130,),
                                (0, 0, SQUARE_SIZE, SQUARE_SIZE))
                self.screen.blit(self.hl_sq, self.sq_px(r, c))
        
        # Selected square
        if g.selected:
            r, c = g.selected
            self.hl_sq.fill((0, 0, 0, 0))
            pygame.draw.rect(self.hl_sq, SELECTED_COLOR + (160,),
                            (0, 0, SQUARE_SIZE, SQUARE_SIZE), 3)
            self.screen.blit(self.hl_sq, self.sq_px(r, c))
        
        # Check highlight
        if g.in_check and not g.game_over:
            kp = g.king_pos(g.board, g.turn)
            if kp:
                self.hl_sq.fill((0, 0, 0, 0))
                pygame.draw.rect(self.hl_sq, CHECK_COLOR + (180,),
                                (0, 0, SQUARE_SIZE, SQUARE_SIZE))
                self.screen.blit(self.hl_sq, self.sq_px(*kp))
        
        # Valid moves dots
        for (tr, tc) in g.valid_moves:
            self.dot_sq.fill((0, 0, 0, 0))
            target = g.board[tr][tc]
            if target and g.get_color(target) != g.turn:
                pygame.draw.circle(self.dot_sq, (200, 200, 200, 160),
                                  (SQUARE_SIZE // 2, SQUARE_SIZE // 2),
                                  SQUARE_SIZE // 2 - 4, 4)
            else:
                pygame.draw.circle(self.dot_sq, (180, 180, 180, 130),
                                  (SQUARE_SIZE // 2, SQUARE_SIZE // 2),
                                  SQUARE_SIZE // 6)
            self.screen.blit(self.dot_sq, self.sq_px(tr, tc))
        
        # Coordinates
        files = 'abcdefgh'
        for i in range(8):
            fl = self.f_tiny.render(files[i], True, (100, 100, 100))
            self.screen.blit(fl, (BOARD_X + i * SQUARE_SIZE + 5,
                                 BOARD_Y + BOARD_SIZE + 5))
            rl = self.f_tiny.render(str(8 - i), True, (100, 100, 100))
            self.screen.blit(rl, (BOARD_X - 20, BOARD_Y + i * SQUARE_SIZE + 5))
        
        # Pieces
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
        self.blit_piece(self.drag_piece, x - SQUARE_SIZE // 2, y - SQUARE_SIZE // 2, 220)
    
    def draw_anim_piece(self):
        if not self.animating or not self.anim_piece:
            return
        t = self.ease_out_cubic(self.anim_t)
        fx, fy = self.anim_fp
        tx, ty = self.anim_tp
        cx, cy = int(fx + (tx - fx) * t), int(fy + (ty - fy) * t)
        self.blit_piece(self.anim_piece, cx, cy)
    
    def draw_panel(self):
        g = self.game
        mx, my = pygame.mouse.get_pos()
        
        pygame.draw.rect(self.screen, PANEL_BG, (PANEL_X - 6, 0, WINDOW_WIDTH - PANEL_X + 6, WINDOW_HEIGHT))
        pygame.draw.line(self.screen, (60, 60, 70), (PANEL_X - 6, 0), (PANEL_X - 6, WINDOW_HEIGHT), 2)
        
        y = 20
        
        t = self.f_big.render("CHESS MASTER", True, GOLD)
        self.screen.blit(t, (PANEL_X + (PANEL_W - t.get_width()) // 2, y))
        y += 50
        
        sc = (255, 100, 100) if 'Check' in g.status and 'mate' not in g.status.lower() \
            else GOLD if ('wins' in g.status or 'draw' in g.status.lower()) \
            else (200, 210, 220)
        s = self.f_med.render(g.status, True, sc)
        self.screen.blit(s, (PANEL_X + (PANEL_W - s.get_width()) // 2, y))
        y += 38
        
        if not g.game_over:
            dot_col = (240, 240, 240) if g.turn == 'w' else (100, 100, 100)
            txt = "○ White to move" if g.turn == 'w' else "● Black to move"
            tl = self.f_small.render(txt, True, dot_col)
            self.screen.blit(tl, (PANEL_X + 8, y))
            y += 30
        
        pygame.draw.line(self.screen, (60, 60, 70), (PANEL_X, y), (WINDOW_WIDTH - 10, y), 1)
        y += 12
        
        cl = self.f_small.render("Captured Pieces:", True, TEXT_DIM)
        self.screen.blit(cl, (PANEL_X + 5, y))
        y += 22
        
        for color, label in (('w', 'White'), ('b', 'Black')):
            glyphs = ''.join(GLYPHS.get(p, '') for p in g.captured[color][-8:])
            lbl = self.f_small.render(f"{label}:", True, TEXT_BRIGHT)
            self.screen.blit(lbl, (PANEL_X + 5, y))
            if glyphs:
                gs = self.f_cap.render(glyphs, True, (180, 180, 190))
                self.screen.blit(gs, (PANEL_X + 62, y))
            y += 22
        
        y += 6
        pygame.draw.line(self.screen, (60, 60, 70), (PANEL_X, y), (WINDOW_WIDTH - 10, y), 1)
        y += 8
        
        hl = self.f_small.render("Move History:", True, TEXT_DIM)
        self.screen.blit(hl, (PANEL_X + 5, y))
        y += 20
        
        hist_h = 180
        pygame.draw.rect(self.screen, PANEL_BG_LIGHT, (PANEL_X, y, PANEL_W, hist_h), border_radius=6)
        
        moves = g.history
        pairs = [(i // 2 + 1, moves[i], moves[i + 1] if i + 1 < len(moves) else '')
                for i in range(0, len(moves), 2)]
        lh = 20
        visible = hist_h // lh
        
        for idx, (num, wm, bm) in enumerate(pairs[max(0, len(pairs) - visible):]):
            ly = y + idx * lh + 2
            if ly + lh > y + hist_h:
                break
            bg = (50, 50, 58) if idx % 2 == 0 else (45, 45, 52)
            pygame.draw.rect(self.screen, bg, (PANEL_X, ly, PANEL_W, lh))
            self.screen.blit(self.f_tiny.render(f"{num}.", True, (120, 120, 130)),
                            (PANEL_X + 8, ly + 2))
            self.screen.blit(self.f_tiny.render(wm, True, (210, 210, 220)),
                            (PANEL_X + 35, ly + 2))
            if bm:
                self.screen.blit(self.f_tiny.render(bm, True, (170, 170, 180)),
                                (PANEL_X + 100, ly + 2))
        
        y += hist_h + 10
        
        buttons = [
            (self.btn_mode, f"Mode: {'PvAI' if self.mode == GameMode.PVA else 'PvP'}", True),
            (self.btn_diff, f"AI Level: {self.ai_difficulty}", self.mode == GameMode.PVA),
            (self.btn_undo, "Take Back (Ctrl+Z)", True),
            (self.btn_hint, "Hint", True),
            (self.btn_sound, f"Sound: {'ON' if self.sound_manager.enabled else 'OFF'}", True),
            (self.btn_new, "New Game", True),
        ]
        
        for btn, text, enabled in buttons:
            if not enabled:
                col = (60, 70, 80)
            else:
                col = BTN_HOVER if btn.collidepoint(mx, my) else BTN_NORMAL
            pygame.draw.rect(self.screen, col, btn, border_radius=8)
            txt_surf = self.f_small.render(text, True, (255, 255, 255))
            self.screen.blit(txt_surf, (btn.centerx - txt_surf.get_width() // 2,
                                        btn.centery - txt_surf.get_height() // 2))
        
        if self.mode == GameMode.PVA and self.ai_last_think_secs is not None:
            tt = self.f_tiny.render(
                f"AI thinking: {self.ai_last_think_secs:.2f}s ({self.ai_difficulty})",
                True, (140, 140, 150)
            )
            self.screen.blit(tt, (PANEL_X + (PANEL_W - tt.get_width()) // 2,
                                 self.btn_new.bottom + 8))
        
        with self._hint_lock:
            if self.hint_move and not self.hint_thinking and not g.game_over:
                files = 'abcdefgh'
                fr, fc, tr, tc = self.hint_move
                notation = f"{files[fc]}{8-fr} → {files[tc]}{8-tr}"
                ht2 = self.f_tiny.render(f"Best move: {notation}", True, HINT_COLOR)
                self.screen.blit(ht2, (PANEL_X + (PANEL_W - ht2.get_width()) // 2,
                                      self.btn_hint.top - 22))
                
                if self.hint_score:
                    cp = self.hint_score if g.turn == 'w' else -self.hint_score
                    sign = '+' if cp >= 0 else ''
                    sc_t = self.f_tiny.render(f"Evaluation: {sign}{cp / 100:.2f}", True, (150, 150, 160))
                    self.screen.blit(sc_t, (PANEL_X + (PANEL_W - sc_t.get_width()) // 2,
                                           self.btn_hint.top - 40))
    
    def draw_promo(self):
        _, _, color = self.game.promo_pend
        opts = ['Q', 'N', 'B', 'R']
        dw = SQUARE_SIZE * 4 + 30
        dh = SQUARE_SIZE + 50
        dx = BOARD_X + (BOARD_SIZE - dw) // 2
        dy = BOARD_Y + BOARD_SIZE // 2 - dh // 2
        mx, my = pygame.mouse.get_pos()
        
        pygame.draw.rect(self.screen, (20, 20, 25), (dx - 8, dy - 8, dw + 16, dh + 16), border_radius=12)
        pygame.draw.rect(self.screen, (45, 45, 55), (dx, dy, dw, dh), border_radius=10)
        
        tl = self.f_small.render("Promote pawn to:", True, (220, 220, 230))
        self.screen.blit(tl, (dx + (dw - tl.get_width()) // 2, dy + 10))
        
        self.promo_rects = {}
        for i, pt in enumerate(opts):
            r = pygame.Rect(dx + 15 + i * (SQUARE_SIZE + 8), dy + 40, SQUARE_SIZE, SQUARE_SIZE)
            self.promo_rects[pt] = r
            bg = (70, 70, 85) if r.collidepoint(mx, my) else (55, 55, 68)
            pygame.draw.rect(self.screen, bg, r, border_radius=8)
            pygame.draw.rect(self.screen, (100, 100, 120), r, 2, border_radius=8)
            self.blit_piece(color + pt, r.x + 5, r.y + 5)
    
    def draw_game_over(self):
        ov = pygame.Surface((BOARD_SIZE, BOARD_SIZE), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 180))
        self.screen.blit(ov, (BOARD_X, BOARD_Y))
        
        g = self.game
        if g.winner == 'draw':
            m1, m2, c1 = "Draw!", "Stalemate", (255, 220, 80)
        else:
            w = 'White' if g.winner == 'w' else 'Black'
            m1, m2, c1 = f"{w} Wins!", "Checkmate", GOLD
        
        cx = BOARD_X + BOARD_SIZE // 2
        cy = BOARD_Y + BOARD_SIZE // 2
        
        t1 = self.f_title.render(m1, True, c1)
        t2 = self.f_med.render(m2, True, (230, 230, 240))
        t3 = self.f_small.render("Click 'New Game' to play again", True, (180, 180, 190))
        
        self.screen.blit(t1, (cx - t1.get_width() // 2, cy - 70))
        self.screen.blit(t2, (cx - t2.get_width() // 2, cy))
        self.screen.blit(t3, (cx - t3.get_width() // 2, cy + 45))
    
    def handle_click(self, pos: Tuple[int, int]):
        g = self.game
        
        if self.btn_mode.collidepoint(pos):
            self.mode = GameMode.PVA if self.mode == GameMode.PVP else GameMode.PVP
            self.reset_game()
            return
        
        if self.btn_diff.collidepoint(pos):
            if self.mode == GameMode.PVA:
                self.cycle_ai_difficulty()
                self.cancel_ai_job()
            return
        
        if self.btn_undo.collidepoint(pos):
            self.take_back()
            return
        
        if self.btn_new.collidepoint(pos):
            self.reset_game()
            return
        
        if self.btn_hint.collidepoint(pos):
            self.request_hint()
            return
        
        if self.btn_sound.collidepoint(pos):
            self.sound_manager.toggle()
            return
        
        if g.game_over or self.animating or self.dragging:
            return
        
        if self.is_ai_turn():
            return
        
        if g.promo_pend:
            for pt, rect in self.promo_rects.items():
                if rect.collidepoint(pos):
                    g.promote(pt)
                    return
        
        sq = self.px_sq(*pos)
        if sq is None:
            return
        
        row, col = sq
        
        # Handle click-based movement (alternative to drag)
        if g.selected:
            sr, sc = g.selected
            if (row, col) in g.valid_moves:
                # Make the move
                moving = g.board[sr][sc]
                fr, fc, tr, tc = sr, sc, row, col
                
                captured = g.board[tr][tc]
                is_capture = captured is not None or (moving[1] == 'P' and g.ep_target == (tr, tc))
                
                def finish(piece=moving, r1=fr, c1=fc, r2=tr, c2=tc, cap=is_capture):
                    g.board[r1][c1] = piece
                    g.make_move(r1, c1, r2, c2)
                    self.animating = False
                    with self._hint_lock:
                        self.hint_move = None
                        self.hint_score = None
                    if cap:
                        self.sound_manager.play('capture')
                    else:
                        self.sound_manager.play('move')
                    if g.in_check:
                        self.sound_manager.play('check')
                    self.launch_anim(moving, fr, fc, tr, tc, finish)
                    g.board[fr][fc] = None
                
                # Start animation
                g.board[fr][fc] = None
            else:
                # Invalid move, just clear selection
                g.selected = None
                g.valid_moves = []
                self.sound_manager.play('invalid')
        else:
            # Select piece
            piece = g.board[row][col]
            if piece and g.get_color(piece) == g.turn:
                g.selected = (row, col)
                g.valid_moves = g.legal_moves(row, col)
                self.sound_manager.play('move')
    
    def handle_drag_drop(self, event):
        g = self.game
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            sq = self.px_sq(*event.pos)
            if sq and not g.game_over and not self.animating and not self.is_ai_turn():
                row, col = sq
                piece = g.board[row][col]
                if piece and g.get_color(piece) == g.turn:
                    self.dragging = True
                    self.drag_piece = piece
                    self.drag_start = (row, col)
                    self.drag_pos = event.pos
                    # Don't remove piece yet - we'll do that on successful drop
                    self.sound_manager.play('move')
        
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.dragging and self.drag_start:
                sq = self.px_sq(*event.pos)
                if sq:
                    fr, fc = self.drag_start
                    tr, tc = sq
                    
                    # Check if this is a legal move
                    if (tr, tc) in g.legal_moves(fr, fc):
                        moving = self.drag_piece
                        captured = g.board[tr][tc]
                        is_capture = captured is not None or \
                                    (moving and moving[1] == 'P' and g.ep_target == (tr, tc))
                        
                        def finish(piece=moving, r1=fr, c1=fc, r2=tr, c2=tc, cap=is_capture):
                            g.board[r1][c1] = piece
                            g.make_move(r1, c1, r2, c2)
                            self.animating = False
                            with self._hint_lock:
                                self.hint_move = None
                                self.hint_score = None
                            if cap:
                                self.sound_manager.play('capture')
                            else:
                                self.sound_manager.play('move')
                            if g.in_check:
                                self.sound_manager.play('check')
                            self.launch_anim(moving, fr, fc, tr, tc, finish)
                            g.board[fr][fc] = None
                        
                        # Remove piece and start animation
                        g.board[fr][fc] = None
                    else:
                        # Invalid move - piece stays where it was
                        self.sound_manager.play('invalid')
                
                # Reset drag state
                self.dragging = False
                self.drag_piece = None
                self.drag_start = None
                self.drag_pos = None
        
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                self.drag_pos = event.pos
    
    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                
                # Handle drag and drop
                self.handle_drag_drop(event)
                
                # Handle clicks for UI and selection
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    # Check if click was on UI buttons or board
                    sq = self.px_sq(*event.pos)
                    if sq is None:
                        # Click on UI - handle normally
                        self.handle_click(event.pos)
                
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_z and (event.mod & pygame.KMOD_CTRL):
                        self.take_back()
            
            if self.animating:
                self.anim_t += dt / ANIM_SECS
                if self.anim_t >= 1.0:
                    self.anim_t = 1.0
                    cb = self.anim_cb
                    self.animating = False
                    self.anim_cb = None
                    if cb:
                        cb()
            
            if not self.animating and not self.game.game_over and not self.game.promo_pend:
                if self.is_ai_turn():
                    with self._ai_lock:
                        ready = (self.ai_move is not None)
                        busy = self.ai_thinking
                    
                    if ready:
                        self.play_ai_move()
                    elif not busy:
                        self.request_ai_move()
            
            self.screen.fill((20, 20, 24))
            self.draw_board()
            
            if self.dragging:
                self.draw_drag_piece()
            elif self.animating:
                self.draw_anim_piece()
            
            self.draw_panel()
            
            if self.game.promo_pend:
                self.draw_promo()
            
            if self.game.game_over:
                self.draw_game_over()
            
            pygame.display.flip()


if __name__ == "__main__":
    ChessUI().run()