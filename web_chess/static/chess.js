/* ─────────────────────────────────────────────────────────────────────────────
   Web Chess - Main Game Logic (JavaScript)
   ───────────────────────────────────────────────────────────────────────────── */

// Game state
const gameState = {
    game: new Chess(),
    selectedSquare: null,
    validMoves: [],
    flipped: false,
    aiEnabled: false,
    aiColor: 'b',
    aiThinking: false,
    moveHistory: [],
    autoFlip: true,
    aiLevel: 5,
    theme: 'green', // 'green' or 'blue'
    analysisEnabled: false,
    stockfishAvailable: false,
    analysisRequestToken: 0,
};

// Built-in fallback opening book.
const OPENING_BOOK_FALLBACK = [
    ["e2e4", "King's Pawn Game"],
    ["d2d4", "Queen's Pawn Game"],
    ["c2c4", "English Opening"],
    ["g1f3", "Zukertort Opening"],
    ["e2e4 e7e5", "Open Game"],
    ["e2e4 c7c5", "Sicilian Defense"],
    ["e2e4 e7e6", "French Defense"],
    ["e2e4 c7c6", "Caro-Kann Defense"],
    ["e2e4 d7d6", "Pirc Defense"],
    ["e2e4 g7g6", "Modern Defense"],
    ["d2d4 d7d5", "Closed Game"],
    ["d2d4 g8f6", "Indian Defense"],
    ["d2d4 d7d5 c2c4", "Queen's Gambit"],
    ["d2d4 d7d5 c2c4 e7e6", "Queen's Gambit Declined"],
    ["d2d4 d7d5 c2c4 d5c4", "Queen's Gambit Accepted"],
    ["d2d4 f7f5", "Dutch Defense"],
    ["e2e4 e7e5 g1f3 b8c6 f1b5", "Ruy Lopez"],
    ["e2e4 e7e5 g1f3 b8c6 f1c4", "Italian Game"],
    ["e2e4 e7e5 g1f3 b8c6 f1c4 f8c5", "Giuoco Piano"],
    ["e2e4 e7e5 g1f3 b8c6 f1c4 g8f6", "Two Knights Defense"],
    ["d2d4 g8f6 c2c4 g7g6", "King's Indian Defense"],
    ["d2d4 g8f6 c2c4 e7e6", "Nimzo/Queen's Indian Setup"],
    ["d2d4 d7d5 c2c4 c7c6", "Slav Defense"],
    ["e2e4 e7e5 g1f3 d7d6", "Philidor Defense"],
    ["e2e4 e7e5 g1f3 b8c6 d2d4", "Scotch Game"],
    ["e2e4 e7e5 g1f3 b8c6 d2d4 e5d4", "Scotch Game, Schmidt Variation"],
    ["e2e4 c7c5 g1f3", "Sicilian Defense, Open"],
    ["e2e4 c7c5 g1f3 d7d6", "Sicilian Defense, Najdorf Setup"],
    ["e2e4 c7c5 g1f3 b8c6", "Sicilian Defense, Classical Setup"],
    ["e2e4 c7c5 g1f3 e7e6", "Sicilian Defense, Taimanov Setup"],
    ["e2e4 e7e6 d2d4 d7d5", "French Defense, Classical Structure"],
    ["e2e4 c7c6 d2d4 d7d5", "Caro-Kann Defense, Main Line"],
    ["d2d4 g8f6 c2c4 e7e6 b1c3", "Nimzo-Indian Setup"],
    ["d2d4 g8f6 c2c4 e7e6 b1c3 f8b4", "Nimzo-Indian Defense"],
    ["d2d4 g8f6 c2c4 e7e6 g1f3 b7b6", "Queen's Indian Defense"],
    ["d2d4 d7d5 c2c4 e7e6 b1c3 g8f6", "QGD Orthodox Setup"],
    ["g1f3 d7d5 g2g3", "King's Fianchetto Opening"],
    ["c2c4 e7e5", "English Opening, Reversed Sicilian"],
    ["c2c4 c7c5", "English Opening, Symmetrical"],
    ["b2b3", "Larsen's Opening"],
    ["b1c3", "Dunst Opening"],
    ["f2f4", "Bird Opening"],
    ["g2g3", "Benko Opening"],
    ["e2e4 c7c5 b1c3", "Sicilian Defense, Closed"],
    ["e2e4 c7c5 c2c3", "Sicilian Defense, Alapin"],
    ["e2e4 c7c5 g1f3 d7d6 d2d4", "Sicilian Defense, Open Structure"],
    ["e2e4 e7e5 g1f3 g8f6", "Petrov Defense"],
    ["e2e4 e7e5 g1f3 b8c6 f1b5 a7a6", "Ruy Lopez, Morphy Defense"],
    ["e2e4 e7e5 g1f3 b8c6 f1b5 f7f5", "Ruy Lopez, Schliemann Defense"],
    ["d2d4 d7d5 c2c4 e7e6 g1f3", "Queen's Gambit Declined, Main Line"],
    ["d2d4 d7d5 c2c4 c7c6 g1f3", "Slav Defense, Main Line"],
    ["d2d4 g8f6 c2c4 c7c5", "Benoni Defense"],
    ["d2d4 g8f6 c2c4 g7g6 b1c3 d7d5", "Grunfeld Defense"],
    ["d2d4 g8f6 c2c4 g7g6 b1c3 f8g7", "King's Indian, Fianchetto Setup"],
    ["e2e4 g8f6", "Alekhine Defense"],
    ["e2e4 d7d5", "Scandinavian Defense"],
    ["e2e4 b8c6", "Nimzowitsch Defense"],
    ["e2e4 g7g5", "Borg Defense"],
    ["d2d4 d7d5 b1c3", "Veresov Attack"],
    ["d2d4 g8f6 g1f3", "Zukertort System"],
    ["g1f3 g8f6 c2c4", "English, Anglo-Indian Setup"],
];

