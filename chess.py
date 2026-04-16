import pygame
import sys
import copy
import threading
import time
import os
from typing import Optional, Tuple, List, Dict, Any

# ── Pygame init ───────────────────────────────────────────────────────────────
pygame.init()
pygame.mixer.init()

# ── Layout constants ──────────────────────────────────────────────────────────
WINDOW_WIDTH = 920
WINDOW_HEIGHT = 720
BOARD_SIZE = 640
SQUARE_SIZE = BOARD_SIZE // 8
BOARD_X = 30
BOARD_Y = 40
PANEL_X = BOARD_X + BOARD_SIZE + 20
PANEL_W = WINDOW_WIDTH - PANEL_X - 10

# ── Colours ───────────────────────────────────────────────────────────────────
LIGHT_SQ = (238, 238, 210)
DARK_SQ = (118, 150, 86)
PANEL_BG = (30, 30, 30)
BTN_NORMAL = (70, 130, 180)
BTN_HOVER = (100, 160, 210)
TEXT_DIM = (150, 150, 150)
TEXT_BRIGHT = (220, 220, 220)
GOLD = (255, 215, 0)
HINT_COLOR = (0, 220, 220)
LAST_MOVE_COLOR = (205, 210, 106)
SELECTED_COLOR = (246, 246, 105)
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

ANIM_SECS = 0.18
FPS = 60

# ── Sound file paths (optional) ───────────────────────────────────────────────
SOUND_FILES = {
    'move': 'move.wav',
    'capture': 'capture.wav',
    'check': 'check.wav',
    'invalid': 'invalid.wav',
}


# ─────────────────────────────────────────────────────────────────────────────
#  Sound Manager
# ─────────────────────────────────────────────────────────────────────────────
class SoundManager:
    def __init__(self):
        self.sounds = {}
        self.enabled = True
        self._load_sounds()
    
    def _load_sounds(self):
        """Load sound files if they exist."""
        for name, filepath in SOUND_FILES.items():
            try:
                if os.path.exists(filepath):
                    self.sounds[name] = pygame.mixer.Sound(filepath)
                    self.sounds[name].set_volume(0.3)
            except Exception:
                pass
    
    def play(self, sound_name: str):
        """Play a sound effect."""
        if not self.enabled:
            return
        if sound_name in self.sounds:
            try:
                self.sounds[sound_name].play()
            except Exception:
                pass
    
    def toggle(self):
        """Toggle sound on/off."""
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
        """Get pseudo-legal moves (no check filtering)."""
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
        """Check if square is attacked by opponent."""
        opponent = self.opp(by_color)
        no_castle = {'w': {'K': False, 'Q': False}, 'b': {'K': False, 'Q': False}}
        
        for r in range(8):
            for c in range(8):
                if self.get_color(board[r][c]) == opponent:
                    if (row, col) in self.raw_moves(board, r, c, None, no_castle):
                        return True
        return False
    
    def in_check_state(self, board: List[List[Optional[str]]], color: str) -> bool:
        """Check if king is in check."""
        kp = self.king_pos(board, color)
        return kp is None or self.sq_attacked(board, kp[0], kp[1], color)
    
    def apply_move(self, board: List[List[Optional[str]]], fr: int, fc: int,
                   tr: int, tc: int, ep: Optional[Tuple[int, int]]):
        """Apply a move to a board (for search)."""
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
        """Get all legal moves for a piece."""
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
        """Execute a move on the actual game board."""
        self.push_state()
        
        piece = self.board[fr][fc]
        color, ptype = piece[0], piece[1]
        opponent = self.opp(color)
        
        captured = self.board[tr][tc]
        ep_capture = None
        
        if ptype == 'P' and self.ep_target == (tr, tc):
            captured = self.board[fr][tc]
            ep_capture = captured
        
        self.apply_move(self.board, fr, fc, tr, tc, self.ep_target)
        
        if ptype == 'P' and self.ep_target == (tr, tc):
            self.board[fr][tc] = None
        
        if captured:
            self.captured[color].append(captured)
        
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
        self.history.append(f"{files[fc]}{8-fr}-{files[tc]}{8-tr}")
        self.last_move = ((fr, fc), (tr, tc))
        
        if ptype == 'P' and (tr == 0 or tr == 7):
            self.promo_pend = (tr, tc, color)
        else:
            self.end_turn()
    
    def promote(self, piece_type: str):
        """Complete pawn promotion."""
        if self.promo_pend:
            r, c, color = self.promo_pend
            self.board[r][c] = color + piece_type
            self.promo_pend = None
            self.end_turn()
    
    def end_turn(self):
        """End the current turn."""
        self.turn = self.opp(self.turn)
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
        else:
            who = 'White' if self.turn == 'w' else 'Black'
            self.status = f"{who} is in Check!" if self.in_check else f"{who}'s turn"


