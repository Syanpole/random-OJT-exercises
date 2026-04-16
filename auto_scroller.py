"""
Auto Scroller with GUI - Automatically scrolls and switches tabs
Scrolls the window where mouse is hovering, then switches to next tab
"""

import pyautogui
import time
import customtkinter as ctk
from threading import Thread
from datetime import datetime

class AutoScrollerGUI:
    def __init__(self):
        # Settings
        self.scroll_interval = 10  # seconds        
        self.scroll_amount = 3  # number of scroll clicks per scroll
        self.scroll_count = 10  # number of scrolls per cycle
        
        # State
        self.running = False
        self.paused = False
        self.cycle_count = 0
        self.scroller_thread = None
        self.start_delay = 3  # seconds to switch to target window before automation starts
        
        # Setup UI
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        self.root = ctk.CTk()
        self.root.title("🔄 Auto Scroller & Tab Switcher")
        self.root.geometry("600x700")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
        self.setup_ui()
    
    def setup_ui(self):
        """Create the user interface"""
        # Main container
        main_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title_label = ctk.CTkLabel(
            main_frame,
            text="🔄 Auto Scroller & Tab Switcher",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title_label.pack(pady=(0, 20))
        
        # Status Frame
        status_frame = ctk.CTkFrame(main_frame, corner_radius=15)
        status_frame.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(
            status_frame,
            text="Status",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=(15, 5))
        
        self.status_label = ctk.CTkLabel(
            status_frame,
            text="⚪ Stopped",
            font=ctk.CTkFont(size=16),
            text_color="#9CA3AF"
        )
        self.status_label.pack(pady=(0, 5))
        
        self.cycle_label = ctk.CTkLabel(
            status_frame,
            text="Cycles: 0",
            font=ctk.CTkFont(size=14),
            text_color="#6B7280"
        )
        self.cycle_label.pack(pady=(0, 15))
        
        # Settings Frame
        settings_frame = ctk.CTkFrame(main_frame, corner_radius=15)
        settings_frame.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(
            settings_frame,
            text="Settings",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=(15, 10))
        
        # Scroll Interval
        interval_container = ctk.CTkFrame(settings_frame, fg_color="transparent")
        interval_container.pack(fill="x", padx=20, pady=5)
        
        ctk.CTkLabel(
            interval_container,
            text="⏱️ Interval (seconds):",
            font=ctk.CTkFont(size=14)
        ).pack(side="left")
        
        self.interval_var = ctk.StringVar(value=str(self.scroll_interval))
        self.interval_entry = ctk.CTkEntry(
            interval_container,
            textvariable=self.interval_var,
            width=80,
            font=ctk.CTkFont(size=14)
        )
        self.interval_entry.pack(side="right")
        
        # Scroll Amount
        amount_container = ctk.CTkFrame(settings_frame, fg_color="transparent")
        amount_container.pack(fill="x", padx=20, pady=5)
        
        ctk.CTkLabel(
            amount_container,
            text="📏 Scroll Amount:",
            font=ctk.CTkFont(size=14)
        ).pack(side="left")
        
        self.amount_var = ctk.StringVar(value=str(self.scroll_amount))
        self.amount_entry = ctk.CTkEntry(
            amount_container,
            textvariable=self.amount_var,
            width=80,
            font=ctk.CTkFont(size=14)
        )
        self.amount_entry.pack(side="right")
        
        # Scroll Count (number of scrolls per cycle)
        count_container = ctk.CTkFrame(settings_frame, fg_color="transparent")
        count_container.pack(fill="x", padx=20, pady=5)
        
        ctk.CTkLabel(
            count_container,
            text="🔢 Scrolls per Tab:",
            font=ctk.CTkFont(size=14)
        ).pack(side="left")
        
        self.count_var = ctk.StringVar(value=str(self.scroll_count))
        self.count_entry = ctk.CTkEntry(
            count_container,
            textvariable=self.count_var,
            width=80,
            font=ctk.CTkFont(size=14)
        )
        self.count_entry.pack(side="right")

        self.apply_btn = ctk.CTkButton(
            settings_frame,
            text="Apply Settings",
            command=self.apply_settings,
            font=ctk.CTkFont(size=13, weight="bold"),
            height=36,
            fg_color="#2563EB",
            hover_color="#1D4ED8"
        )
        self.apply_btn.pack(padx=20, pady=(10, 5), fill="x")

        self.interval_entry.bind("<Return>", lambda _event: self.apply_settings())
        self.amount_entry.bind("<Return>", lambda _event: self.apply_settings())
        self.count_entry.bind("<Return>", lambda _event: self.apply_settings())
        
        ctk.CTkLabel(
            settings_frame,
            text="",
            height=5
        ).pack()
        
        # Control Buttons Frame
        buttons_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        buttons_frame.pack(fill="x", pady=(0, 10))
        
        # Start Button
        self.start_btn = ctk.CTkButton(
            buttons_frame,
            text="▶️ Start",
            command=self.start_scroller,
            font=ctk.CTkFont(size=16, weight="bold"),
            height=50,
            fg_color="#10B981",
            hover_color="#059669"
        )
        self.start_btn.pack(fill="x", pady=5)
        
        # Pause Button
        self.pause_btn = ctk.CTkButton(
            buttons_frame,
            text="⏸️ Pause",
            command=self.toggle_pause,
            font=ctk.CTkFont(size=16, weight="bold"),
            height=50,
            fg_color="#F59E0B",
            hover_color="#D97706",
            state="disabled"
        )
        self.pause_btn.pack(fill="x", pady=5)
        
        # Stop Button
        self.stop_btn = ctk.CTkButton(
            buttons_frame,
            text="⏹️ Stop",
            command=self.stop_scroller,
            font=ctk.CTkFont(size=16, weight="bold"),
            height=50,
            fg_color="#EF4444",
            hover_color="#DC2626",
            state="disabled"
        )
        self.stop_btn.pack(fill="x", pady=5)
        
        # Log Frame
        log_frame = ctk.CTkFrame(main_frame, corner_radius=15)
        log_frame.pack(fill="both", expand=True)
        
        ctk.CTkLabel(
            log_frame,
            text="Activity Log",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=(10, 5))
        
        self.log_text = ctk.CTkTextbox(
            log_frame,
            font=ctk.CTkFont(size=12),
            wrap="word",
            height=150
        )
        self.log_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.log_text.configure(state="disabled")
        
        self.log("Welcome! Configure settings and press Start.")
    
    def log(self, message):
        """Add message to log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"[{timestamp}] {message}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")
    
    def update_status(self, text, color):
        """Update status label"""
        self.status_label.configure(text=text, text_color=color)
    
    def update_cycle_count(self):
        """Update cycle count label"""
        self.cycle_label.configure(text=f"Cycles: {self.cycle_count}")

    def apply_settings(self, log_result=True):
        """Validate and apply current GUI settings."""
        try:
            interval = int(self.interval_var.get())
            amount = int(self.amount_var.get())
            count = int(self.count_var.get())

            if interval <= 0 or amount <= 0 or count <= 0:
                raise ValueError("Values must be positive")

            self.scroll_interval = interval
            self.scroll_amount = amount
            self.scroll_count = count

            if log_result:
                self.log(
                    f"⚙️ Settings applied - Interval: {self.scroll_interval}s, "
                    f"Amount: {self.scroll_amount}, Scrolls: {self.scroll_count}"
                )
            return True
        except ValueError as exc:
            self.log(f"❌ Invalid settings: {exc}")
            return False
    
    def start_scroller(self):
        """Start the auto scroller"""
        if self.running:
            return
        
        if not self.apply_settings(log_result=False):
            return
        
        self.running = True
        self.paused = False
        self.cycle_count = 0
        self.update_cycle_count()
        
        # Update UI
        self.start_btn.configure(state="disabled")
        self.pause_btn.configure(state="normal")
        self.stop_btn.configure(state="normal")
        
        self.update_status("🟢 Running", "#10B981")
        self.log(f"✅ Started - Interval: {self.scroll_interval}s, Amount: {self.scroll_amount}, Scrolls: {self.scroll_count}")
        self.log(f"⏳ You have {self.start_delay}s to focus the window you want to auto-scroll")
        
        # Start scroller thread
        self.scroller_thread = Thread(target=self.run_scroller, daemon=True)
        self.scroller_thread.start()
    
    def toggle_pause(self):
        """Toggle pause state"""
        self.paused = not self.paused
        if self.paused:
            self.pause_btn.configure(text="▶️ Resume")
            self.update_status("🟡 Paused", "#F59E0B")
            self.log("⏸️ Paused")
        else:
            self.pause_btn.configure(text="⏸️ Pause")
            self.update_status("🟢 Running", "#10B981")
            self.log("▶️ Resumed")
    
    def stop_scroller(self):
        """Stop the auto scroller"""
        if not self.running:
            return
        
        self.running = False
        self.paused = False
        
        # Update UI
        self.start_btn.configure(state="normal")
        self.pause_btn.configure(state="disabled", text="⏸️ Pause")
        self.stop_btn.configure(state="disabled")
        
        self.update_status("⚪ Stopped", "#9CA3AF")
        self.log(f"🛑 Stopped - Total cycles: {self.cycle_count}")

    def on_close(self):
        """Gracefully stop worker before closing the window."""
        self.running = False
        self.paused = False
        self.root.destroy()

    def _wait_interruptible(self, seconds):
        """Sleep in short chunks so pause/stop reacts quickly."""
        end_time = time.time() + max(0, seconds)
        while self.running and time.time() < end_time:
            if self.paused:
                time.sleep(0.1)
                continue
            remaining = end_time - time.time()
            time.sleep(min(0.1, max(0.01, remaining)))
        return self.running and not self.paused

    def _safe_scroll_once(self):
        """Perform one scroll action and report automation errors without crashing."""
        try:
            pyautogui.scroll(-self.scroll_amount * 100)  # Negative = scroll down
            return True
        except pyautogui.FailSafeException:
            self.root.after(0, lambda: self.log("⚠️ Fail-safe triggered (mouse in corner). Move mouse away and resume/start again."))
            self.root.after(0, self.stop_scroller)
            return False
        except Exception as exc:
            self.root.after(0, lambda err=str(exc): self.log(f"⚠️ Scroll failed: {err}"))
            return False

    def _safe_switch_tab(self):
        """Switch browser/app tab safely."""
        try:
            pyautogui.hotkey('ctrl', 'tab')
            return True
        except pyautogui.FailSafeException:
            self.root.after(0, lambda: self.log("⚠️ Fail-safe triggered while switching tab."))
            self.root.after(0, self.stop_scroller)
            return False
        except Exception as exc:
            self.root.after(0, lambda err=str(exc): self.log(f"⚠️ Tab switch failed: {err}"))
            return False
    
    def run_scroller(self):
        """Main scroller loop (runs in separate thread)"""
        try:
            if self.start_delay > 0 and not self._wait_interruptible(self.start_delay):
                return

            while self.running:
                # Check if paused
                if self.paused:
                    time.sleep(0.5)
                    continue
                
                # Increment cycle
                self.cycle_count += 1
                self.root.after(0, self.update_cycle_count)
                
                # Get mouse position
                mouse_x, mouse_y = pyautogui.position()
                self.root.after(0, lambda mx=mouse_x, my=mouse_y, c=self.cycle_count: 
                               self.log(f"🔄 Cycle #{c} - Mouse: ({mx}, {my})"))
                
                # Calculate delay between scrolls
                scroll_delay = max(0.05, self.scroll_interval / self.scroll_count)
                
                # Perform scrolls
                for scroll_num in range(self.scroll_count):
                    if not self.running or self.paused:
                        break
                    
                    self.root.after(0, lambda n=scroll_num: 
                                   self.log(f"   📜 Scroll {n + 1}/{self.scroll_count}"))
                    if not self._safe_scroll_once():
                        break

                    if not self._wait_interruptible(scroll_delay):
                        break
                
                # Switch to next tab
                if self.running and not self.paused:
                    self.root.after(0, lambda: self.log("🗂️ Switching to next tab..."))
                    if self._safe_switch_tab():
                        self._wait_interruptible(0.5)
                
        except Exception as e:
            self.root.after(0, lambda err=str(e): self.log(f"❌ Error: {err}"))
            self.root.after(0, self.stop_scroller)
    
    def run(self):
        """Start the GUI"""
        self.root.mainloop()

def main():
    """Main entry point"""
    try:
        import pyautogui
        import customtkinter
    except ImportError as e:
        print("❌ Missing required library!")
        print(f"Error: {e}")
        print("\n📦 Please install required packages:")
        print("   pip install pyautogui customtkinter")
        return

    pyautogui.PAUSE = 0.05
    
    app = AutoScrollerGUI()
    app.run()

if __name__ == "__main__":
    main()