let OPENING_BOOK = [];

// DOM Elements
const boardEl = document.getElementById('board');
const resetBtn = document.getElementById('resetBtn');
const undoBtn = document.getElementById('undoBtn');
const settingsBtn = document.getElementById('settingsBtn');
const settingsModal = document.getElementById('settingsModal');
const settingsCloseBtn = document.getElementById('settingsCloseBtn');
const flipBtn = document.getElementById('flipBtn');
const themBtn = document.getElementById('themBtn');
const aiToggle = document.getElementById('aiToggle');
const analysisToggle = document.getElementById('analysisToggle');
const aiColorSelect = document.getElementById('aiColor');
const levelBtns = document.querySelectorAll('.level-btn');
const turnInfo = document.getElementById('turnInfo');
const moveCount = document.getElementById('moveCount');
const statusInfo = document.getElementById('statusInfo');
const moveHistory = document.getElementById('moveHistory');
const gameOverModal = document.getElementById('gameOverModal');
const gameOverTitle = document.getElementById('gameOverTitle');
const gameOverMessage = document.getElementById('gameOverMessage');
const gameOverBtn = document.getElementById('gameOverBtn');
const stockfishStatus = document.getElementById('stockfishStatus');
const capturedWhite = document.getElementById('capturedPiecesWhite');
const capturedBlack = document.getElementById('capturedPiecesBlack');
const openingName = document.getElementById('openingName');
const fenDisplay = document.getElementById('fenDisplay');
const analysisBestMove = document.getElementById('analysisBestMove');
const analysisEval = document.getElementById('analysisEval');

// ─────────────────────────────────────────────────────────────────────────────
//  Initialization
// ─────────────────────────────────────────────────────────────────────────────

async function init() {
    await loadOpeningBook();
    await fetchGameState();
    await checkStockfishAvailability();
    bindEvents();
    renderBoard();
    updateGameInfo();
    requestAnalysis();
}

async function loadOpeningBook() {
    try {
        const response = await fetch('/static/openings_eco.json', { cache: 'no-store' });
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const payload = await response.json();
        if (!Array.isArray(payload)) {
            throw new Error('Invalid opening payload format');
        }

        OPENING_BOOK = payload
            .filter((item) => item && typeof item.moves === 'string' && typeof item.name === 'string')
            .map((item) => [item.moves.trim(), item.name.trim()])
            .filter(([moves, name]) => moves.length > 0 && name.length > 0);
    } catch (error) {
        console.warn('Using fallback opening book:', error.message);
        OPENING_BOOK = [...OPENING_BOOK_FALLBACK];
    }

    // Longest sequences first so specific lines match before broad families.
    OPENING_BOOK.sort((a, b) => b[0].split(' ').length - a[0].split(' ').length);
}

