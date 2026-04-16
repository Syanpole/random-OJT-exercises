"""
Web Chess Server - Standalone HTTP Server (no external dependencies)
Serves the chess board and handles AI moves using Stockfish or internal engine
"""
import json
import os
import subprocess
import platform
import glob
import shutil
from typing import Dict, List, Tuple, Optional
import threading
import time
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import mimetypes

# ─────────────────────────────────────────────────────────────────────────────
#  Chess Game Engine
# ─────────────────────────────────────────────────────────────────────────────

class SimpleChessEngine:
    """Basic chess engine for movegen and evaluation"""
    
    PIECE_VALUES = {'P': 1, 'N': 3, 'B': 3, 'R': 5, 'Q': 9, 'K': 0}
    
    @staticmethod
    def is_valid_move(board: List[List[str]], from_sq: str, to_sq: str, color: str) -> bool:
        """Check if move is valid (basic validation)"""
        # This is simplified - the frontend does most validation with chess.js
        fr, fc = ord(from_sq[0]) - ord('a'), int(from_sq[1]) - 1
        tr, tc = ord(to_sq[0]) - ord('a'), int(to_sq[1]) - 1
        
        piece = board[7-fr][fc]
        if not piece or piece[0] != color:
            return False
        return True
    
    @staticmethod
    def evaluate_position(board: List[List[str]]) -> int:
        """Simple material count evaluation"""
        score = 0
        for row in board:
            for piece in row:
                if piece:
                    color = piece[0]
                    piece_type = piece[1]
                    value = SimpleChessEngine.PIECE_VALUES.get(piece_type, 0)
                    score += value if color == 'w' else -value
        return score


