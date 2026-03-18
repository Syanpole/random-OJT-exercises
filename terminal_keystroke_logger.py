import csv
import datetime
from pynput import keyboard
import threading

# Configuration
LOG_FILE = "keystroke_log.csv"
STOP_KEY = keyboard.Key.esc  # Press ESC to stop recording

class KeyLogger:
    def __init__(self, filename):
        self.filename = filename
        self.lock = threading.Lock()
        # Initialize CSV with headers
        with open(self.filename, mode='w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(["Timestamp", "Key", "Type"])

    def on_press(self, key):
        self.log_event(key, "PRESS")

    def on_release(self, key):
        self.log_event(key, "RELEASE")
        if key == STOP_KEY:
            print("\nStopping logger...")
            return False  # Stop listener

    def log_event(self, key, event_type):
        timestamp = datetime.datetime.now().isoformat()
        try:
            # Handle character keys
            key_data = key.char
        except AttributeError:
            # Handle special keys (e.g., Key.enter, Key.shift)
            key_data = str(key)

        with self.lock:
            with open(self.filename, mode='a', newline='') as file:
                writer = csv.writer(file)
                writer.writerow([timestamp, key_data, event_type])

        # Print to console for feedback
        print(f"[{event_type}] {key_data}", end="", flush=True)

    def start(self):
        print(f"Logging started. Press {STOP_KEY} to stop.")
        with keyboard.Listener(on_press=self.on_press, on_release=self.on_release) as listener:
            listener.join()

if __name__ == "__main__":
    logger = KeyLogger(LOG_FILE)
    logger.start()
    print("\nLog saved to", LOG_FILE)