async function fetchGameState() {
    try {
        const response = await fetch('/api/game');
        const data = await response.json();
        gameState.aiEnabled = data.ai_enabled;
        gameState.aiColor = data.ai_color;
        gameState.analysisEnabled = !!data.analysis_enabled;
        gameState.stockfishAvailable = !!data.stockfish_available;
        aiToggle.checked = data.ai_enabled;
        analysisToggle.checked = gameState.analysisEnabled;
        aiColorSelect.value = data.ai_color;
        updateAIControlsState();
    } catch (error) {
        console.error('Error fetching game state:', error);
    }
}

async function checkStockfishAvailability() {
    try {
        const response = await fetch('/api/info');
        const data = await response.json();
        gameState.stockfishAvailable = !!data.stockfish_available;
        if (data.stockfish_available) {
            stockfishStatus.textContent = '✓ Stockfish: Available';
            stockfishStatus.classList.remove('stockfish-off');
            stockfishStatus.classList.add('stockfish-on');
        } else {
            stockfishStatus.textContent = '✗ Stockfish: Not Available';
            stockfishStatus.classList.remove('stockfish-on');
            stockfishStatus.classList.add('stockfish-off');
        }
    } catch (error) {
        console.error('Error checking Stockfish:', error);
    }
}

// ─────────────────────────────────────────────────────────────────────────────
//  Event Binding
// ─────────────────────────────────────────────────────────────────────────────

function bindEvents() {
    resetBtn.addEventListener('click', () => resetGame());
    undoBtn.addEventListener('click', () => undoMove());
    settingsBtn.addEventListener('click', () => settingsModal.classList.remove('hidden'));
    settingsCloseBtn.addEventListener('click', () => settingsModal.classList.add('hidden'));
    settingsModal.addEventListener('click', (e) => {
        if (e.target === settingsModal) {
            settingsModal.classList.add('hidden');
        }
    });
    flipBtn.addEventListener('click', () => flipBoard());
    themBtn.addEventListener('click', () => toggleTheme());
    aiToggle.addEventListener('change', (e) => toggleAI(e.target.checked));
    analysisToggle.addEventListener('change', (e) => toggleAnalysis(e.target.checked));
    aiColorSelect.addEventListener('change', (e) => setAIColor(e.target.value));
    levelBtns.forEach(btn => {
        btn.addEventListener('click', (e) => setAILevel(parseInt(e.target.dataset.level)));
    });
    gameOverBtn.addEventListener('click', () => resetGame());

    // Set default level button as active
    document.querySelector('[data-level="5"]').classList.add('active');
}

// ─────────────────────────────────────────────────────────────────────────────
//  Board Rendering
// ─────────────────────────────────────────────────────────────────────────────

function renderBoard() {
    boardEl.innerHTML = '';
    const squares = gameState.game.board();
    const files = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'];
    const ranks = [8, 7, 6, 5, 4, 3, 2, 1];

    for (let r = 0; r < 8; r++) {
        for (let f = 0; f < 8; f++) {
            const file = gameState.flipped ? 7 - f : f;
            const rank = gameState.flipped ? 7 - r : r;

            const square = document.createElement('div');
            const isLight = (file + rank) % 2 === 0;
            square.className = `square ${isLight ? 'light' : 'dark'}`;
            square.dataset.square = files[file] + (ranks[rank]);
            square.id = `square-${files[file]}${ranks[rank]}`;

            // Mark last move
            if (gameState.game.history({ verbose: true }).length > 0) {
                const lastMove = gameState.game.history({ verbose: true })[gameState.game.history().length - 1];
                if (square.dataset.square === lastMove.from || square.dataset.square === lastMove.to) {
                    square.classList.add('last-move');
                }
            }

            // Mark selected square
            if (gameState.selectedSquare === square.dataset.square) {
                square.classList.add('selected');
            }

            // Mark valid moves
            if (gameState.validMoves.includes(square.dataset.square)) {
                const target = squares[rank][file];
                if (target) {
                    square.classList.add('valid-move', 'capture');
                } else {
                    square.classList.add('valid-move');
                }
            }

            // Add piece
            const piece = squares[rank][file];
            if (piece) {
                const pieceEl = document.createElement('img');
                pieceEl.className = 'piece';
                pieceEl.src = getPieceImageUrl(piece.color, piece.type);
                pieceEl.alt = piece.color + piece.type;
                pieceEl.draggable = false;
                square.appendChild(pieceEl);
            }

            square.addEventListener('click', () => handleSquareClick(square.dataset.square));
            boardEl.appendChild(square);
        }
    }
}

