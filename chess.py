import pygame
import sys
import copy
import threading

# ── Pygame init ───────────────────────────────────────────────────────────────
pygame.init()

# ── Layout constants ──────────────────────────────────────────────────────────
WINDOW_WIDTH  = 920
WINDOW_HEIGHT = 720
BOARD_SIZE    = 640
SQUARE_SIZE   = BOARD_SIZE // 8
BOARD_X       = 30
BOARD_Y       = 40
PANEL_X       = BOARD_X + BOARD_SIZE + 20
PANEL_W       = WINDOW_WIDTH - PANEL_X - 10

# ── Colours ───────────────────────────────────────────────────────────────────
LIGHT_SQ      = (238, 238, 210)
DARK_SQ       = (118, 150,  86)
PANEL_BG      = ( 30,  30,  30)
BTN_NORMAL    = ( 70, 130, 180)
BTN_HOVER     = (100, 160, 210)
TEXT_DIM      = (150, 150, 150)
TEXT_BRIGHT   = (220, 220, 220)
GOLD          = (255, 215,   0)

# ── Unicode chess glyphs ──────────────────────────────────────────────────────
GLYPHS = {
    'wK': '♔', 'wQ': '♕', 'wR': '♖', 'wB': '♗', 'wN': '♘', 'wP': '♙',
    'bK': '♚', 'bQ': '♛', 'bR': '♜', 'bB': '♝', 'bN': '♞', 'bP': '♟',
}

# ── Starting position ─────────────────────────────────────────────────────────
START_BOARD = [
    ['bR','bN','bB','bQ','bK','bB','bN','bR'],
    ['bP','bP','bP','bP','bP','bP','bP','bP'],
    [None]*8, [None]*8, [None]*8, [None]*8,
    ['wP','wP','wP','wP','wP','wP','wP','wP'],
    ['wR','wN','wB','wQ','wK','wB','wN','wR'],
]

ANIM_SECS  = 0.18      # animation duration
FPS        = 60