class StockfishEngine:
    """Interface to Stockfish chess engine"""
    
    def __init__(self, stockfish_path: str = None):
        self.stockfish_path = stockfish_path or self._find_stockfish()
        self.process = None
        self.elo = 1600
        
    def _find_stockfish(self) -> Optional[str]:
        """Try to find Stockfish executable"""
        possible_paths: List[str] = []

        # 1) Respect explicit env var first.
        env_path = os.environ.get('STOCKFISH_PATH')
        if env_path:
            possible_paths.append(env_path)

        # 2) Check PATH.
        which_path = shutil.which('stockfish')
        if which_path:
            possible_paths.append(which_path)
        
        if platform.system() == 'Windows':
            possible_paths.extend([
                r'C:\Program Files\Stockfish\stockfish.exe',
                r'C:\Program Files (x86)\Stockfish\stockfish.exe',
                os.path.join(os.path.dirname(__file__), '../Stockfish-master/src/stockfish.exe'),
            ])

            # Project-local Windows binaries (e.g., stockfish-windows-x86-64-avx2.exe)
            project_root = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
            possible_paths.extend(glob.glob(os.path.join(project_root, 'Stockfish-master', 'stockfish*.exe')))
        else:
            possible_paths.extend([
                '/usr/bin/stockfish',
                '/usr/local/bin/stockfish',
                os.path.join(os.path.dirname(__file__), '../Stockfish-master/src/stockfish'),
            ])
        
        for path in possible_paths:
            if os.path.isfile(path):
                return path
        return None
    
    def is_available(self) -> bool:
        return bool(self.stockfish_path and os.path.isfile(self.stockfish_path))
    
    def get_best_move(self, fen: str, depth: int = 15) -> Optional[str]:
        """Get best move from Stockfish using UCI protocol"""
        if not self.is_available():
            return None
        
        try:
            process = subprocess.Popen(
                [self.stockfish_path],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            # Send UCI commands
            process.stdin.write("uci\n")
            process.stdin.flush()
            while True:
                line = process.stdout.readline()
                if "uciok" in line:
                    break
            
            # Set position and calculate
            process.stdin.write(f"setoption name Skill Level value {self.elo // 100}\n")
            process.stdin.write(f"position fen {fen}\n")
            process.stdin.write(f"go depth {depth}\n")
            process.stdin.flush()
            
            best_move = None
            while True:
                line = process.stdout.readline()
                if line.startswith("bestmove"):
                    best_move = line.split()[1]
                    break
            
            process.terminate()
            return best_move
        
        except Exception as e:
            print(f"Stockfish error: {e}")
            return None

    def get_analysis(self, fen: str, depth: int = 12) -> Dict[str, Optional[int]]:
        """Return best move + evaluation (cp or mate) for a position."""
        result: Dict[str, Optional[int]] = {
            'best_move': None,
            'score_cp': None,
            'score_mate': None,
            'depth': depth,
        }

        if not self.is_available():
            return result

        process = None
        try:
            process = subprocess.Popen(
                [self.stockfish_path],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )

            process.stdin.write("uci\n")
            process.stdin.write("isready\n")
            process.stdin.flush()

            while True:
                line = process.stdout.readline().strip()
                if line == "readyok":
                    break

            process.stdin.write(f"position fen {fen}\n")
            process.stdin.write(f"go depth {depth}\n")
            process.stdin.flush()

            while True:
                line = process.stdout.readline().strip()
                if not line:
                    continue

                if line.startswith("info "):
                    parts = line.split()
                    if "score" in parts:
                        i = parts.index("score")
                        if i + 2 < len(parts):
                            kind = parts[i + 1]
                            value = parts[i + 2]
                            if kind == "cp":
                                try:
                                    result['score_cp'] = int(value)
                                    result['score_mate'] = None
                                except ValueError:
                                    pass
                            elif kind == "mate":
                                try:
                                    result['score_mate'] = int(value)
                                    result['score_cp'] = None
                                except ValueError:
                                    pass

                if line.startswith("bestmove"):
                    toks = line.split()
                    if len(toks) >= 2:
                        result['best_move'] = toks[1]
                    break

            return result
        except Exception as e:
            print(f"Stockfish analysis error: {e}")
            return result
        finally:
            if process is not None:
                try:
                    process.terminate()
                except Exception:
                    pass


# Global engine instances
simple_engine = SimpleChessEngine()
stockfish_engine = StockfishEngine()

# Game state
game_state = {
    'fen': 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
    'game_over': False,
    'winner': None,
    'ai_enabled': False,
    'ai_color': 'b',
    'ai_thinking': False,
    'analysis_enabled': False,
}


# ─────────────────────────────────────────────────────────────────────────────
#  Flask Routes
# ─────────────────────────────────────────────────────────────────────────────

class ChessHandler(SimpleHTTPRequestHandler):
    """HTTP Request Handler for chess game"""
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        query = parse_qs(parsed_path.query)
        
        # API routes
        if path == '/api/game':
            self.send_json({
                'fen': game_state['fen'],
                'game_over': game_state['game_over'],
                'winner': game_state['winner'],
                'ai_enabled': game_state['ai_enabled'],
                'ai_color': game_state['ai_color'],
                'ai_thinking': game_state['ai_thinking'],
                'analysis_enabled': game_state['analysis_enabled'],
                'stockfish_available': stockfish_engine.is_available(),
            })
        elif path == '/api/analysis':
            fen = query.get('fen', [game_state['fen']])[0]
            depth_raw = query.get('depth', ['12'])[0]
            try:
                depth = max(6, min(20, int(depth_raw)))
            except ValueError:
                depth = 12

            analysis = stockfish_engine.get_analysis(fen, depth=depth)
            self.send_json({
                'stockfish_available': stockfish_engine.is_available(),
                **analysis,
            })
        elif path == '/api/game/ai-move':
            ai_move = game_state.pop('ai_move', None)
            self.send_json({
                'move': ai_move,
                'thinking': game_state['ai_thinking'],
            })
        elif path == '/api/info':
            self.send_json({
                'stockfish_available': stockfish_engine.is_available(),
                'stockfish_path': stockfish_engine.stockfish_path,
            })
        elif path == '/':
            # Serve index.html
            self.send_file('templates/index.html', 'text/html')
        elif path.startswith('/static/'):
            # Serve static files
            file_path = path[1:]  # Remove leading /
            if os.path.isfile(file_path):
                mime_type = mimetypes.guess_type(file_path)[0] or 'application/octet-stream'
                self.send_file(file_path, mime_type)
            else:
                self.send_error(404)
        elif path.startswith('/assets/'):
            # Serve assets (images, etc) from parent directory
            # Construct path relative to the parent of web_chess
            asset_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', path[1:])
            asset_path = os.path.normpath(asset_path)
            if os.path.isfile(asset_path):
                mime_type = mimetypes.guess_type(asset_path)[0] or 'application/octet-stream'
                self.send_file(asset_path, mime_type)
            else:
                self.send_error(404)
        else:
            self.send_error(404)
    
    def do_POST(self):
        """Handle POST requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        # Read request body
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')
        
        try:
            data = json.loads(body) if body else {}
        except json.JSONDecodeError:
            data = {}
        
        if path == '/api/game/reset':
            global game_state
            game_state = {
                'fen': 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
                'game_over': False,
                'winner': None,
                'ai_enabled': game_state.get('ai_enabled', False),
                'ai_color': game_state.get('ai_color', 'b'),
                'ai_thinking': False,
                'analysis_enabled': game_state.get('analysis_enabled', False),
            }
            self.send_json({'success': True})
        elif path == '/api/game/move':
            new_fen = data.get('fen')
            if new_fen:
                game_state['fen'] = new_fen
                if game_state['ai_enabled'] and not game_state['game_over']:
                    game_state['ai_thinking'] = True
                    threading.Thread(target=_make_ai_move, daemon=True).start()
            self.send_json({'success': True, 'ai_thinking': game_state['ai_thinking']})
        elif path == '/api/settings':
            if 'ai_enabled' in data:
                game_state['ai_enabled'] = data['ai_enabled']
            if 'ai_color' in data:
                game_state['ai_color'] = data['ai_color']
            if 'ai_elo' in data:
                stockfish_engine.elo = data['ai_elo']
            if 'analysis_enabled' in data:
                game_state['analysis_enabled'] = bool(data['analysis_enabled'])
            self.send_json({'success': True})
        else:
            self.send_error(404)
    
    def send_json(self, data):
        """Send JSON response"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))
    
    def send_file(self, file_path, mime_type):
        """Send file response"""
        try:
            with open(file_path, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', mime_type)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(500)
    
    def send_error(self, code, message=None):
        """Send error response"""
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({'error': f'HTTP {code}'}).encode('utf-8'))
    
    def log_message(self, format, *args):
        """Suppress default logging"""
        pass  # Decrease verbosity


def _make_ai_move():
    """Make AI move (runs in background thread)"""
    try:
        time.sleep(0.5)  # Small delay for UX
        
        # Try Stockfish first, fall back to simple engine
        best_move = stockfish_engine.get_best_move(game_state['fen'], depth=15)
        
        if best_move:
            game_state['ai_move'] = best_move
    except Exception as e:
        print(f"AI error: {e}")
    finally:
        game_state['ai_thinking'] = False


# ─────────────────────────────────────────────────────────────────────────────
#  Server Startup
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    PORT = 5000
    
    # Change to the script directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    print("\n" + "=" * 60)
    print("  🚀 WEB CHESS SERVER")
    print("=" * 60)
    print(f"  📁 Stockfish available: {stockfish_engine.is_available()}")
    print(f"  🌐 Open http://localhost:{PORT} in your browser")
    print("  Press Ctrl+C to stop the server")
    print("=" * 60 + "\n")
    
    server_address = ('', PORT)
    httpd = HTTPServer(server_address, ChessHandler)
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down server...")
        httpd.shutdown()