# ─────────────────────────────────────────────────────────────────────────────
#  Move Advisor (minimax + alpha-beta + quiescence search)
# ─────────────────────────────────────────────────────────────────────────────
class MoveAdvisor:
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
            [-40, -20, 0, 0, 0, 0, -20, -40],
            [-30, 0, 10, 15, 15, 10, 0, -30],
            [-30, 5, 15, 20, 20, 15, 5, -30],
            [-30, 0, 15, 20, 20, 15, 0, -30],
            [-30, 5, 10, 15, 15, 10, 5, -30],
            [-40, -20, 0, 5, 5, 0, -20, -40],
            [-50, -40, -30, -30, -30, -30, -40, -50],
        ],
        'B': [
            [-20, -10, -10, -10, -10, -10, -10, -20],
            [-10, 0, 0, 0, 0, 0, 0, -10],
            [-10, 0, 5, 10, 10, 5, 0, -10],
            [-10, 5, 5, 10, 10, 5, 5, -10],
            [-10, 0, 10, 10, 10, 10, 0, -10],
            [-10, 10, 10, 10, 10, 10, 10, -10],
            [-10, 5, 0, 0, 0, 0, 5, -10],
            [-20, -10, -10, -10, -10, -10, -10, -20],
        ],
        'R': [
            [0, 0, 0, 0, 0, 0, 0, 0],
            [5, 10, 10, 10, 10, 10, 10, 5],
            [-5, 0, 0, 0, 0, 0, 0, -5],
            [-5, 0, 0, 0, 0, 0, 0, -5],
            [-5, 0, 0, 0, 0, 0, 0, -5],
            [-5, 0, 0, 0, 0, 0, 0, -5],
            [-5, 0, 0, 0, 0, 0, 0, -5],
            [0, 0, 0, 5, 5, 0, 0, 0],
        ],
        'Q': [
            [-20, -10, -10, -5, -5, -10, -10, -20],
            [-10, 0, 0, 0, 0, 0, 0, -10],
            [-10, 0, 5, 5, 5, 5, 0, -10],
            [-5, 0, 5, 5, 5, 5, 0, -5],
            [0, 0, 5, 5, 5, 5, 0, -5],
            [-10, 5, 5, 5, 5, 5, 0, -10],
            [-10, 0, 5, 0, 0, 0, 0, -10],
            [-20, -10, -10, -5, -5, -10, -10, -20],
        ],
        'K': [
            [-30, -40, -40, -50, -50, -40, -40, -30],
            [-30, -40, -40, -50, -50, -40, -40, -30],
            [-30, -40, -40, -50, -50, -40, -40, -30],
            [-30, -40, -40, -50, -50, -40, -40, -30],
            [-20, -30, -30, -40, -40, -30, -30, -20],
            [-10, -20, -20, -20, -20, -20, -20, -10],
            [20, 20, 0, 0, 0, 0, 20, 20],
            [20, 30, 10, 0, 0, 10, 30, 20],
        ],
    }
    
    def __init__(self):
        self.transposition_table: Dict[int, Tuple[int, Optional[Tuple[int, int, int, int]]]] = {}
        self.nodes_searched = 0
    
    def evaluate(self, game: ChessGame) -> int:
        """Evaluate the board position."""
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
                score += (val + pst) if color == 'w' else -(val + pst)
        return score
    
    def _clone(self, game: ChessGame) -> ChessGame:
        """Create a lightweight clone of the game state."""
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
        return g
    
    def _get_move_data(self, game: ChessGame, fr: int, fc: int,
                       tr: int, tc: int) -> Dict[str, Any]:
        """Get move data for make/unmake."""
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
        """Make a move for AI search (in-place, no cloning)."""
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
        """Unmake a move for AI search."""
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
        game.turn = self.opp(game.turn)
        game.game_over = False
        game.winner = None
        game.in_check = False
    
    def _all_moves(self, game: ChessGame) -> List[Tuple[int, int, int, int]]:
        """Get all legal moves for current player."""
        color = game.turn
        moves = []
        for r in range(8):
            for c in range(8):
                if game.get_color(game.board[r][c]) == color:
                    for (tr, tc) in game.legal_moves(r, c):
                        moves.append((r, c, tr, tc))
        
        def _mscore(m: Tuple[int, int, int, int]) -> int:
            target = game.board[m[2]][m[3]]
            return -self.PIECE_VAL.get(target[1], 0) if target else 0
        
        moves.sort(key=_mscore)
        return moves
    
    def _quiescence(self, game: ChessGame, alpha: int, beta: int, maximizing: bool) -> int:
        """Quiescence search to avoid horizon effect."""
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
        """Minimax with alpha-beta pruning and quiescence search."""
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
    
    def best_move(self, game: ChessGame, depth: int = 3) -> Tuple[Optional[Tuple[int, int, int, int]], int]:
        """Find the best move for the current position."""
        self.nodes_searched = 0
        maximizing = (game.turn == 'w')
        score, move = self.minimax(game, depth, -99999, 99999, maximizing)
        return move, score