function getPieceUnicode(color, type) {
    const pieces = {
        'w': { 'k': '♔', 'q': '♕', 'r': '♖', 'b': '♗', 'n': '♘', 'p': '♙' },
        'b': { 'k': '♚', 'q': '♛', 'r': '♜', 'b': '♝', 'n': '♞', 'p': '♟' },
    };
    return pieces[color][type] || '';
}

function getPieceImageUrl(color, type) {
    const pieceCode = color + type.toUpperCase();
    return `/assets/pieces/${pieceCode}.png`;
}

// ─────────────────────────────────────────────────────────────────────────────
//  Square Click Handler
// ─────────────────────────────────────────────────────────────────────────────

function handleSquareClick(square) {
    if (gameState.aiThinking) return;
    if (gameState.game.game_over()) return;

    // If clicking an already selected square, deselect
    if (gameState.selectedSquare === square) {
        gameState.selectedSquare = null;
        gameState.validMoves = [];
        renderBoard();
        return;
    }

    // If clicking a valid move, make the move
    if (gameState.validMoves.includes(square)) {
        makeMove(gameState.selectedSquare, square);
        return;
    }

    // Select a new piece
    const piece = gameState.game.get(square);
    if (piece && piece.color === gameState.game.turn()) {
        gameState.selectedSquare = square;
        gameState.validMoves = gameState.game
            .moves({ square: square, verbose: true })
            .map(move => move.to);
        renderBoard();
    } else {
        gameState.selectedSquare = null;
        gameState.validMoves = [];
        renderBoard();
    }
}

// ─────────────────────────────────────────────────────────────────────────────
//  Move Making
// ─────────────────────────────────────────────────────────────────────────────

function makeMove(from, to) {
    const moveObj = gameState.game.move({
        from: from,
        to: to,
        promotion: 'q',
    });

    if (!moveObj) return;

    gameState.selectedSquare = null;
    gameState.validMoves = [];
    gameState.moveHistory.push(moveObj.san);

    // Send move to server (for game state sync)
    sendMoveToServer();

    renderBoard();
    updateGameInfo();
    requestAnalysis();

    // Check game end
    if (gameState.game.game_over()) {
        showGameOver();
        return;
    }

    // AI move if enabled and it's AI's turn
    if (gameState.aiEnabled && gameState.game.turn() === gameState.aiColor) {
        setTimeout(() => makeAIMove(), 1000);
    }
}

async function sendMoveToServer() {
    try {
        await fetch('/api/game/move', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ fen: gameState.game.fen() }),
        });
    } catch (error) {
        console.error('Error sending move to server:', error);
    }
}

async function makeAIMove() {
    gameState.aiThinking = true;
    renderBoard();
    updateGameInfo();

    try {
        // Poll for AI move from server
        let aiMove = null;
        let retries = 0;
        while (!aiMove && retries < 100) {
            const response = await fetch('/api/game/ai-move');
            const data = await response.json();
            aiMove = data.move;

            if (!aiMove) {
                await new Promise(r => setTimeout(r, 100));
                retries++;
            }
        }

        if (aiMove) {
            // Convert UCI move to from/to format
            const from = aiMove.substring(0, 2);
            const to = aiMove.substring(2, 4);
            const moveObj = gameState.game.move({
                from: from,
                to: to,
                promotion: 'q',
            });

            if (moveObj) {
                gameState.moveHistory.push(moveObj.san);
                sendMoveToServer();
            }
        }
    } catch (error) {
        console.error('Error getting AI move:', error);
    }

    gameState.aiThinking = false;
    renderBoard();
    updateGameInfo();
    requestAnalysis();

    if (gameState.game.game_over()) {
        showGameOver();
    }
}

// ─────────────────────────────────────────────────────────────────────────────
//  Game Controls
// ─────────────────────────────────────────────────────────────────────────────

async function resetGame() {
    gameState.game.reset();
    gameState.selectedSquare = null;
    gameState.validMoves = [];
    gameState.moveHistory = [];
    gameState.aiThinking = false;

    await fetch('/api/game/reset', { method: 'POST' });
    gameOverModal.classList.add('hidden');
    settingsModal.classList.add('hidden');
    renderBoard();
    updateGameInfo();
    requestAnalysis();
}

