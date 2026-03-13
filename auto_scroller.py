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
        
        # Setup UI
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        self.root = ctk.CTk()
        self.root.title("🔄 Auto Scroller & Tab Switcher")
        self.root.geometry("600x700")
        self.root.resizable(False, False)
        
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
    
    def start_scroller(self):
        """Start the auto scroller"""
        if self.running:
            return
        
        # Validate and update settings
        try:
            self.scroll_interval = int(self.interval_var.get())
            self.scroll_amount = int(self.amount_var.get())
            self.scroll_count = int(self.count_var.get())
            
            if self.scroll_interval <= 0 or self.scroll_amount <= 0 or self.scroll_count <= 0:
                raise ValueError("Values must be positive")
        except ValueError as e:
            self.log(f"❌ Invalid settings: {e}")
            return
        
        self.running = True
        self.paused = False
        self.cycle_count = 0
        self.update_cycle_count()
        
        # Update UI
        self.start_btn.configure(state="disabled")
        self.pause_btn.configure(state="normal")
        self.stop_btn.configure(state="normal")
        self.interval_entry.configure(state="disabled")
        self.amount_entry.configure(state="disabled")
        self.count_entry.configure(state="disabled")
        
        self.update_status("🟢 Running", "#10B981")
        self.log(f"✅ Started - Interval: {self.scroll_interval}s, Amount: {self.scroll_amount}, Scrolls: {self.scroll_count}")
        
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
        self.interval_entry.configure(state="normal")
        self.amount_entry.configure(state="normal")
        self.count_entry.configure(state="normal")
        
        self.update_status("⚪ Stopped", "#9CA3AF")
        self.log(f"🛑 Stopped - Total cycles: {self.cycle_count}")
    
    def run_scroller(self):
        """Main scroller loop (runs in separate thread)"""
        try:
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
                scroll_delay = self.scroll_interval / self.scroll_count
                
                # Perform scrolls
                for scroll_num in range(self.scroll_count):
                    if not self.running or self.paused:
                        break
                    
                    self.root.after(0, lambda n=scroll_num: 
                                   self.log(f"   📜 Scroll {n + 1}/{self.scroll_count}"))
                    pyautogui.scroll(-self.scroll_amount * 100)  # Negative = scroll down
                    time.sleep(scroll_delay)
                
                # Switch to next tab
                if self.running and not self.paused:
                    self.root.after(0, lambda: self.log("🗂️ Switching to next tab..."))
                    pyautogui.hotkey('ctrl', 'tab')
                    time.sleep(0.5)
                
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
    
    app = AutoScrollerGUI()
    app.run()

if __name__ == "__main__":
    main()
