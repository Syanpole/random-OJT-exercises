# Web Chess - Browser-Based Local Chess Game

A modern, feature-rich chess game that runs in your browser with optional AI opponent powered by Stockfish.

## Features

✨ **Full Chess Support**
- Complete chess rule implementation
- Move validation and legal move highlighting
- En passant, castling, and pawn promotion
- Check and checkmate detection

🎮 **Game Controls**
- Click to select pieces, click again to move
- Drag and drop support planned
- Undo moves (undoes both player and AI moves)
- Flip board perspective
- Move history display

🤖 **AI Opponent**
- Play against built-in AI (skill adjustable)
- **Optional Stockfish Integration**: Use Stockfish engine for stronger play
- Selectable difficulty levels
- Choose AI color (White or Black)

🎨 **Beautiful UI**
- Chess.com-inspired light/dark board themes
- Responsive design for desktop and tablet
- Real-time move visualization
- Last move highlighting
- Valid move indicators

## Installation & Setup

### 1. Install Python Dependencies

First, create a virtual environment (recommended):

```bash
# Navigate to the web_chess directory
cd web_chess

# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate
```

Install Flask and dependencies:

```bash
pip install -r requirements.txt
```

### 2. Run the Server

From the `web_chess` directory with the virtual environment activated:

```bash
python app.py
```

You should see:
```
🚀 Starting Web Chess Server...
📁 Stockfish available: [True/False]
🌐 Open http://localhost:5000 in your browser
```

### 3. Open in Browser

Open your web browser and navigate to:
```
http://localhost:5000
```

## Optional: Stockfish Integration

For a **much stronger AI opponent**, install Stockfish:

- **Windows**: Download from https://stockfishchess.org/download/ and install
- **Mac/Linux**: `brew install stockfish` or build from the included Stockfish-master directory

The app will auto-detect Stockfish and enable it. You'll see "✓ Stockfish: Available" in the settings.

### Building Stockfish from Source

```bash
cd ../Stockfish-master/src
make build ARCH=x86-64

# On Windows, the executable will be at: stockfish.exe
# On Mac/Linux: stockfish
```

## How to Play

1. **Start a game** - Click "New Game" to begin
2. **Make moves** - Click a piece to select it (valid moves highlight), then click destination
3. **Enable AI** - Check "Play vs AI" to play against the computer
4. **Adjust difficulty** - Select AI level: Beginner, Intermediate, or Advanced
5. **Flip board** - Click "Flip Board" to rotate 180° (useful when playing Black)
6. **Undo moves** - Click "Undo Move" to take back the last move (and AI's response)

## File Structure

```
web_chess/
├── app.py                 # Flask server & game engine
├── requirements.txt       # Python dependencies
├── templates/
│   └── index.html        # Main page template
└── static/
    ├── chess.js          # Frontend game logic
    └── style.css         # Styling
```

## Technology Stack

- **Backend**: Flask (Python) with Stockfish integration
- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **Chess Logic**: chess.js library (move validation)
- **Engine**: Optional Stockfish UCI engine

## Configuration

The AI difficulty is controlled by the ELO rating provided to Stockfish:
- **Beginner** (Level 1): ~100 ELO
- **Intermediate** (Level 5): ~500 ELO  
- **Advanced** (Level 10): ~1000 ELO

You can adjust these in `app.py` if desired.

## Troubleshooting

### "Stockfish: Not Available"
- Stockfish is optional. The game works fine without it using simple AI.
- If you want Stockfish, install it from https://stockfishchess.org/download/

### Port 5000 already in use
- Edit the last line of `app.py` and change `port=5000` to another port
- Then access http://localhost:5001 (or your new port) instead

### CORS errors
- The app is configured with Flask-CORS, so cross-origin requests should work
- If you still see errors, check the browser console for details

## Future Features

- [ ] Drag and drop piece movement
- [ ] Game notation export (PGN)
- [ ] Opening book display
- [ ] Time controls / blitz modes
- [ ] Multiplayer over network
- [ ] Board themes and piece styles

## License

This chess game is created for educational and personal use.

Enjoy your games! ♟