function undoMove() {
    if (gameState.moveHistory.length === 0) return;
    gameState.game.undo();
    gameState.game.undo(); // Undo AI move if applicable
    gameState.moveHistory.pop();
    gameState.selectedSquare = null;
    gameState.validMoves = [];
    renderBoard();
    updateGameInfo();
    requestAnalysis();
}

function flipBoard() {
    gameState.flipped = !gameState.flipped;
    renderBoard();
}

function toggleTheme() {
    gameState.theme = gameState.theme === 'green' ? 'blue' : 'green';
    document.documentElement.style.setProperty('--light-sq', gameState.theme === 'green' ? '#eeeed2' : '#cdd3db');
    document.documentElement.style.setProperty('--dark-sq', gameState.theme === 'green' ? '#769656' : '#6a878d');
    renderBoard();
}

// ─────────────────────────────────────────────────────────────────────────────
//  AI Settings
// ─────────────────────────────────────────────────────────────────────────────

async function toggleAI(enabled) {
    gameState.aiEnabled = enabled;
    updateAIControlsState();

    await fetch('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ai_enabled: enabled }),
    });

    if (enabled && gameState.game.turn() === gameState.aiColor) {
        setTimeout(() => makeAIMove(), 1000);
    }
}

async function toggleAnalysis(enabled) {
    gameState.analysisEnabled = enabled;

    await fetch('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ analysis_enabled: enabled }),
    });

    if (!enabled) {
        analysisBestMove.textContent = '—';
        analysisEval.textContent = 'Off';
        return;
    }

    requestAnalysis();
}

function setAIColor(color) {
    gameState.aiColor = color;
    aiColorSelect.value = color;
    
    fetch('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ai_color: color }),
    });
}

function setAILevel(level) {
    gameState.aiLevel = level;
    const btnValue = level * 100;

    levelBtns.forEach(btn => {
        btn.classList.remove('active');
        if (parseInt(btn.dataset.level) === level) {
            btn.classList.add('active');
        }
    });

    fetch('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ai_elo: btnValue }),
    });
}

function updateAIControlsState() {
    aiColorSelect.disabled = !gameState.aiEnabled;
}

// ─────────────────────────────────────────────────────────────────────────────
//  Game Info Display
// ─────────────────────────────────────────────────────────────────────────────

function getCapturedPiecesDisplay() {
    const pieces = gameState.game.board().flat();
    const pieceCounts = {};
    for (const piece of pieces) {
        if (piece) {
            const code = piece.color + piece.type.toUpperCase();
            pieceCounts[code] = (pieceCounts[code] || 0) + 1;
        }
    }
    
    // Count missing pieces
    const initialCounts = {
        'wP': 8, 'wN': 2, 'wB': 2, 'wR': 2, 'wQ': 1, 'wK': 1,
        'bP': 8, 'bN': 2, 'bB': 2, 'bR': 2, 'bQ': 1, 'bK': 1,
    };
    
    const capturedW = [], capturedB = [];
    for (const [piece, initialCount] of Object.entries(initialCounts)) {
        const count = pieceCounts[piece] || 0;
        const missing = initialCount - count;
        for (let i = 0; i < missing; i++) {
            if (piece[0] === 'b') {
                capturedW.push(getPieceUnicode(piece[0], piece[1].toLowerCase()));
            } else {
                capturedB.push(getPieceUnicode(piece[0], piece[1].toLowerCase()));
            }
        }
    }
    
    return { white: capturedW.join(' ') || '—', black: capturedB.join(' ') || '—' };
}

function detectOpening() {
    const history = gameState.game.history({ verbose: true });
    const moveStr = history.map((m) => `${m.from}${m.to}`).join(' ');

    for (const [movePattern, openingName] of OPENING_BOOK) {
        if (moveStr === movePattern || moveStr.startsWith(movePattern + ' ')) {
            return openingName;
        }
    }

    return '—';
}

function getFEN() {
    return gameState.game.fen().split(' ')[0]; // Just the board part
}