# ─────────────────────────────────────────────────────────────────────────────
#  Chess engine
# ─────────────────────────────────────────────────────────────────────────────
class ChessGame:
    def __init__(self):
        self.reset()

    # ── helpers ───────────────────────────────────────────────────────────────
    def reset(self):
        self.board        = [row[:] for row in START_BOARD]
        self.turn         = 'w'
        self.selected     = None
        self.valid_moves  = []
        self.last_move    = None          # ((fr,fc),(tr,tc))
        self.ep_target    = None          # en-passant target square
        self.castle       = {
            'w': {'K': True, 'Q': True},
            'b': {'K': True, 'Q': True},
        }
        self.game_over    = False
        self.winner       = None          # 'w' | 'b' | 'draw'
        self.status       = "White's turn"
        self.history      = []            # move notation strings
        self.captured     = {'w': [], 'b': []}
        self.in_check     = False
        self.promo_pend   = None          # (row, col, color) promotion pending

    def color(self, piece):
        return piece[0] if piece else None

    def opp(self, c):
        return 'b' if c == 'w' else 'w'

    def copy_board(self, b):
        return [row[:] for row in b]

    def king_pos(self, board, c):
        for r in range(8):
            for col in range(8):
                if board[r][col] == c + 'K':
                    return (r, col)
        return None

    # ── pseudo-legal moves (no check-filter) ──────────────────────────────────
    def raw_moves(self, board, row, col, ep, castle):
        piece = board[row][col]
        if not piece:
            return []
        c, t = piece[0], piece[1]
        moves = []

        def inside(r, cc):
            return 0 <= r < 8 and 0 <= cc < 8

        if t == 'P':
            d = -1 if c == 'w' else 1
            sr = 6 if c == 'w' else 1
            nr = row + d
            if inside(nr, col) and not board[nr][col]:
                moves.append((nr, col))
                if row == sr and not board[nr + d][col]:
                    moves.append((nr + d, col))
            for dc in (-1, 1):
                nc = col + dc
                if inside(nr, nc):
                    tgt = board[nr][nc]
                    if tgt and self.color(tgt) != c:
                        moves.append((nr, nc))
                    if ep == (nr, nc):
                        moves.append((nr, nc))

        elif t == 'N':
            for dr, dc in ((-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)):
                r2, c2 = row+dr, col+dc
                if inside(r2, c2) and self.color(board[r2][c2]) != c:
                    moves.append((r2, c2))

        elif t in ('B','R','Q'):
            dirs = []
            if t in ('B','Q'): dirs += [(-1,-1),(-1,1),(1,-1),(1,1)]
            if t in ('R','Q'): dirs += [(-1,0),(1,0),(0,-1),(0,1)]
            for dr, dc in dirs:
                r2, c2 = row+dr, col+dc
                while inside(r2, c2):
                    if not board[r2][c2]:
                        moves.append((r2, c2))
                    elif self.color(board[r2][c2]) != c:
                        moves.append((r2, c2)); break
                    else:
                        break
                    r2 += dr; c2 += dc

        elif t == 'K':
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == dc == 0: continue
                    r2, c2 = row+dr, col+dc
                    if inside(r2, c2) and self.color(board[r2][c2]) != c:
                        moves.append((r2, c2))
            bk = 7 if c == 'w' else 0
            if row == bk and col == 4:
                # Kingside
                if castle[c]['K'] and not board[bk][5] and not board[bk][6]:
                    if not self.sq_attacked(board, bk, 4, c) and \
                       not self.sq_attacked(board, bk, 5, c):
                        moves.append((bk, 6))
                # Queenside
                if castle[c]['Q'] and not board[bk][3] and not board[bk][2] and not board[bk][1]:
                    if not self.sq_attacked(board, bk, 4, c) and \
                       not self.sq_attacked(board, bk, 3, c):
                        moves.append((bk, 2))
        return moves

    def sq_attacked(self, board, row, col, by_color):
        """True if (row,col) is attacked by any piece of the OPPONENT of by_color."""
        opp = self.opp(by_color)
        # Pass no-castle dict to raw_moves to break the recursion:
        # castling is never an attack, so we never need to evaluate it here.
        no_castle = {'w': {'K': False, 'Q': False}, 'b': {'K': False, 'Q': False}}
        for r in range(8):
            for cc in range(8):
                if self.color(board[r][cc]) == opp:
                    if (row, col) in self.raw_moves(board, r, cc, None, no_castle):
                        return True
        return False

    def in_check_state(self, board, c):
        kp = self.king_pos(board, c)
        return kp is None or self.sq_attacked(board, kp[0], kp[1], c)

    # ── apply a move to a board copy ──────────────────────────────────────────
    def apply_move(self, board, fr, fc, tr, tc, ep):
        piece = board[fr][fc]
        c, t  = piece[0], piece[1]
        board[tr][tc] = piece
        board[fr][fc] = None
        # en passant capture
        if t == 'P' and ep == (tr, tc):
            board[fr][tc] = None
        # castling – move the rook
        if t == 'K':
            bk = 7 if c == 'w' else 0
            if fc == 4 and tc == 6 and fr == bk:
                board[bk][5] = c + 'R'; board[bk][7] = None
            elif fc == 4 and tc == 2 and fr == bk:
                board[bk][3] = c + 'R'; board[bk][0] = None

    # ── legal moves (checks filtered) ────────────────────────────────────────
    def legal_moves(self, row, col):
        piece = self.board[row][col]
        if not piece: return []
        c = piece[0]
        result = []
        for (tr, tc) in self.raw_moves(self.board, row, col, self.ep_target, self.castle):
            nb = self.copy_board(self.board)
            self.apply_move(nb, row, col, tr, tc, self.ep_target)
            if not self.in_check_state(nb, c):
                result.append((tr, tc))
        return result

    # ── execute chosen move ───────────────────────────────────────────────────
    def make_move(self, fr, fc, tr, tc):
        piece = self.board[fr][fc]
        c, t  = piece[0], piece[1]
        opp   = self.opp(c)

        # track captures
        captured = self.board[tr][tc]
        if t == 'P' and self.ep_target == (tr, tc):
            captured = self.board[fr][tc]

        self.apply_move(self.board, fr, fc, tr, tc, self.ep_target)
        if t == 'P' and self.ep_target == (tr, tc):
            self.board[fr][tc] = None   # remove en-passant captured pawn
        if captured:
            self.captured[c].append(captured)

        # update castling rights
        if t == 'K':
            self.castle[c]['K'] = self.castle[c]['Q'] = False
        if t == 'R':
            bk = 7 if c == 'w' else 0
            if fr == bk and fc == 7: self.castle[c]['K'] = False
            if fr == bk and fc == 0: self.castle[c]['Q'] = False
        opp_rank = 0 if c == 'w' else 7
        if tr == opp_rank and tc == 7: self.castle[opp]['K'] = False
        if tr == opp_rank and tc == 0: self.castle[opp]['Q'] = False

        # en-passant target for next move
        self.ep_target = ((fr + tr)//2, fc) if t == 'P' and abs(tr-fr) == 2 else None

        # move notation
        files = 'abcdefgh'
        self.history.append(f"{files[fc]}{8-fr}-{files[tc]}{8-tr}")
        self.last_move = ((fr, fc), (tr, tc))

        # pawn promotion?
        if t == 'P' and (tr == 0 or tr == 7):
            self.promo_pend = (tr, tc, c)
        else:
            self.end_turn()

    def promote(self, piece_type):
        if self.promo_pend:
            r, c, color = self.promo_pend
            self.board[r][c] = color + piece_type
            self.promo_pend = None
            self.end_turn()

    def end_turn(self):
        self.turn    = self.opp(self.turn)
        self.selected = None
        self.valid_moves = []
        self.in_check = self.in_check_state(self.board, self.turn)

        any_legal = any(
            self.legal_moves(r, c)
            for r in range(8) for c in range(8)
            if self.color(self.board[r][c]) == self.turn
        )
        if not any_legal:
            self.game_over = True
            if self.in_check:
                self.winner = self.opp(self.turn)
                w = 'White' if self.winner == 'w' else 'Black'
                self.status = f"Checkmate! {w} wins!"
            else:
                self.winner = 'draw'
                self.status = "Stalemate! It's a draw!"
        else:
            who = 'White' if self.turn == 'w' else 'Black'
            self.status = f"{who} is in Check!" if self.in_check else f"{who}'s turn"


# ─────────────────────────────────────────────────────────────────────────────
#  Move Advisor  (minimax + alpha-beta, depth 3)
# ─────────────────────────────────────────────────────────────────────────────
class MoveAdvisor:
    PIECE_VAL = {'P': 100, 'N': 320, 'B': 330, 'R': 500, 'Q': 900, 'K': 20000}

    # Piece-square tables (white = rank 8 at row 0 visually, PST index 0 = rank 8)
    PST = {
        'P': [
            [ 0,  0,  0,  0,  0,  0,  0,  0],
            [50, 50, 50, 50, 50, 50, 50, 50],
            [10, 10, 20, 30, 30, 20, 10, 10],
            [ 5,  5, 10, 25, 25, 10,  5,  5],
            [ 0,  0,  0, 20, 20,  0,  0,  0],
            [ 5, -5,-10,  0,  0,-10, -5,  5],
            [ 5, 10, 10,-20,-20, 10, 10,  5],
            [ 0,  0,  0,  0,  0,  0,  0,  0],
        ],
        'N': [
            [-50,-40,-30,-30,-30,-30,-40,-50],
            [-40,-20,  0,  0,  0,  0,-20,-40],
            [-30,  0, 10, 15, 15, 10,  0,-30],
            [-30,  5, 15, 20, 20, 15,  5,-30],
            [-30,  0, 15, 20, 20, 15,  0,-30],
            [-30,  5, 10, 15, 15, 10,  5,-30],
            [-40,-20,  0,  5,  5,  0,-20,-40],
            [-50,-40,-30,-30,-30,-30,-40,-50],
        ],
        'B': [
            [-20,-10,-10,-10,-10,-10,-10,-20],
            [-10,  0,  0,  0,  0,  0,  0,-10],
            [-10,  0,  5, 10, 10,  5,  0,-10],
            [-10,  5,  5, 10, 10,  5,  5,-10],
            [-10,  0, 10, 10, 10, 10,  0,-10],
            [-10, 10, 10, 10, 10, 10, 10,-10],
            [-10,  5,  0,  0,  0,  0,  5,-10],
            [-20,-10,-10,-10,-10,-10,-10,-20],
        ],
        'R': [
            [ 0,  0,  0,  0,  0,  0,  0,  0],
            [ 5, 10, 10, 10, 10, 10, 10,  5],
            [-5,  0,  0,  0,  0,  0,  0, -5],
            [-5,  0,  0,  0,  0,  0,  0, -5],
            [-5,  0,  0,  0,  0,  0,  0, -5],
            [-5,  0,  0,  0,  0,  0,  0, -5],
            [-5,  0,  0,  0,  0,  0,  0, -5],
            [ 0,  0,  0,  5,  5,  0,  0,  0],
        ],
        'Q': [
            [-20,-10,-10, -5, -5,-10,-10,-20],
            [-10,  0,  0,  0,  0,  0,  0,-10],
            [-10,  0,  5,  5,  5,  5,  0,-10],
            [ -5,  0,  5,  5,  5,  5,  0, -5],
            [  0,  0,  5,  5,  5,  5,  0, -5],
            [-10,  5,  5,  5,  5,  5,  0,-10],
            [-10,  0,  5,  0,  0,  0,  0,-10],
            [-20,-10,-10, -5, -5,-10,-10,-20],
        ],
        'K': [
            [-30,-40,-40,-50,-50,-40,-40,-30],
            [-30,-40,-40,-50,-50,-40,-40,-30],
            [-30,-40,-40,-50,-50,-40,-40,-30],
            [-30,-40,-40,-50,-50,-40,-40,-30],
            [-20,-30,-30,-40,-40,-30,-30,-20],
            [-10,-20,-20,-20,-20,-20,-20,-10],
            [ 20, 20,  0,  0,  0,  0, 20, 20],
            [ 20, 30, 10,  0,  0, 10, 30, 20],
        ],
    }

    def evaluate(self, game):
        score = 0
        for r in range(8):
            for c in range(8):
                p = game.board[r][c]
                if not p:
                    continue
                col, pt = p[0], p[1]
                val = self.PIECE_VAL[pt]
                pst_r = (7 - r) if col == 'w' else r
                pst   = self.PST[pt][pst_r][c]
                score += (val + pst) if col == 'w' else -(val + pst)
        return score

    def _clone(self, game):
        g = object.__new__(ChessGame)
        g.board      = [row[:] for row in game.board]
        g.turn       = game.turn
        g.ep_target  = game.ep_target
        g.castle     = {'w': dict(game.castle['w']), 'b': dict(game.castle['b'])}
        g.game_over  = game.game_over
        g.winner     = game.winner
        g.in_check   = game.in_check
        g.selected   = None
        g.valid_moves = []
        g.last_move  = None
        g.status     = ''
        g.history    = []
        g.captured   = {'w': [], 'b': []}
        g.promo_pend = None
        return g

    def _apply(self, game, fr, fc, tr, tc):
        """Apply move and update minimal state for search."""
        game.apply_move(game.board, fr, fc, tr, tc, game.ep_target)
        piece = game.board[tr][tc]
        if not piece:
            return
        c, t = piece[0], piece[1]
        opp  = 'b' if c == 'w' else 'w'
        if t == 'K':
            game.castle[c]['K'] = game.castle[c]['Q'] = False
        if t == 'R':
            bk = 7 if c == 'w' else 0
            if fr == bk and fc == 7: game.castle[c]['K'] = False
            if fr == bk and fc == 0: game.castle[c]['Q'] = False
        orank = 0 if c == 'w' else 7
        if tr == orank and tc == 7: game.castle[opp]['K'] = False
        if tr == orank and tc == 0: game.castle[opp]['Q'] = False
        game.ep_target = ((fr+tr)//2, fc) if t == 'P' and abs(tr-fr) == 2 else None
        if t == 'P' and (tr == 0 or tr == 7):     # auto-promote to Q for search
            game.board[tr][tc] = c + 'Q'
        game.turn    = opp
        game.in_check = game.in_check_state(game.board, opp)
        any_legal = any(
            game.legal_moves(r, col)
            for r in range(8) for col in range(8)
            if game.color(game.board[r][col]) == opp
        )
        if not any_legal:
            game.game_over = True
            game.winner    = c if game.in_check else 'draw'

    def _all_moves(self, game):
        c = game.turn
        moves = []
        for r in range(8):
            for col in range(8):
                if game.color(game.board[r][col]) == c:
                    for (tr, tc) in game.legal_moves(r, col):
                        moves.append((r, col, tr, tc))
        # order: captures first (MVV)
        def _mscore(m):
            tgt = game.board[m[2]][m[3]]
            return -self.PIECE_VAL.get(tgt[1], 0) if tgt else 0
        moves.sort(key=_mscore)
        return moves

    def minimax(self, game, depth, alpha, beta, maxi):
        if depth == 0 or game.game_over:
            return self.evaluate(game), None
        moves = self._all_moves(game)
        if not moves:
            return (self.evaluate(game), None)
        best_move = moves[0]
        best_val  = -99999 if maxi else 99999
        for m in moves:
            child = self._clone(game)
            self._apply(child, *m)
            val, _ = self.minimax(child, depth - 1, alpha, beta, not maxi)
            if maxi:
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

    def best_move(self, game, depth=3):
        maxi  = (game.turn == 'w')
        score, move = self.minimax(game, depth, -99999, 99999, maxi)
        return move, score          # move = (fr, fc, tr, tc)


# ─────────────────────────────────────────────────────────────────────────────
#  UI / renderer
# ─────────────────────────────────────────────────────────────────────────────
class ChessUI:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Chess")
        self.clock  = pygame.time.Clock()
        self.game   = ChessGame()

        # fonts
        glyph_families = "segoeuisymbol,symbola,noto sans symbols,freesans"
        self.f_piece = pygame.font.SysFont(glyph_families, SQUARE_SIZE - 6)
        self.f_cap   = pygame.font.SysFont(glyph_families, 20)
        self.f_tiny  = pygame.font.SysFont("segoeui,arial", 17)
        self.f_small = pygame.font.SysFont("segoeui,arial", 19)
        self.f_med   = pygame.font.SysFont("segoeui,arial", 22, bold=True)
        self.f_big   = pygame.font.SysFont("segoeui,arial", 36, bold=True)
        self.f_title = pygame.font.SysFont("segoeui,arial", 50, bold=True)

        # reusable alpha surfaces
        self.hl_sq   = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        self.dot_sq  = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)

        # animation state
        self.animating = False
        self.anim_piece = None
        self.anim_fp = self.anim_tp = (0, 0)
        self.anim_t  = 0.0
        self.anim_cb = None

        # promotion UI rects
        self.promo_rects: dict = {}

        # buttons
        self.btn_new  = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 56, PANEL_W, 40)
        self.btn_hint = pygame.Rect(PANEL_X, WINDOW_HEIGHT - 104, PANEL_W, 40)

        # move advisor
        self.advisor       = MoveAdvisor()
        self.hint_move     = None    # (fr, fc, tr, tc) or None
        self.hint_score    = None    # centipawn score
        self.hint_thinking = False
        self._hint_lock    = threading.Lock()

        # request first hint
        self.request_hint()

    # ── move advisor ──────────────────────────────────────────────────────────
    def request_hint(self):
        """Launch background thread to compute the best move."""
        if self.game.game_over:
            return
        with self._hint_lock:
            self.hint_move     = None
            self.hint_score    = None
            self.hint_thinking = True
        # take a snapshot of the game state for the thread
        snap = self.advisor._clone(self.game)
        snap.board   = [r[:] for r in self.game.board]
        snap.turn    = self.game.turn
        snap.ep_target = self.game.ep_target
        snap.castle  = {'w': dict(self.game.castle['w']),
                        'b': dict(self.game.castle['b'])}
        snap.game_over = self.game.game_over
        snap.in_check  = self.game.in_check

        def _worker():
            move, score = self.advisor.best_move(snap, depth=5)
            with self._hint_lock:
                self.hint_move     = move
                self.hint_score    = score
                self.hint_thinking = False

        t = threading.Thread(target=_worker, daemon=True)
        t.start()

    # ── coordinate helpers ────────────────────────────────────────────────────
    def sq_px(self, row, col):
        return (BOARD_X + col * SQUARE_SIZE, BOARD_Y + row * SQUARE_SIZE)

    def px_sq(self, x, y):
        col = (x - BOARD_X) // SQUARE_SIZE
        row = (y - BOARD_Y) // SQUARE_SIZE
        return (row, col) if 0 <= row < 8 and 0 <= col < 8 else None

    # ── easing ────────────────────────────────────────────────────────────────
    @staticmethod
    def ease_out_cubic(t):
        return 1 - (1 - t) ** 3

    # ── animation launcher ────────────────────────────────────────────────────
    def launch_anim(self, piece, fr, fc, tr, tc, callback):
        self.animating  = True
        self.anim_piece = piece
        self.anim_fp    = self.sq_px(fr, fc)
        self.anim_tp    = self.sq_px(tr, tc)
        self.anim_t     = 0.0
        self.anim_cb    = callback

    # ── piece drawing ─────────────────────────────────────────────────────────
    def blit_piece(self, piece, px, py, alpha=255):
        glyph    = GLYPHS.get(piece, '?')
        pc_col   = (255, 255, 255) if piece[0] == 'w' else (12, 12, 12)
        out_col  = (35,  35,  35)  if piece[0] == 'w' else (200, 200, 200)

        # drop shadow
        sh = self.f_piece.render(glyph, True, (0, 0, 0))
        sh.set_alpha(55)
        self.screen.blit(sh, (px + 5, py + 5))

        # outline
        for dx, dy in ((-1,0),(1,0),(0,-1),(0,1)):
            s = self.f_piece.render(glyph, True, out_col)
            s.set_alpha(alpha)
            self.screen.blit(s, (px + 2 + dx, py + 2 + dy))

        # main glyph
        s = self.f_piece.render(glyph, True, pc_col)
        s.set_alpha(alpha)
        self.screen.blit(s, (px + 2, py + 2))

    # ── board drawing ─────────────────────────────────────────────────────────
    def draw_board(self):
        g = self.game

        # squares
        for r in range(8):
            for c in range(8):
                col = LIGHT_SQ if (r + c) % 2 == 0 else DARK_SQ
                pygame.draw.rect(self.screen, col,
                                 (BOARD_X + c*SQUARE_SIZE, BOARD_Y + r*SQUARE_SIZE,
                                  SQUARE_SIZE, SQUARE_SIZE))

        # hint highlight (cyan) – drawn before pieces
        with self._hint_lock:
            hint = self.hint_move
        if hint:
            fr, fc, tr, tc = hint
            for (r, c) in ((fr, fc), (tr, tc)):
                self.hl_sq.fill((0, 0, 0, 0))
                pygame.draw.rect(self.hl_sq, (0, 220, 220, 140),
                                 (0, 0, SQUARE_SIZE, SQUARE_SIZE))
                self.screen.blit(self.hl_sq, self.sq_px(r, c))
            # arrow line from centre of source to centre of dest
            fx = BOARD_X + fc * SQUARE_SIZE + SQUARE_SIZE // 2
            fy = BOARD_Y + fr * SQUARE_SIZE + SQUARE_SIZE // 2
            tx = BOARD_X + tc * SQUARE_SIZE + SQUARE_SIZE // 2
            ty = BOARD_Y + tr * SQUARE_SIZE + SQUARE_SIZE // 2
            pygame.draw.line(self.screen, (0, 200, 200), (fx, fy), (tx, ty), 4)

        # last-move highlight
        if g.last_move:
            for (r, c) in g.last_move:
                self.hl_sq.fill((0,0,0,0))
                pygame.draw.rect(self.hl_sq, (205, 210, 106, 155),
                                 (0, 0, SQUARE_SIZE, SQUARE_SIZE))
                self.screen.blit(self.hl_sq, self.sq_px(r, c))

        # selected-square highlight
        if g.selected:
            r, c = g.selected
            self.hl_sq.fill((0,0,0,0))
            pygame.draw.rect(self.hl_sq, (246, 246, 105, 175),
                             (0, 0, SQUARE_SIZE, SQUARE_SIZE))
            self.screen.blit(self.hl_sq, self.sq_px(r, c))

        # check highlight on king
        if g.in_check and not g.game_over:
            kp = g.king_pos(g.board, g.turn)
            if kp:
                self.hl_sq.fill((0,0,0,0))
                pygame.draw.rect(self.hl_sq, (220, 50, 50, 175),
                                 (0, 0, SQUARE_SIZE, SQUARE_SIZE))
                self.screen.blit(self.hl_sq, self.sq_px(*kp))

        # valid-move indicators
        for (tr, tc) in g.valid_moves:
            self.dot_sq.fill((0,0,0,0))
            tgt = g.board[tr][tc]
            if tgt and g.color(tgt) != g.turn:
                pygame.draw.circle(self.dot_sq, (0,0,0,90),
                                   (SQUARE_SIZE//2, SQUARE_SIZE//2),
                                   SQUARE_SIZE//2 - 3, 7)
            else:
                pygame.draw.circle(self.dot_sq, (0,0,0,75),
                                   (SQUARE_SIZE//2, SQUARE_SIZE//2),
                                   SQUARE_SIZE//7)
            self.screen.blit(self.dot_sq, self.sq_px(tr, tc))

        # coordinate labels
        files = 'abcdefgh'
        for i in range(8):
            fl = self.f_tiny.render(files[i], True, (100, 100, 100))
            self.screen.blit(fl, (BOARD_X + i*SQUARE_SIZE + 3,
                                  BOARD_Y + BOARD_SIZE + 3))
            rl = self.f_tiny.render(str(8 - i), True, (100, 100, 100))
            self.screen.blit(rl, (BOARD_X - 18, BOARD_Y + i*SQUARE_SIZE + 3))

        # pieces (skip animated square source)
        anim_skip = None
        if self.animating:
            # Find which square has the animated piece temporarily cleared
            anim_skip = "animating"   # we already cleared the source square

        for r in range(8):
            for c in range(8):
                piece = g.board[r][c]
                if piece:
                    self.blit_piece(piece, *self.sq_px(r, c))

    # ── animated piece overlay ────────────────────────────────────────────────
    def draw_anim_piece(self):
        if not self.animating or not self.anim_piece:
            return
        t  = self.ease_out_cubic(self.anim_t)
        fx, fy = self.anim_fp
        tx, ty = self.anim_tp
        cx, cy = int(fx + (tx-fx)*t), int(fy + (ty-fy)*t)
        self.blit_piece(self.anim_piece, cx, cy)

    # ── side panel ────────────────────────────────────────────────────────────
    def draw_panel(self):
        g  = self.game
        mx = pygame.mouse.get_pos()
        pygame.draw.rect(self.screen, PANEL_BG,
                         (PANEL_X - 6, 0, WINDOW_WIDTH - PANEL_X + 6, WINDOW_HEIGHT))
        pygame.draw.line(self.screen, (70, 70, 70),
                         (PANEL_X - 6, 0), (PANEL_X - 6, WINDOW_HEIGHT), 2)

        y = 12
        # title
        t = self.f_big.render("Chess", True, (220, 190, 100))
        self.screen.blit(t, (PANEL_X + (PANEL_W - t.get_width())//2, y)); y += 48

        # status
        sc = (255,100,100) if 'Check' in g.status and 'mate' not in g.status.lower() \
             else GOLD if ('wins' in g.status or 'draw' in g.status.lower()) \
             else (180, 220, 180)
        s = self.f_med.render(g.status, True, sc)
        self.screen.blit(s, (PANEL_X + (PANEL_W - s.get_width())//2, y)); y += 32

        # turn dot
        if not g.game_over:
            dot_col = (240,240,240) if g.turn == 'w' else (140,140,140)
            txt = "● White to move" if g.turn == 'w' else "● Black to move"
            tl = self.f_small.render(txt, True, dot_col)
            self.screen.blit(tl, (PANEL_X + 8, y))
        y += 28

        pygame.draw.line(self.screen, (65,65,65),
                         (PANEL_X, y), (WINDOW_WIDTH-8, y)); y += 8

        # captured pieces
        cl = self.f_small.render("Captured:", True, TEXT_DIM)
        self.screen.blit(cl, (PANEL_X + 5, y)); y += 22

        for color, label in (('w','White'), ('b','Black')):
            glyphs = ''.join(GLYPHS.get(p, '') for p in g.captured[color])
            lbl = self.f_small.render(f"{label}:", True, TEXT_BRIGHT)
            self.screen.blit(lbl, (PANEL_X + 5, y))
            if glyphs:
                gs = self.f_cap.render(glyphs, True, (190,190,190))
                self.screen.blit(gs, (PANEL_X + 62, y))
            y += 22
        y += 6

        pygame.draw.line(self.screen, (65,65,65),
                         (PANEL_X, y), (WINDOW_WIDTH-8, y)); y += 8

        # move history
        hl = self.f_small.render("Move History:", True, TEXT_DIM)
        self.screen.blit(hl, (PANEL_X + 5, y)); y += 20

        hist_h = WINDOW_HEIGHT - y - 158   # leave room for hint + new-game buttons
        pygame.draw.rect(self.screen, (22,22,22), (PANEL_X, y, PANEL_W, hist_h))

        moves = g.history
        pairs = [(i//2+1, moves[i], moves[i+1] if i+1<len(moves) else '')
                 for i in range(0, len(moves), 2)]
        lh = 20
        visible = hist_h // lh
        for idx, (num, wm, bm) in enumerate(pairs[max(0, len(pairs)-visible):]):
            ly = y + idx * lh
            if ly + lh > y + hist_h: break
            bg = (40,40,40) if idx%2==0 else (30,30,30)
            pygame.draw.rect(self.screen, bg, (PANEL_X, ly, PANEL_W, lh))
            self.screen.blit(self.f_tiny.render(f"{num}.", True, (100,100,100)),
                             (PANEL_X+4, ly+1))
            self.screen.blit(self.f_tiny.render(wm, True, (200,200,200)),
                             (PANEL_X+28, ly+1))
            if bm:
                self.screen.blit(self.f_tiny.render(bm, True, (170,170,170)),
                                 (PANEL_X+92, ly+1))
        y += hist_h + 6

        # ── hint button ──────────────────────────────────────────────────────
        with self._hint_lock:
            hint      = self.hint_move
            score     = self.hint_score
            thinking  = self.hint_thinking

        if not g.game_over:
            hc = (BTN_HOVER if self.btn_hint.collidepoint(mx) else BTN_NORMAL)
            if thinking:
                hc = (55, 55, 90)
            pygame.draw.rect(self.screen, hc, self.btn_hint, border_radius=8)
            ht = self.f_med.render(
                "Thinking…" if thinking else "💡 Hint", True, (255, 255, 255))
            self.screen.blit(ht, (self.btn_hint.centerx - ht.get_width()//2,
                                   self.btn_hint.centery - ht.get_height()//2))

            # hint text below button / above new-game
            if hint and not thinking:
                files = 'abcdefgh'
                fr, fc, tr, tc = hint
                notation = f"{files[fc]}{8-fr} → {files[tc]}{8-tr}"
                adv = 'White' if g.turn == 'w' else 'Black'
                ht2 = self.f_tiny.render(f"Best: {notation}", True, (0, 220, 220))
                self.screen.blit(ht2, (PANEL_X + (PANEL_W - ht2.get_width())//2,
                                        self.btn_hint.top - 20))
                # score bar
                cp = score if g.turn == 'w' else -score
                sign = '+' if cp >= 0 else ''
                sc_t = self.f_tiny.render(f"Eval: {sign}{cp/100:.2f}", True, (160, 160, 160))
                self.screen.blit(sc_t, (PANEL_X + (PANEL_W - sc_t.get_width())//2,
                                         self.btn_hint.top - 38))

        # ── new-game button ───────────────────────────────────────────────────
        bc = BTN_HOVER if self.btn_new.collidepoint(mx) else BTN_NORMAL
        pygame.draw.rect(self.screen, bc, self.btn_new, border_radius=8)
        bl = self.f_med.render("New Game", True, (255,255,255))
        self.screen.blit(bl, (self.btn_new.centerx - bl.get_width()//2,
                               self.btn_new.centery - bl.get_height()//2))

    # ── promotion dialog ──────────────────────────────────────────────────────
    def draw_promo(self):
        _, _, color = self.game.promo_pend
        opts = ['Q','R','B','N']
        dw = SQUARE_SIZE * 4 + 24
        dh = SQUARE_SIZE + 44
        dx = BOARD_X + (BOARD_SIZE - dw) // 2
        dy = BOARD_Y + BOARD_SIZE // 2 - dh // 2
        mx = pygame.mouse.get_pos()

        pygame.draw.rect(self.screen, (40,40,40),
                         (dx-6, dy-6, dw+12, dh+12), border_radius=12)
        pygame.draw.rect(self.screen, (235,225,195),
                         (dx, dy, dw, dh), border_radius=10)
        tl = self.f_small.render("Promote pawn to:", True, (50,50,50))
        self.screen.blit(tl, (dx + (dw - tl.get_width())//2, dy + 6))

        self.promo_rects = {}
        for i, pt in enumerate(opts):
            r = pygame.Rect(dx + 6 + i*(SQUARE_SIZE+6), dy+28, SQUARE_SIZE, SQUARE_SIZE)
            self.promo_rects[pt] = r
            bg = (195,185,155) if r.collidepoint(mx) else (215,205,175)
            pygame.draw.rect(self.screen, bg, r, border_radius=7)
            pygame.draw.rect(self.screen, (90,70,50), r, 2, border_radius=7)
            self.blit_piece(color+pt, r.x, r.y)

    # ── game-over overlay ─────────────────────────────────────────────────────
    def draw_game_over(self):
        ov = pygame.Surface((BOARD_SIZE, BOARD_SIZE), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 145))
        self.screen.blit(ov, (BOARD_X, BOARD_Y))

        g = self.game
        if g.winner == 'draw':
            m1, m2, c1 = "Draw!", "Stalemate", (255,220,50)
        else:
            w = 'White' if g.winner == 'w' else 'Black'
            m1, m2, c1 = f"{w} Wins!", "Checkmate", GOLD

        cx = BOARD_X + BOARD_SIZE // 2
        cy = BOARD_Y + BOARD_SIZE // 2
        t1 = self.f_title.render(m1, True, c1)
        t2 = self.f_med.render(m2, True, (225,225,225))
        t3 = self.f_small.render("Click 'New Game' to play again", True, (180,180,180))
        self.screen.blit(t1, (cx - t1.get_width()//2, cy - 65))
        self.screen.blit(t2, (cx - t2.get_width()//2, cy + 5))
        self.screen.blit(t3, (cx - t3.get_width()//2, cy + 45))

    # ── click handler ─────────────────────────────────────────────────────────
    def handle_click(self, pos):
        g = self.game

        # new-game button
        if self.btn_new.collidepoint(pos):
            self.game = ChessGame()
            self.animating = False
            with self._hint_lock:
                self.hint_move  = None
                self.hint_score = None
            self.request_hint()
            return

        # hint button
        if self.btn_hint.collidepoint(pos):
            self.request_hint()
            return

        if g.game_over or self.animating:
            return

        # promotion dialog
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

                def finish(piece=moving, r1=fr, c1=fc, r2=tr, c2=tc):
                    g.board[r1][c1] = piece   # restore before make_move reads it
                    g.make_move(r1, c1, r2, c2)
                    self.animating = False
                    with self._hint_lock:
                        self.hint_move  = None
                        self.hint_score = None
                    self.request_hint()

                self.launch_anim(moving, fr, fc, tr, tc, finish)
                g.board[fr][fc] = None   # hide source square during animation

            elif piece and g.color(piece) == g.turn:
                g.selected = (row, col)
                g.valid_moves = g.legal_moves(row, col)
            else:
                g.selected = None
                g.valid_moves = []
        else:
            if piece and g.color(piece) == g.turn:
                g.selected = (row, col)
                g.valid_moves = g.legal_moves(row, col)

    # ── main loop ─────────────────────────────────────────────────────────────
    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.handle_click(event.pos)

            # advance animation
            if self.animating:
                self.anim_t += dt / ANIM_SECS
                if self.anim_t >= 1.0:
                    self.anim_t = 1.0
                    cb = self.anim_cb
                    self.animating = False
                    self.anim_cb   = None
                    if cb:
                        cb()

            # render
            self.screen.fill((18, 18, 18))
            self.draw_board()
            if self.animating:
                self.draw_anim_piece()
            self.draw_panel()
            if self.game.promo_pend:
                self.draw_promo()
            if self.game.game_over:
                self.draw_game_over()

            pygame.display.flip()


if __name__ == "__main__":
    ChessUI().run()