# ─────────────────────────────────────────────────────────────────────────────
#  UI / Renderer
# ─────────────────────────────────────────────────────────────────────────────
class ChessUI:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Chess - Improved")
        self.clock = pygame.time.Clock()
        self.game = ChessGame()
        self.sound_manager = SoundManager()
        
        glyph_families = "segoeuisymbol,symbola,noto sans symbols,freesans"
        self.f_piece = pygame.font.SysFont(glyph_families, SQUARE_SIZE - 6)
        self.f_cap = pygame.font.SysFont(glyph_families, 20)
        self.f_tiny = pygame.font.SysFont("segoeui,arial", 17)
        self.f_small = pygame.font.SysFont("segoeui,arial", 19)
        self.f_med = pygame.font.SysFont("segoeui,arial", 22, bold=True)
        self.f_big = pygame.font.SysFont("segoeui,arial", 36, bold=True)
        self.f_title = pygame.font.SysFont("segoeui,arial", 50, bold=True)
        
        self.hl_sq = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        self.dot_sq = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        
        self.animating = False
        self.anim_piece: Optional[str] = None
        self.anim_fp = self.anim_tp = (0, 0)
        self.anim_t = 0.0
        self.anim_cb = None
        
        self.promo_rects: Dict[str, pygame.Rect] = {}
        
        self.btn_mode = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 242, PANEL_W, 32)
        self.btn_side = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 204, PANEL_W, 32)
        self.btn_diff = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 166, PANEL_W, 32)
        self.btn_undo = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 128, PANEL_W, 32)
        self.btn_hint = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 90, PANEL_W, 32)
        self.btn_sound = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 280, PANEL_W, 32)
        self.btn_new = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 52, PANEL_W, 32)
        
        self.mode = 'pvp'
        self.ai_color = 'b'
        self.ai_difficulty = 'Medium'
        self.ai_depths = {'Easy': 2, 'Medium': 3, 'Hard': 4}
        self.ai_thinking = False
        self.ai_move: Optional[Tuple[int, int, int, int]] = None
        self.ai_last_think_secs: Optional[float] = None
        self._ai_lock = threading.Lock()
        self._ai_job_id = 0
        
        self.advisor = MoveAdvisor()
        self.hint_move: Optional[Tuple[int, int, int, int]] = None
        self.hint_score: Optional[int] = None
        self.hint_thinking = False
        self._hint_lock = threading.Lock()
        
        # Drag and drop state
        self.dragging = False
        self.drag_piece: Optional[str] = None
        self.drag_start: Optional[Tuple[int, int]] = None
        self.drag_pos: Optional[Tuple[int, int]] = None
    
    def is_ai_turn(self) -> bool:
        return (
            self.mode == 'pvai'
            and not self.game.game_over
            and not self.game.promo_pend
            and self.game.turn == self.ai_color
        )
    
    def ai_depth(self) -> int:
        return self.ai_depths[self.ai_difficulty]
    
    def cycle_ai_difficulty(self):
        order = ['Easy', 'Medium', 'Hard']
        i = order.index(self.ai_difficulty)
        self.ai_difficulty = order[(i + 1) % len(order)]
    
    def toggle_ai_color(self):
        self.ai_color = 'w' if self.ai_color == 'b' else 'b'
    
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
        with self._hint_lock:
            self.hint_move = None
            self.hint_score = None
            self.hint_thinking = False
        self.ai_last_think_secs = None
        self.cancel_ai_job()
    
    def request_hint(self):
        """Launch background thread to compute the best move."""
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
            
            def _worker(local_job_id=job_id):
                t0 = time.perf_counter()
                move, _ = self.advisor.best_move(snap, depth=depth)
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
        
        if self.mode == 'pvai' and self.game.turn == self.ai_color:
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
        pc_col = (255, 255, 255) if piece[0] == 'w' else (12, 12, 12)
        out_col = (35, 35, 35) if piece[0] == 'w' else (200, 200, 200)
        
        sh = self.f_piece.render(glyph, True, (0, 0, 0))
        sh.set_alpha(55)
        self.screen.blit(sh, (px + 5, py + 5))
        
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            s = self.f_piece.render(glyph, True, out_col)
            s.set_alpha(alpha)
            self.screen.blit(s, (px + 2 + dx, py + 2 + dy))
        
        s = self.f_piece.render(glyph, True, pc_col)
        s.set_alpha(alpha)
        self.screen.blit(s, (px + 2, py + 2))
    
    def draw_board(self):
        g = self.game
        
        for r in range(8):
            for c in range(8):
                col = LIGHT_SQ if (r + c) % 2 == 0 else DARK_SQ
                pygame.draw.rect(self.screen, col,
                                (BOARD_X + c * SQUARE_SIZE, BOARD_Y + r * SQUARE_SIZE,
                                 SQUARE_SIZE, SQUARE_SIZE))
        
        with self._hint_lock:
            hint = self.hint_move
            if hint:
                fr, fc, tr, tc = hint
                for (row, col) in ((fr, fc), (tr, tc)):
                    self.hl_sq.fill((0, 0, 0, 0))
                    pygame.draw.rect(self.hl_sq, HINT_COLOR + (140,),
                                    (0, 0, SQUARE_SIZE, SQUARE_SIZE))
                    self.screen.blit(self.hl_sq, self.sq_px(row, col))
                
                fx = BOARD_X + fc * SQUARE_SIZE + SQUARE_SIZE // 2
                fy = BOARD_Y + fr * SQUARE_SIZE + SQUARE_SIZE // 2
                tx = BOARD_X + tc * SQUARE_SIZE + SQUARE_SIZE // 2
                ty = BOARD_Y + tr * SQUARE_SIZE + SQUARE_SIZE // 2
                pygame.draw.line(self.screen, HINT_COLOR, (fx, fy), (tx, ty), 4)
        
        if g.last_move:
            for (r, c) in g.last_move:
                self.hl_sq.fill((0, 0, 0, 0))
                pygame.draw.rect(self.hl_sq, LAST_MOVE_COLOR + (155,),
                                (0, 0, SQUARE_SIZE, SQUARE_SIZE))
                self.screen.blit(self.hl_sq, self.sq_px(r, c))
        
        if g.selected:
            r, c = g.selected
            self.hl_sq.fill((0, 0, 0, 0))
            pygame.draw.rect(self.hl_sq, SELECTED_COLOR + (175,),
                            (0, 0, SQUARE_SIZE, SQUARE_SIZE))
            self.screen.blit(self.hl_sq, self.sq_px(r, c))
        
        if g.in_check and not g.game_over:
            kp = g.king_pos(g.board, g.turn)
            if kp:
                self.hl_sq.fill((0, 0, 0, 0))
                pygame.draw.rect(self.hl_sq, CHECK_COLOR + (175,),
                                (0, 0, SQUARE_SIZE, SQUARE_SIZE))
                self.screen.blit(self.hl_sq, self.sq_px(*kp))
        
        for (tr, tc) in g.valid_moves:
            self.dot_sq.fill((0, 0, 0, 0))
            target = g.board[tr][tc]
            if target and g.get_color(target) != g.turn:
                pygame.draw.circle(self.dot_sq, (0, 0, 0, 90),
                                  (SQUARE_SIZE // 2, SQUARE_SIZE // 2),
                                  SQUARE_SIZE // 2 - 3, 7)
            else:
                pygame.draw.circle(self.dot_sq, (0, 0, 0, 75),
                                  (SQUARE_SIZE // 2, SQUARE_SIZE // 2),
                                  SQUARE_SIZE // 7)
            self.screen.blit(self.dot_sq, self.sq_px(tr, tc))
        
        files = 'abcdefgh'
        for i in range(8):
            fl = self.f_tiny.render(files[i], True, (100, 100, 100))
            self.screen.blit(fl, (BOARD_X + i * SQUARE_SIZE + 3,
                                 BOARD_Y + BOARD_SIZE + 3))
            rl = self.f_tiny.render(str(8 - i), True, (100, 100, 100))
            self.screen.blit(rl, (BOARD_X - 18, BOARD_Y + i * SQUARE_SIZE + 3))
        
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
        mx = pygame.mouse.get_pos()
        
        pygame.draw.rect(self.screen, PANEL_BG,
                        (PANEL_X - 6, 0, WINDOW_WIDTH - PANEL_X + 6, WINDOW_HEIGHT))
        pygame.draw.line(self.screen, (70, 70, 70),
                        (PANEL_X - 6, 0), (PANEL_X - 6, WINDOW_HEIGHT), 2)
        
        y = 12
        
        t = self.f_big.render("Chess", True, (220, 190, 100))
        self.screen.blit(t, (PANEL_X + (PANEL_W - t.get_width()) // 2, y))
        y += 48
        
        sc = (255, 100, 100) if 'Check' in g.status and 'mate' not in g.status.lower() \
            else GOLD if ('wins' in g.status or 'draw' in g.status.lower()) \
            else (180, 220, 180)
        s = self.f_med.render(g.status, True, sc)
        self.screen.blit(s, (PANEL_X + (PANEL_W - s.get_width()) // 2, y))
        y += 32
        
        if not g.game_over:
            dot_col = (240, 240, 240) if g.turn == 'w' else (140, 140, 140)
            txt = "● White to move" if g.turn == 'w' else "● Black to move"
            tl = self.f_small.render(txt, True, dot_col)
            self.screen.blit(tl, (PANEL_X + 8, y))
            y += 28
        
        pygame.draw.line(self.screen, (65, 65, 65),
                        (PANEL_X, y), (WINDOW_WIDTH - 8, y))
        y += 8
        
        cl = self.f_small.render("Captured:", True, TEXT_DIM)
        self.screen.blit(cl, (PANEL_X + 5, y))
        y += 22
        
        for color, label in (('w', 'White'), ('b', 'Black')):
            glyphs = ''.join(GLYPHS.get(p, '') for p in g.captured[color])
            lbl = self.f_small.render(f"{label}:", True, TEXT_BRIGHT)
            self.screen.blit(lbl, (PANEL_X + 5, y))
            if glyphs:
                gs = self.f_cap.render(glyphs, True, (190, 190, 190))
                self.screen.blit(gs, (PANEL_X + 62, y))
            y += 22
        
        y += 6
        pygame.draw.line(self.screen, (65, 65, 65),
                        (PANEL_X, y), (WINDOW_WIDTH - 8, y))
        y += 8
        
        hl = self.f_small.render("Move History:", True, TEXT_DIM)
        self.screen.blit(hl, (PANEL_X + 5, y))
        y += 20
        
        hist_h = WINDOW_HEIGHT - y - 284
        pygame.draw.rect(self.screen, (22, 22, 22), (PANEL_X, y, PANEL_W, hist_h))
        
        moves = g.history
        pairs = [(i // 2 + 1, moves[i], moves[i + 1] if i + 1 < len(moves) else '')
                for i in range(0, len(moves), 2)]
        lh = 20
        visible = hist_h // lh
        
        for idx, (num, wm, bm) in enumerate(pairs[max(0, len(pairs) - visible):]):
            ly = y + idx * lh
            if ly + lh > y + hist_h:
                break
            bg = (40, 40, 40) if idx % 2 == 0 else (30, 30, 30)
            pygame.draw.rect(self.screen, bg, (PANEL_X, ly, PANEL_W, lh))
            self.screen.blit(self.f_tiny.render(f"{num}.", True, (100, 100, 100)),
                            (PANEL_X + 4, ly + 1))
            self.screen.blit(self.f_tiny.render(wm, True, (200, 200, 200)),
                            (PANEL_X + 28, ly + 1))
            if bm:
                self.screen.blit(self.f_tiny.render(bm, True, (170, 170, 170)),
                                (PANEL_X + 92, ly + 1))
        
        y += hist_h + 6
        
        sound_label = "Sound: ON" if self.sound_manager.enabled else "Sound: OFF"
        sc = BTN_HOVER if self.btn_sound.collidepoint(mx) else BTN_NORMAL
        pygame.draw.rect(self.screen, sc, self.btn_sound, border_radius=8)
        st = self.f_small.render(sound_label, True, (255, 255, 255))
        self.screen.blit(st, (self.btn_sound.centerx - st.get_width() // 2,
                             self.btn_sound.centery - st.get_height() // 2))
        
        mode_label = "Mode: PvP (2 Players)" if self.mode == 'pvp' else "Mode: PvAI"
        mc = BTN_HOVER if self.btn_mode.collidepoint(mx) else BTN_NORMAL
        pygame.draw.rect(self.screen, mc, self.btn_mode, border_radius=8)
        mt = self.f_small.render(mode_label, True, (255, 255, 255))
        self.screen.blit(mt, (self.btn_mode.centerx - mt.get_width() // 2,
                             self.btn_mode.centery - mt.get_height() // 2))
        
        side_txt = "AI Side: White" if self.ai_color == 'w' else "AI Side: Black"
        if self.mode == 'pvp':
            side_txt = "AI Side: N/A in PvP"
        sc = BTN_HOVER if self.btn_side.collidepoint(mx) else BTN_NORMAL
        if self.mode == 'pvp':
            sc = (75, 95, 115)
        pygame.draw.rect(self.screen, sc, self.btn_side, border_radius=8)
        st = self.f_small.render(side_txt, True, (255, 255, 255))
        self.screen.blit(st, (self.btn_side.centerx - st.get_width() // 2,
                             self.btn_side.centery - st.get_height() // 2))
        
        dc = BTN_HOVER if self.btn_diff.collidepoint(mx) else BTN_NORMAL
        pygame.draw.rect(self.screen, dc, self.btn_diff, border_radius=8)
        dt = self.f_small.render(f"AI Level: {self.ai_difficulty}", True, (255, 255, 255))
        self.screen.blit(dt, (self.btn_diff.centerx - dt.get_width() // 2,
                             self.btn_diff.centery - dt.get_height() // 2))
        
        uc = BTN_HOVER if self.btn_undo.collidepoint(mx) else BTN_NORMAL
        pygame.draw.rect(self.screen, uc, self.btn_undo, border_radius=8)
        ut = self.f_small.render("Take Back (Ctrl+Z)", True, (255, 255, 255))
        self.screen.blit(ut, (self.btn_undo.centerx - ut.get_width() // 2,
                             self.btn_undo.centery - ut.get_height() // 2))
        
        with self._hint_lock:
            hint = self.hint_move
            score = self.hint_score
            thinking = self.hint_thinking
        
        if not g.game_over:
            hc = (BTN_HOVER if self.btn_hint.collidepoint(mx) else BTN_NORMAL)
            if thinking:
                hc = (55, 55, 90)
            pygame.draw.rect(self.screen, hc, self.btn_hint, border_radius=8)
            ht = self.f_med.render(
                "Thinking..." if thinking else "Hint", True, (255, 255, 255))
            self.screen.blit(ht, (self.btn_hint.centerx - ht.get_width() // 2,
                                 self.btn_hint.centery - ht.get_height() // 2))
            
            if hint and not thinking:
                files = 'abcdefgh'
                fr, fc, tr, tc = hint
                notation = f"{files[fc]}{8-fr} → {files[tc]}{8-tr}"
                ht2 = self.f_tiny.render(f"Best: {notation}", True, HINT_COLOR)
                self.screen.blit(ht2, (PANEL_X + (PANEL_W - ht2.get_width()) // 2,
                                      self.btn_hint.top - 18))
                
                cp = score if g.turn == 'w' else -score
                sign = '+' if cp >= 0 else ''
                sc_t = self.f_tiny.render(f"Eval: {sign}{cp / 100:.2f}", True, (160, 160, 160))
                self.screen.blit(sc_t, (PANEL_X + (PANEL_W - sc_t.get_width()) // 2,
                                       self.btn_hint.top - 34))
        
        if self.mode == 'pvai' and self.ai_last_think_secs is not None:
            tt = self.f_tiny.render(
                f"Last AI think: {self.ai_last_think_secs:.2f}s ({self.ai_difficulty})",
                True, (170, 170, 170),
            )
            self.screen.blit(tt, (PANEL_X + (PANEL_W - tt.get_width()) // 2,
                                 self.btn_new.top - 18))
        
        bc = BTN_HOVER if self.btn_new.collidepoint(mx) else BTN_NORMAL
        pygame.draw.rect(self.screen, bc, self.btn_new, border_radius=8)
        bl = self.f_med.render("New Game", True, (255, 255, 255))
        self.screen.blit(bl, (self.btn_new.centerx - bl.get_width() // 2,
                             self.btn_new.centery - bl.get_height() // 2))
    
    def draw_promo(self):
        _, _, color = self.game.promo_pend
        opts = ['Q', 'R', 'B', 'N']
        dw = SQUARE_SIZE * 4 + 24
        dh = SQUARE_SIZE + 44
        dx = BOARD_X + (BOARD_SIZE - dw) // 2
        dy = BOARD_Y + BOARD_SIZE // 2 - dh // 2
        mx = pygame.mouse.get_pos()
        
        pygame.draw.rect(self.screen, (40, 40, 40),
                        (dx - 6, dy - 6, dw + 12, dh + 12), border_radius=12)
        pygame.draw.rect(self.screen, (235, 225, 195),
                        (dx, dy, dw, dh), border_radius=10)
        
        tl = self.f_small.render("Promote pawn to:", True, (50, 50, 50))
        self.screen.blit(tl, (dx + (dw - tl.get_width()) // 2, dy + 6))
        
        self.promo_rects = {}
        for i, pt in enumerate(opts):
            r = pygame.Rect(dx + 6 + i * (SQUARE_SIZE + 6), dy + 28, SQUARE_SIZE, SQUARE_SIZE)
            self.promo_rects[pt] = r
            bg = (195, 185, 155) if r.collidepoint(mx) else (215, 205, 175)
            pygame.draw.rect(self.screen, bg, r, border_radius=7)
            pygame.draw.rect(self.screen, (90, 70, 50), r, 2, border_radius=7)
            self.blit_piece(color + pt, r.x, r.y)
    
    def draw_game_over(self):
        ov = pygame.Surface((BOARD_SIZE, BOARD_SIZE), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 145))
        self.screen.blit(ov, (BOARD_X, BOARD_Y))
        
        g = self.game
        if g.winner == 'draw':
            m1, m2, c1 = "Draw!", "Stalemate", (255, 220, 50)
        else:
            w = 'White' if g.winner == 'w' else 'Black'
            m1, m2, c1 = f"{w} Wins!", "Checkmate", GOLD
        
        cx = BOARD_X + BOARD_SIZE // 2
        cy = BOARD_Y + BOARD_SIZE // 2
        
        t1 = self.f_title.render(m1, True, c1)
        t2 = self.f_med.render(m2, True, (225, 225, 225))
        t3 = self.f_small.render("Click 'New Game' to play again", True, (180, 180, 180))
        
        self.screen.blit(t1, (cx - t1.get_width() // 2, cy - 65))
        self.screen.blit(t2, (cx - t2.get_width() // 2, cy + 5))
        self.screen.blit(t3, (cx - t3.get_width() // 2, cy + 45))
    
    def handle_click(self, pos: Tuple[int, int]):
        g = self.game
        
        if self.btn_sound.collidepoint(pos):
            self.sound_manager.toggle()
            return
        
        if self.btn_mode.collidepoint(pos):
            self.mode = 'pvai' if self.mode == 'pvp' else 'pvp'
            self.reset_game()
            return
        
        if self.btn_side.collidepoint(pos):
            if self.mode == 'pvai':
                self.toggle_ai_color()
                self.reset_game()
            return
        
        if self.btn_diff.collidepoint(pos):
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
        """Handle drag and drop."""
        if self.dragging and self.drag_piece:
            self.drag_pos = pos
    
    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    sq = self.px_sq(*event.pos)
                    g = self.game
                    
                    if sq and not g.game_over and not self.animating and not self.is_ai_turn():
                        row, col = sq
                        piece = g.board[row][col]
                        if piece and g.get_color(piece) == g.turn:
                            self.dragging = True
                            self.drag_piece = piece
                            self.drag_start = (row, col)
                            self.drag_pos = event.pos
                            g.board[row][col] = None
                            self.sound_manager.play('move')
                    else:
                        self.handle_click(event.pos)
                
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    if self.dragging:
                        g = self.game
                        sq = self.px_sq(*event.pos)
                        
                        if sq and self.drag_start:
                            fr, fc = self.drag_start
                            tr, tc = sq
                            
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
                                
                                g.board[fr][fc] = None
                            else:
                                g.board[fr][fc] = self.drag_piece
                                self.sound_manager.play('invalid')
                        
                        self.dragging = False
                        self.drag_piece = None
                        self.drag_start = None
                        self.drag_pos = None
                
                elif event.type == pygame.MOUSEMOTION:
                    self.handle_mouse_motion(event.pos)
                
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
            
            self.screen.fill((18, 18, 18))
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