function updateGameInfo() {
    // Update turn
    const turn = gameState.game.turn() === 'w' ? 'White' : 'Black';
    const turnStatus = gameState.aiThinking ? ' (AI Thinking...)' : '';
    turnInfo.textContent = turn + ' to move' + turnStatus;

    // Update move count
    moveCount.textContent = gameState.moveHistory.length;

    // Update status
    if (gameState.game.in_check()) {
        statusInfo.textContent = '⚠ Check!';
        statusInfo.style.color = '#e04d4d';
    } else if (gameState.game.in_stalemate()) {
        statusInfo.textContent = 'Stalemate';
        statusInfo.style.color = '#ffa500';
    } else if (gameState.game.in_threefold_repetition()) {
        statusInfo.textContent = 'Draw (3-fold)';
        statusInfo.style.color = '#ffa500';
    } else if (gameState.game.insufficient_material()) {
        statusInfo.textContent = 'Draw (Insufficient)';
        statusInfo.style.color = '#ffa500';
    } else {
        statusInfo.textContent = '—';
        statusInfo.style.color = '#388c48';
    }

    // Update captured pieces
    const captured = getCapturedPiecesDisplay();
    capturedBlack.textContent = captured.white;
    capturedWhite.textContent = captured.black;
    
    // Update opening
    openingName.textContent = detectOpening();
    
    // Update FEN
    fenDisplay.textContent = getFEN();

    if (!gameState.analysisEnabled) {
        analysisBestMove.textContent = '—';
        analysisEval.textContent = 'Off';
    }

    // Update move history
    renderMoveHistory();
}

function formatEval(scoreCp, scoreMate) {
    if (typeof scoreMate === 'number') {
        return `M${scoreMate > 0 ? '+' : ''}${scoreMate}`;
    }

    if (typeof scoreCp === 'number') {
        const pawns = (scoreCp / 100).toFixed(2);
        return pawns > 0 ? `+${pawns}` : `${pawns}`;
    }

    return '—';
}

async function requestAnalysis() {
    if (!gameState.analysisEnabled) {
        return;
    }

    if (!gameState.stockfishAvailable) {
        analysisBestMove.textContent = '—';
        analysisEval.textContent = 'Unavailable';
        return;
    }

    const token = ++gameState.analysisRequestToken;
    analysisEval.textContent = 'Analyzing...';

    try {
        const fen = encodeURIComponent(gameState.game.fen());
        const response = await fetch(`/api/analysis?fen=${fen}&depth=12`);
        const data = await response.json();

        if (token !== gameState.analysisRequestToken) {
            return;
        }

        analysisBestMove.textContent = data.best_move || '—';
        analysisEval.textContent = formatEval(data.score_cp, data.score_mate);
    } catch (error) {
        if (token !== gameState.analysisRequestToken) {
            return;
        }
        analysisBestMove.textContent = '—';
        analysisEval.textContent = 'Error';
    }
}

function renderMoveHistory() {
    if (gameState.moveHistory.length === 0) {
        moveHistory.innerHTML = '<p class="placeholder">No moves yet</p>';
        return;
    }

    let html = '';
    for (let i = 0; i < gameState.moveHistory.length; i += 2) {
        const moveNum = (i / 2) + 1;
        const whiteMove = gameState.moveHistory[i];
        const blackMove = gameState.moveHistory[i + 1];

        html += `<div class="move-pair">
            <span class="move-number">${moveNum}.</span>
            <span class="move-text white">${whiteMove}</span>
            ${blackMove ? `<span class="move-text black">${blackMove}</span>` : ''}
        </div>`;
    }

    moveHistory.innerHTML = html;
}

// ─────────────────────────────────────────────────────────────────────────────
//  Game Over
// ─────────────────────────────────────────────────────────────────────────────

function showGameOver() {
    if (gameState.game.in_checkmate()) {
        const winner = gameState.game.turn() === 'w' ? 'Black' : 'White';
        gameOverTitle.textContent = '♟ Checkmate ♟';
        gameOverMessage.textContent = `${winner} wins!`;
    } else if (gameState.game.in_stalemate()) {
        gameOverTitle.textContent = 'Stalemate';
        gameOverMessage.textContent = 'The game is a draw.';
    } else if (gameState.game.in_draw()) {
        gameOverTitle.textContent = 'Draw';
        gameOverMessage.textContent = 'The game ended in a draw.';
    }

    gameOverModal.classList.remove('hidden');
}

// ─────────────────────────────────────────────────────────────────────────────
//  Start Application
// ─────────────────────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', init);
