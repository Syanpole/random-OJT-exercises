import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
import json
from datetime import datetime
import os

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class ModernInventoryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("📦 Inventory Pro - Advanced Management System")
        self.root.geometry("1500x900")
        self.root.minsize(1300, 750)
        
        # Modern color scheme
        self.colors = {
            'primary': '#6366F1',      # Modern indigo
            'secondary': '#8B5CF6',    # Purple
            'success': '#10B981',      # Emerald
            'danger': '#EF4444',       # Red
            'warning': '#F59E0B',      # Amber
            'info': '#3B82F6',         # Blue
            'dark_bg': '#1E1E2E',      # Dark background
            'card_dark': '#2A2A3E',    # Card dark
            'card_light': '#F9FAFB',   # Card light
            'text_primary': '#E5E7EB', # Light text
            'text_secondary': '#9CA3AF' # Muted text
        }

        self.inventory = []
        self.filtered_inventory = []
        self.auto_save_file = "inventory_autosave.json"
        
        self.themed_frames = []
        self.themed_labels = []

        self.CATEGORY_CONFIG = {
            "Produce": "Wet",
            "Dairy": "Wet",
            "Meat & Seafood": "Wet",
            "Frozen Foods": "Wet",
            "Beverages": "Wet",
            "Canned Goods": "Dry",
            "Grains & Pasta": "Dry",
            "Bakery": "Dry",
            "Snacks": "Dry",
            "Household": "Dry",
        }

        # Load auto-saved data
        self.load_autosave()
        
        self.setup_ui()
        
        # Refresh table after UI setup
        if self.inventory:
            self.refresh_table()
            self.update_summary()
        else:
            self.update_status("Ready - Add items to get started!")
        
        # Bind keyboard shortcuts
        self.root.bind('<Control-s>', lambda e: self.quick_save())
        self.root.bind('<Control-f>', lambda e: self.search_entry.focus())
        self.root.bind('<Control-n>', lambda e: self.item_name_entry.focus())
        self.root.bind('<Escape>', lambda e: self.clear_form())
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def setup_ui(self):
        """Setup modern UI with cards and gradients"""

        # === HEADER ===
        header_frame = ctk.CTkFrame(self.root, fg_color="transparent", height=90)
        header_frame.pack(fill="x", padx=40, pady=(25, 15))

        # Title with icon
        title_container = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_container.pack(side="left")
        
        self.title_label = ctk.CTkLabel(
            title_container,
            text="📦 Inventory Pro",
            font=ctk.CTkFont(size=36, weight="bold"),
            text_color=self.colors['primary']
        )
        self.title_label.pack(side="top", anchor="w")
        self.themed_labels.append((self.title_label, 'title'))
        
        subtitle = ctk.CTkLabel(
            title_container,
            text="Modern Inventory Management",
            font=ctk.CTkFont(size=12),
            text_color="#6B7280"
        )
        subtitle.pack(side="top", anchor="w")
        self.themed_labels.append((subtitle, 'small'))
        
        # Shortcuts info
        shortcuts_label = ctk.CTkLabel(
            header_frame,
            text="Ctrl+S: Quick Save | Ctrl+F: Search | Ctrl+N: New Item | Esc: Clear",
            font=ctk.CTkFont(size=11),
            text_color="#808080"
        )
        shortcuts_label.pack(side="left", padx=20)
        self.themed_labels.append((shortcuts_label, 'small'))

        # Theme toggle
        self.theme_switch = ctk.CTkSwitch(
            header_frame,
            text="🌙 Dark",
            command=self.toggle_theme,
            font=ctk.CTkFont(size=14)
        )
        self.theme_switch.pack(side="right", padx=10)

        # === MAIN CONTENT GRID ===
        content_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=40, pady=(5, 20))

        # Left Panel - Input Form (38% width)
        self.left_panel = ctk.CTkFrame(
            content_frame, 
            corner_radius=20, 
            fg_color=self.colors['card_dark'],
            border_width=1,
            border_color="#374151"
        )
        self.left_panel.pack(side="left", fill="both", expand=True, padx=(0, 20))
        self.themed_frames.append((self.left_panel, 'panel'))

        # Right Panel - Table & Stats (62% width)
        self.right_panel = ctk.CTkFrame(
            content_frame, 
            corner_radius=20, 
            fg_color=self.colors['card_dark'],
            border_width=1,
            border_color="#374151"
        )
        self.right_panel.pack(side="right", fill="both", expand=True, padx=(20, 0))
        self.themed_frames.append((self.right_panel, 'panel'))

        # === LEFT PANEL - INPUT FORM ===
        self.setup_input_form(self.left_panel)

        # === RIGHT PANEL - TABLE & STATS ===
        self.setup_inventory_table(self.right_panel)

    def setup_input_form(self, parent):
        """Setup modern input form with cards"""

        # Section title with gradient bar
        title_frame = ctk.CTkFrame(parent, fg_color="transparent", height=60)
        title_frame.pack(fill="x", pady=(25, 10), padx=25)
        
        # Gradient accent bar
        accent_bar = ctk.CTkFrame(title_frame, fg_color=self.colors['primary'], height=4, corner_radius=2)
        accent_bar.pack(fill="x", pady=(0, 10))
        
        self.add_item_title = ctk.CTkLabel(
            title_frame,
            text="➕ Add New Item",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=self.colors['text_primary']
        )
        self.add_item_title.pack(anchor="w")
        self.themed_labels.append((self.add_item_title, 'title'))

        # Form container with modern styling
        self.form_frame = ctk.CTkFrame(
            parent, 
            fg_color="#252535", 
            corner_radius=15,
            border_width=1,
            border_color="#3F3F55"
        )
        self.form_frame.pack(fill="both", expand=True, padx=25, pady=(5, 20))
        self.themed_frames.append((self.form_frame, 'form'))

        # Item Name
        item_name_label = ctk.CTkLabel(self.form_frame, text="Item Name", font=ctk.CTkFont(size=13),
                     text_color="#A0A0A0")
        item_name_label.pack(padx=20, pady=(20, 5), anchor="w")
        self.themed_labels.append((item_name_label, 'small'))
        self.item_name_entry = ctk.CTkEntry(
            self.form_frame,
            placeholder_text="Enter item name...",
            height=45,
            corner_radius=8,
            font=ctk.CTkFont(size=14)
        )
        self.item_name_entry.pack(fill="x", padx=20, pady=5)

        # Quantity & Price row
        qty_price_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        qty_price_frame.pack(fill="x", padx=20, pady=10)

        # Quantity
        qty_label = ctk.CTkLabel(qty_price_frame, text="Quantity", font=ctk.CTkFont(size=13),
                     text_color="#A0A0A0")
        qty_label.pack(anchor="w")
        self.themed_labels.append((qty_label, 'small'))
        self.quantity_entry = ctk.CTkEntry(
            qty_price_frame,
            placeholder_text="0",
            height=45,
            corner_radius=8,
            font=ctk.CTkFont(size=14)
        )
        self.quantity_entry.pack(side="left", fill="both", expand=True, padx=(0, 10))

        # Price
        price_label = ctk.CTkLabel(qty_price_frame, text="Price ($)", font=ctk.CTkFont(size=13),
                     text_color="#A0A0A0")
        price_label.pack(anchor="w")
        self.themed_labels.append((price_label, 'small'))
        self.price_entry = ctk.CTkEntry(
            qty_price_frame,
            placeholder_text="0.00",
            height=45,
            corner_radius=8,
            font=ctk.CTkFont(size=14)
        )
        self.price_entry.pack(side="left", fill="both", expand=True, padx=(10, 0))

        # Category
        category_label = ctk.CTkLabel(self.form_frame, text="Category", font=ctk.CTkFont(size=13),
                     text_color="#A0A0A0")
        category_label.pack(padx=20, pady=(15, 5), anchor="w")
        self.themed_labels.append((category_label, 'small'))
        self.category_var = ctk.StringVar(value="Select Category")
        self.category_combo = ctk.CTkOptionMenu(
            self.form_frame,
            values=list(self.CATEGORY_CONFIG.keys()),
            variable=self.category_var,
            height=45,
            corner_radius=8,
            font=ctk.CTkFont(size=14),
            command=self.update_goods_type
        )
        self.category_combo.pack(fill="x", padx=20, pady=5)
        self.category_combo.set("Select Category")

        # Goods Type Display
        self.goods_type_frame = ctk.CTkFrame(self.form_frame, fg_color="#4A4A4A",
                                             corner_radius=8, height=50)
        self.goods_type_frame.pack(fill="x", padx=20, pady=15)
        self.themed_frames.append((self.goods_type_frame, 'goods'))

        self.goods_type_label = ctk.CTkLabel(
            self.goods_type_frame,
            text="Goods Type: --",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#FFFFFF"
        )
        self.goods_type_label.pack(expand=True)
        self.themed_labels.append((self.goods_type_label, 'goods'))

        # Action Buttons
        btn_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=20)

        self.add_btn = ctk.CTkButton(
            btn_frame,
            text="➕ Add to Inventory",
            command=self.add_item,
            height=52,
            corner_radius=12,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color=self.colors['primary'],
            hover_color="#4F46E5",
            border_width=0
        )
        self.add_btn.pack(side="left", fill="both", expand=True, padx=(0, 12))

        self.clear_btn = ctk.CTkButton(
            btn_frame,
            text="✕ Clear",
            command=self.clear_form,
            height=52,
            corner_radius=12,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color="#4B5563",
            hover_color="#374151",
            border_width=0
        )
        self.clear_btn.pack(side="left", fill="both", expand=True, padx=(12, 0))

    def setup_inventory_table(self, parent):
        """Setup modern table with statistics"""

        # === SEARCH & FILTER BAR ===
        search_frame = ctk.CTkFrame(
            parent, 
            fg_color="#252535", 
            corner_radius=15, 
            height=80,
            border_width=1,
            border_color="#3F3F55"
        )
        search_frame.pack(fill="x", padx=25, pady=(25, 12))
        self.themed_frames.append((search_frame, 'form'))

        search_label = ctk.CTkLabel(
            search_frame,
            text="🔍 Search & Filter",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#4A90E2"
        )
        search_label.pack(side="left", padx=20, pady=15)
        self.themed_labels.append((search_label, 'title'))

        self.search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text="Search items by name, category, or type...",
            height=42,
            width=380,
            corner_radius=8,
            font=ctk.CTkFont(size=13)
        )
        self.search_entry.pack(side="left", padx=(10, 10), pady=16)
        self.search_entry.bind('<KeyRelease>', lambda e: self.filter_inventory())

        # Filter by goods type
        filter_label = ctk.CTkLabel(
            search_frame,
            text="Filter:",
            font=ctk.CTkFont(size=13),
            text_color="#A0A0A0"
        )
        filter_label.pack(side="left", padx=(20, 5), pady=15)
        self.themed_labels.append((filter_label, 'small'))

        self.filter_var = ctk.StringVar(value="All")
        self.filter_combo = ctk.CTkOptionMenu(
            search_frame,
            values=["All", "Dry", "Wet"],
            variable=self.filter_var,
            height=42,
            width=120,
            corner_radius=8,
            font=ctk.CTkFont(size=13),
            command=lambda x: self.filter_inventory()
        )
        self.filter_combo.pack(side="left", padx=5, pady=16)

        # Clear search button
        clear_search_btn = ctk.CTkButton(
            search_frame,
            text="✕ Clear",
            command=self.clear_search,
            height=42,
            width=95,
            corner_radius=8,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#6C757D",
            hover_color="#5A6268"
        )
        clear_search_btn.pack(side="left", padx=10, pady=16)

        # Top section - Table
        self.table_frame = ctk.CTkFrame(
            parent, 
            fg_color="#252535", 
            corner_radius=15,
            border_width=1,
            border_color="#3F3F55"
        )
        self.table_frame.pack(fill="both", expand=True, padx=25, pady=(12, 12))
        self.themed_frames.append((self.table_frame, 'form'))

        # Table title with count
        table_header = ctk.CTkFrame(self.table_frame, fg_color="transparent")
        table_header.pack(fill="x", padx=20, pady=(15, 10))

        inventory_title = ctk.CTkLabel(
            table_header,
            text="📋 Inventory Items",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#4A90E2"
        )
        inventory_title.pack(side="left")
        self.themed_labels.append((inventory_title, 'title'))

        self.item_count_label = ctk.CTkLabel(
            table_header,
            text="0 items",
            font=ctk.CTkFont(size=14),
            text_color="#A0A0A0"
        )
        self.item_count_label.pack(side="right")
        self.themed_labels.append((self.item_count_label, 'small'))

        # Treeview with modern styling
        style = ttk.Style()
        style.theme_use("clam")

        # Configure treeview colors
        style.configure("Treeview",
                        background="#2D2D2D",
                        foreground="#FFFFFF",
                        fieldbackground="#2D2D2D",
                        rowheight=35,
                        font=("Arial", 12))
        style.configure("Treeview.Heading",
                        background="#4A90E2",
                        foreground="#FFFFFF",
                        font=("Arial", 13, "bold"))
        style.map("Treeview",
                  background=[("selected", "#357ABD")])

        columns = ("Item", "Quantity", "Price", "Total", "Category", "Type")
        self.tree = ttk.Treeview(self.table_frame, columns=columns, show="headings", height=10)

        # Headings with sort functionality
        self.sort_reverse = {}
        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_by_column(c))
            self.sort_reverse[col] = False

        # Column widths
        self.tree.column("Item", width=180, minwidth=120)
        self.tree.column("Quantity", width=90, anchor="center")
        self.tree.column("Price", width=110, anchor="e")
        self.tree.column("Total", width=110, anchor="e")
        self.tree.column("Category", width=130)
        self.tree.column("Type", width=90, anchor="center")

        # Scrollbar
        scrollbar = ctk.CTkScrollbar(self.table_frame, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True, padx=(20, 0), pady=(0, 15))
        scrollbar.pack(side="right", fill="y", pady=(0, 15), padx=(0, 20))
        
        # Configure tags for low stock warning
        self.tree.tag_configure('low_stock', background='#FFEBEE')
        
        # Double-click to edit
        self.tree.bind('<Double-1>', lambda e: self.edit_item())

        # Action buttons below table
        table_actions = ctk.CTkFrame(self.table_frame, fg_color="transparent")
        table_actions.pack(fill="x", padx=20, pady=(0, 15))

        self.edit_btn = ctk.CTkButton(
            table_actions,
            text="✏️ Edit Selected",
            command=self.edit_item,
            height=40,
            corner_radius=8,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#3498DB",
            hover_color="#2980B9"
        )
        self.edit_btn.pack(side="left", padx=(0, 10))

        self.delete_btn = ctk.CTkButton(
            table_actions,
            text="🗑 Delete Selected",
            command=self.delete_item,
            height=40,
            corner_radius=8,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#E74C3C",
            hover_color="#C0392B"
        )
        self.delete_btn.pack(side="left")

        # Bottom section - Statistics Cards
        self.stats_frame = ctk.CTkFrame(
            parent, 
            fg_color="#252535", 
            corner_radius=15, 
            height=170,
            border_width=1,
            border_color="#3F3F55"
        )
        self.stats_frame.pack(fill="x", padx=25, pady=(12, 12))
        self.themed_frames.append((self.stats_frame, 'form'))

        stats_title = ctk.CTkLabel(
            self.stats_frame,
            text="📊 Quick Stats",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#4A90E2"
        )
        stats_title.pack(padx=20, pady=(15, 10), anchor="w")
        self.themed_labels.append((stats_title, 'title'))

        # Stats grid
        stats_grid = ctk.CTkFrame(self.stats_frame, fg_color="transparent")
        stats_grid.pack(fill="both", expand=True, padx=20, pady=10)

        self.stat_cards = {}
        self.stat_card_frames = []
        stats_config = [
            ("📦 Total Items", "total_items", "#4A90E2"),
            ("📊 Total Qty", "total_qty", "#2ECC71"),
            ("💰 Total Value", "total_value", "#F39C12"),
            ("🏜 Dry Goods", "dry_value", "#9B59B6"),
            ("💧 Wet Goods", "wet_value", "#3498DB"),
        ]

        for i, (label, key, color) in enumerate(stats_config):
            card = ctk.CTkFrame(
                stats_grid, 
                fg_color="#1E1E2E", 
                corner_radius=12,
                border_width=2,
                border_color="#3F3F55"
            )
            card.grid(row=0, column=i, padx=8, pady=5, sticky="nsew")
            stats_grid.grid_columnconfigure(i, weight=1)
            self.stat_card_frames.append(card)

            stat_label = ctk.CTkLabel(
                card,
                text=label,
                font=ctk.CTkFont(size=12),
                text_color="#A0A0A0"
            )
            stat_label.pack(pady=(10, 5))
            self.themed_labels.append((stat_label, 'small'))

            self.stat_cards[key] = ctk.CTkLabel(
                card,
                text="0",
                font=ctk.CTkFont(size=20, weight="bold"),
                text_color=color
            )
            self.stat_cards[key].pack(pady=(0, 12))

        # Action buttons
        action_frame = ctk.CTkFrame(parent, fg_color="transparent")
        action_frame.pack(fill="x", padx=20, pady=(0, 10))

        # Left side buttons
        left_buttons = ctk.CTkFrame(action_frame, fg_color="transparent")
        left_buttons.pack(side="left")

        self.save_btn = ctk.CTkButton(
            left_buttons,
            text="💾 Quick Save",
            command=self.quick_save,
            height=48,
            corner_radius=12,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.colors['info'],
            hover_color="#2563EB"
        )
        self.save_btn.pack(side="left", padx=(0, 10))

        self.export_btn = ctk.CTkButton(
            left_buttons,
            text="📤 Export",
            command=self.export_data,
            height=48,
            corner_radius=12,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.colors['success'],
            hover_color="#059669"
        )
        self.export_btn.pack(side="left", padx=(0, 10))

        self.import_btn = ctk.CTkButton(
            left_buttons,
            text="📥 Import",
            command=self.import_data,
            height=48,
            corner_radius=12,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.colors['secondary'],
            hover_color="#7C3AED"
        )
        self.import_btn.pack(side="left", padx=(0, 10))

        self.games_btn = ctk.CTkButton(
            left_buttons,
            text="🎮 Games",
            command=self.open_games_menu,
            height=48,
            corner_radius=12,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#F59E0B",
            hover_color="#D97706"
        )
        self.games_btn.pack(side="left")

        # Right side buttons
        self.exit_btn = ctk.CTkButton(
            action_frame,
            text="🚪 Exit",
            command=self.on_closing,
            height=48,
            corner_radius=12,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#4B5563",
            hover_color="#374151"
        )
        self.exit_btn.pack(side="right")

        # === STATUS BAR ===
        self.status_frame = ctk.CTkFrame(
            parent, 
            fg_color="#252535", 
            corner_radius=12, 
            height=48,
            border_width=1,
            border_color="#3F3F55"
        )
        self.status_frame.pack(fill="x", padx=25, pady=(12, 25))
        self.themed_frames.append((self.status_frame, 'form'))

        self.status_label = ctk.CTkLabel(
            self.status_frame,
            text="Ready - Add items to get started!",
            font=ctk.CTkFont(size=12),
            text_color="#A0A0A0"
        )
        self.status_label.pack(side="left", padx=20, pady=12)
        self.themed_labels.append((self.status_label, 'small'))

    def update_goods_type(self, value=None):
        """Update goods type with color coding"""
        category = self.category_var.get()
        if category in self.CATEGORY_CONFIG:
            goods_type = self.CATEGORY_CONFIG[category]
            self.goods_type_label.configure(text=f"Goods Type: {goods_type}")

            # Update color and track in themed_frames for theme consistency
            if goods_type == "Dry":
                self.goods_type_frame.configure(fg_color=self.colors['success'])
                # Update the themed_frames entry for this frame
                for i, (frame, ftype) in enumerate(self.themed_frames):
                    if frame == self.goods_type_frame:
                        self.themed_frames[i] = (self.goods_type_frame, 'goods_dry')
                        break
            else:
                self.goods_type_frame.configure(fg_color=self.colors['info'])
                # Update the themed_frames entry for this frame
                for i, (frame, ftype) in enumerate(self.themed_frames):
                    if frame == self.goods_type_frame:
                        self.themed_frames[i] = (self.goods_type_frame, 'goods_wet')
                        break
        else:
            self.goods_type_label.configure(text="Goods Type: --")
            self.goods_type_frame.configure(fg_color="#3F3F55")
            # Reset to default goods type
            for i, (frame, ftype) in enumerate(self.themed_frames):
                if frame == self.goods_type_frame:
                    self.themed_frames[i] = (self.goods_type_frame, 'goods')
                    break

    def add_item(self):
        """Add item with validation and animations"""
        name = self.item_name_entry.get().strip()
        quantity_str = self.quantity_entry.get().strip()
        price_str = self.price_entry.get().strip()
        category = self.category_var.get()

        # Validation
        if not name:
            self.show_error("Please enter an item name!")
            return

        if category == "Select Category":
            self.show_error("Please select a category!")
            return

        try:
            quantity = int(quantity_str)
            if quantity < 0:
                raise ValueError()
        except:
            self.show_error("Please enter a valid positive quantity!")
            return

        try:
            price = float(price_str)
            if price < 0:
                raise ValueError()
        except:
            self.show_error("Please enter a valid positive price!")
            return

        # Calculate and add
        total_value = quantity * price
        goods_type = self.CATEGORY_CONFIG[category]

        item = {
            'name': name,
            'quantity': quantity,
            'price': price,
            'total_value': total_value,
            'category': category,
            'goods_type': goods_type,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        self.inventory.append(item)

        # Refresh table
        self.refresh_table()
        self.update_summary()
        self.clear_form()
        self.auto_save()
        self.show_success(f"✓ {name} added successfully!")
    
    def edit_item(self):
        """Edit selected item"""
        selected = self.tree.selection()
        if not selected:
            self.show_error("Please select an item to edit!")
            return
        
        # Get the actual item from inventory
        item_values = self.tree.item(selected[0])['values']
        item_name = item_values[0]
        
        # Find the item in inventory
        item = None
        item_index = None
        for idx, inv_item in enumerate(self.inventory):
            if inv_item['name'] == item_name and inv_item['quantity'] == item_values[1]:
                item = inv_item
                item_index = idx
                break
        
        if not item:
            self.show_error("Item not found!")
            return
        
        # Populate form with item data
        self.item_name_entry.delete(0, 'end')
        self.item_name_entry.insert(0, item['name'])
        self.quantity_entry.delete(0, 'end')
        self.quantity_entry.insert(0, str(item['quantity']))
        self.price_entry.delete(0, 'end')
        self.price_entry.insert(0, str(item['price']))
        self.category_combo.set(item['category'])
        self.update_goods_type()
        
        # Delete the old item
        self.inventory.pop(item_index)
        self.refresh_table()
        self.update_summary()
        
        # Focus on name entry
        self.item_name_entry.focus()
        self.item_name_entry.select_range(0, 'end')
        self.update_status("Editing item - modify and click 'Add to Inventory' to save changes")

    def delete_item(self):
        """Delete selected item"""
        selected = self.tree.selection()
        if not selected:
            self.show_error("Please select an item to delete!")
            return

        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this item?"):
            # Get item details
            item_values = self.tree.item(selected[0])['values']
            item_name = item_values[0]
            item_qty = item_values[1]
            
            # Find and remove from inventory
            for idx, item in enumerate(self.inventory):
                if item['name'] == item_name and item['quantity'] == item_qty:
                    self.inventory.pop(idx)
                    break
            
            self.refresh_table()
            self.update_summary()
            self.auto_save()
            self.show_success("Item deleted successfully!")
    
    def filter_inventory(self):
        """Filter inventory based on search and filter criteria"""
        search_text = self.search_entry.get().lower()
        filter_type = self.filter_var.get()
        
        # Clear current tree
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Filter and display
        count = 0
        low_stock_count = 0
        for item in self.inventory:
            # Apply search filter
            if search_text and search_text not in item['name'].lower() and \
               search_text not in item['category'].lower() and \
               search_text not in item['goods_type'].lower():
                continue
            
            # Apply type filter
            if filter_type != "All" and item['goods_type'] != filter_type:
                continue
            
            # Add to tree with low stock highlighting
            tags = ()
            if item['quantity'] < 5:
                tags = ('low_stock',)
                low_stock_count += 1
            
            self.tree.insert("", "end", values=(
                item['name'], item['quantity'], f"${item['price']:.2f}",
                f"${item['total_value']:.2f}", item['category'], item['goods_type']
            ), tags=tags)
            count += 1
        
        status_msg = f"Showing {count} of {len(self.inventory)} items"
        if low_stock_count > 0:
            status_msg += f" | ⚠️ {low_stock_count} low stock"
        self.update_status(status_msg)
    
    def clear_search(self):
        """Clear search and filters"""
        self.search_entry.delete(0, 'end')
        self.filter_var.set("All")
        self.refresh_table()
        self.update_status("Search cleared")
    
    def sort_by_column(self, col):
        """Sort treeview by column"""
        # Get all items
        items = [(self.tree.set(item, col), item) for item in self.tree.get_children('')]
        
        # Determine sort order
        reverse = self.sort_reverse[col]
        
        # Sort based on column type
        if col in ["Quantity"]:
            items.sort(key=lambda x: int(x[0]), reverse=reverse)
        elif col in ["Price", "Total"]:
            # Remove $ and , for sorting
            items.sort(key=lambda x: float(x[0].replace('$', '').replace(',', '')), reverse=reverse)
        else:
            items.sort(key=lambda x: x[0].lower(), reverse=reverse)
        
        # Rearrange items
        for index, (val, item) in enumerate(items):
            self.tree.move(item, '', index)
        
        # Toggle sort order
        self.sort_reverse[col] = not reverse
        
        # Update heading to show sort direction
        for column in self.tree['columns']:
            if column == col:
                symbol = " ▼" if reverse else " ▲"
                self.tree.heading(column, text=column + symbol)
            else:
                self.tree.heading(column, text=column)
        
        self.update_status(f"Sorted by {col} {'descending' if reverse else 'ascending'}")
    
    def refresh_table(self):
        """Refresh the table display"""
        # Clear tree
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Re-populate with low stock highlighting
        low_stock_count = 0
        for item in self.inventory:
            tags = ()
            if item['quantity'] < 5:
                tags = ('low_stock',)
                low_stock_count += 1
            
            self.tree.insert("", "end", values=(
                item['name'], item['quantity'], f"${item['price']:.2f}",
                f"${item['total_value']:.2f}", item['category'], item['goods_type']
            ), tags=tags)
        
        status_msg = f"Displaying {len(self.inventory)} items"
        if low_stock_count > 0:
            status_msg += f" | ⚠️ {low_stock_count} low stock items"
        self.update_status(status_msg)
    
    def auto_save(self):
        """Auto-save inventory data"""
        try:
            with open(self.auto_save_file, 'w') as f:
                json.dump(self.inventory, f, indent=2)
            self.update_status(f"Auto-saved at {datetime.now().strftime('%H:%M:%S')}")
        except Exception as e:
            self.update_status(f"Auto-save failed: {str(e)}")
    
    def load_autosave(self):
        """Load auto-saved data on startup"""
        if os.path.exists(self.auto_save_file):
            try:
                with open(self.auto_save_file, 'r') as f:
                    self.inventory = json.load(f)
            except Exception as e:
                messagebox.showwarning("Load Warning", f"Could not load auto-save: {str(e)}")
    
    def quick_save(self):
        """Quick save with feedback"""
        self.auto_save()
        self.show_success(f"💾 Saved {len(self.inventory)} items!")
    
    def on_closing(self):
        """Handle window close event"""
        if self.inventory:
            if messagebox.askyesno("Exit", "Do you want to save before exiting?"):
                self.auto_save()
        self.root.quit()
    
    def update_status(self, message):
        """Update status bar message"""
        self.status_label.configure(text=message)
        self.root.after(5000, lambda: self.status_label.configure(
            text=f"Ready | Last saved: {datetime.now().strftime('%H:%M:%S')}"
        ))

    def clear_form(self):
        """Clear input fields"""
        self.item_name_entry.delete(0, 'end')
        self.quantity_entry.delete(0, 'end')
        self.price_entry.delete(0, 'end')
        self.category_combo.set("Select Category")
        self.update_goods_type()
        self.item_name_entry.focus()
        self.update_status("Form cleared")

    def update_summary(self):
        """Update statistics cards"""
        total_items = len(self.inventory)
        total_qty = sum(item['quantity'] for item in self.inventory)
        total_value = sum(item['total_value'] for item in self.inventory)
        dry_value = sum(item['total_value'] for item in self.inventory if item['goods_type'] == 'Dry')
        wet_value = sum(item['total_value'] for item in self.inventory if item['goods_type'] == 'Wet')

        self.stat_cards['total_items'].configure(text=str(total_items))
        self.stat_cards['total_qty'].configure(text=str(total_qty))
        self.stat_cards['total_value'].configure(text=f"${total_value:,.2f}")
        self.stat_cards['dry_value'].configure(text=f"${dry_value:,.2f}")
        self.stat_cards['wet_value'].configure(text=f"${wet_value:,.2f}")
        self.item_count_label.configure(text=f"{total_items} items")

    def toggle_theme(self):
        """Toggle dark/light theme"""
        current = ctk.get_appearance_mode()
        if current.lower() == "dark":
            ctk.set_appearance_mode("light")
            self.theme_switch.configure(text="☀️ Light")
            for frame, frame_type in self.themed_frames:
                if frame_type == 'panel':
                    frame.configure(fg_color="#F0F0F5")
                elif frame_type == 'form':
                    frame.configure(fg_color="#FAFAFA")
                elif frame_type == 'goods':
                    frame.configure(fg_color="#E5E5EA")
                elif frame_type == 'goods_dry':
                    frame.configure(fg_color="#10B981")
                elif frame_type == 'goods_wet':
                    frame.configure(fg_color="#3B82F6")
            # Update stat card frames
            for card in self.stat_card_frames:
                card.configure(fg_color="#FFFFFF", border_color="#D1D5DB")
            # Update text colors for light mode
            for label, label_type in self.themed_labels:
                if label_type == 'title':
                    label.configure(text_color="#4338CA")
                elif label_type == 'small':
                    label.configure(text_color="#6B7280")
                elif label_type == 'goods':
                    label.configure(text_color="#111827")
            # Update treeview style
            style = ttk.Style()
            style.configure("Treeview",
                          background="#FFFFFF",
                          foreground="#111827",
                          fieldbackground="#FFFFFF")
            style.configure("Treeview.Heading",
                          background="#6366F1",
                          foreground="#FFFFFF")
        else:
            ctk.set_appearance_mode("dark")
            self.theme_switch.configure(text="🌙 Dark")
            # Update frame colors for dark mode
            for frame, frame_type in self.themed_frames:
                if frame_type == 'panel':
                    frame.configure(fg_color="#252535")
                elif frame_type == 'form':
                    frame.configure(fg_color="#2A2A3E")
                elif frame_type == 'goods':
                    frame.configure(fg_color="#3F3F55")
                elif frame_type == 'goods_dry':
                    frame.configure(fg_color="#10B981")  # Emerald for Dry
                elif frame_type == 'goods_wet':
                    frame.configure(fg_color="#3B82F6")  # Blue for Wet
            # Update stat card frames
            for card in self.stat_card_frames:
                card.configure(fg_color="#1E1E2E", border_color="#3F3F55")
            # Update text colors for dark mode
            for label, label_type in self.themed_labels:
                if label_type == 'title':
                    label.configure(text_color="#818CF8")  # Light indigo for titles
                elif label_type == 'small':
                    label.configure(text_color="#A0A0A0")  # Light gray for small text
                elif label_type == 'goods':
                    label.configure(text_color="#F3F4F6")  # Off-white for goods type
            # Update treeview style
            style = ttk.Style()
            style.configure("Treeview",
                          background="#2A2A3E",
                          foreground="#F3F4F6",
                          fieldbackground="#2A2A3E")
            style.configure("Treeview.Heading",
                          background="#6366F1",
                          foreground="#FFFFFF")

    def show_success(self, message):
        """Show success notification"""
        toast = ctk.CTkToplevel(self.root)
        toast.title("Success")
        toast.geometry("300x100")
        toast.resizable(False, False)
        toast.attributes('-topmost', True)

        ctk.CTkLabel(
            toast,
            text=message,
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#27AE60"
        ).pack(expand=True)

        toast.after(2000, toast.destroy)

    def show_error(self, message):
        """Show error notification"""
        messagebox.showerror("Error", message)

    def open_games_menu(self):
        """Open games selection menu"""
        games_window = ctk.CTkToplevel(self.root)
        games_window.title("🎮 Games Menu")
        games_window.geometry("400x300")
        games_window.resizable(False, False)
        games_window.configure(fg_color="#1E1E2E")
        games_window.attributes('-topmost', True)
        
        # Center window on parent
        games_window.transient(self.root)
        games_window.grab_set()
        
        # Header
        header = ctk.CTkLabel(
            games_window,
            text="🎮 Select a Game",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#F59E0B"
        )
        header.pack(pady=(20, 10))
        
        subtitle = ctk.CTkLabel(
            games_window,
            text="Choose a game to play",
            font=ctk.CTkFont(size=12),
            text_color="#A0A0A0"
        )
        subtitle.pack(pady=(0, 20))
        
        # Games frame
        games_frame = ctk.CTkFrame(games_window, fg_color="transparent")
        games_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # Block Blast button
        ctk.CTkButton(
            games_frame,
            text="🧱 Block Blast",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=50,
            corner_radius=10,
            fg_color="#EF4444",
            hover_color="#DC2626",
            command=lambda: self.launch_game("block_blast", games_window)
        ).pack(fill="x", pady=8)
        
        # Sudoku button
        ctk.CTkButton(
            games_frame,
            text="🔢 Sudoku",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=50,
            corner_radius=10,
            fg_color="#10B981",
            hover_color="#059669",
            command=lambda: self.launch_game("sudoku", games_window)
        ).pack(fill="x", pady=8)
        
        # Sokoban button
        ctk.CTkButton(
            games_frame,
            text="📦 Sokoban",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=50,
            corner_radius=10,
            fg_color="#3B82F6",
            hover_color="#2563EB",
            command=lambda: self.launch_game("sokoban", games_window)
        ).pack(fill="x", pady=8)
        
        # Cancel button
        ctk.CTkButton(
            games_frame,
            text="✕ Close",
            font=ctk.CTkFont(size=12),
            height=40,
            corner_radius=8,
            fg_color="#6C757D",
            hover_color="#5A6268",
            command=games_window.destroy
        ).pack(fill="x", pady=(15, 0))

    def launch_game(self, game_name: str, window):
        """Launch selected game"""
        import subprocess
        import sys
        
        window.destroy()
        
        try:
            if game_name == "block_blast":
                from block_blast import main as block_blast_main
                block_blast_main()
            elif game_name == "sudoku":
                from sudoku_game import main as sudoku_main
                sudoku_main()
            elif game_name == "sokoban":
                from sokoban_game import main as sokoban_main
                sokoban_main()
        except Exception as e:
            self.show_error(f"Error launching {game_name}: {str(e)}")

    def export_data(self):
        """Export to JSON"""
        if not self.inventory:
            self.show_error("No data to export!")
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            initialfile=f"inventory_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        if filename:
            try:
                with open(filename, 'w') as f:
                    json.dump(self.inventory, f, indent=2)
                self.show_success(f"Exported {len(self.inventory)} items successfully!")
                self.update_status(f"Exported to {os.path.basename(filename)}")
            except Exception as e:
                self.show_error(f"Export failed: {str(e)}")

    def import_data(self):
        """Import from JSON"""
        filename = filedialog.askopenfilename(
            title="Select Inventory File",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if not filename:
            return

        try:
            with open(filename, 'r') as f:
                data = json.load(f)

            if not isinstance(data, list):
                raise ValueError("Invalid file format")

            if self.inventory:
                response = messagebox.askyesnocancel(
                    "Import Data",
                    f"Current inventory has {len(self.inventory)} items.\n\n" +
                    "Yes: Merge with current data\n" +
                    "No: Replace current data\n" +
                    "Cancel: Abort import"
                )
                
                if response is None:  # Cancel
                    return
                elif response:  # Yes - Merge
                    self.inventory.extend(data)
                else:  # No - Replace
                    self.inventory = data
            else:
                self.inventory = data

            self.refresh_table()
            self.update_summary()
            self.auto_save()
            self.show_success(f"Imported {len(data)} items successfully!")
            self.update_status(f"Imported from {os.path.basename(filename)}")
        except Exception as e:
            self.show_error(f"Import failed: {str(e)}")


def main():
    app = ctk.CTk()
    inventory_app = ModernInventoryApp(app)
    app.mainloop()


if __name__ == "__main__":
    main()