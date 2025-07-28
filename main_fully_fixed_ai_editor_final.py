"""
Enhanced VS Code-like Modern File Editor
A comprehensive desktop IDE built with Python and Tkinter
Features: File Explorer, Integrated Terminal, Advanced UI
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, font
import os
import re
import subprocess
import threading
import queue
from pathlib import Path
import json
import sys
from datetime import datetime
import tkinter.simpledialog
# Add Gemini import
from gemini_ai_assistant import ask_gemini

class VSCodeEditor:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("VS Code Editor")
        self.root.geometry("1400x900")
        self.root.minsize(1000, 700)
        
        # Application state
        self.current_theme = "dark"
        self.open_files = {}  # {tab_id: file_info}
        self.tab_counter = 0
        self.recent_files = []
        self.search_window = None
        self.current_directory = None
        self.terminal_process = None
        self.terminal_queue = queue.Queue()
        
        # UI state
        self.sidebar_visible = True
        self.terminal_visible = True
        self.ai_assistant_visible = True
        
        # Initialize UI components
        self.setup_styles()
        self.create_menu()
        self.create_toolbar()
        self.create_status_bar()  # <-- Move this up before main layout
        self.create_main_layout()
        self.setup_keyboard_shortcuts()
        
        # Load recent files
        self.load_recent_files()
        
        # Create initial tab
        self.new_file()
        
        # Apply initial theme
        self.apply_theme()
        
        # Start terminal output monitoring
        self.monitor_terminal_output()
        
    def setup_styles(self):
        """Configure ttk styles for modern appearance"""
        self.style = ttk.Style()
        
        # Dark theme colors
        self.dark_colors = {
            'bg': '#1e1e1e',
            'fg': '#d4d4d4',
            'select_bg': '#264f78',
            'select_fg': '#ffffff',
            'tab_bg': '#2d2d30',
            'tab_fg': '#cccccc',
            'tab_active_bg': '#1e1e1e',
            'tab_active_fg': '#ffffff',
            'menu_bg': '#2d2d30',
            'menu_fg': '#cccccc',
            'status_bg': '#007acc',
            'status_fg': '#ffffff',
            'sidebar_bg': '#252526',
            'sidebar_fg': '#cccccc',
            'terminal_bg': '#1e1e1e',
            'terminal_fg': '#d4d4d4'
        }
        
        # Light theme colors
        self.light_colors = {
            'bg': '#ffffff',
            'fg': '#000000',
            'select_bg': '#0078d4',
            'select_fg': '#ffffff',
            'tab_bg': '#f3f3f3',
            'tab_fg': '#424242',
            'tab_active_bg': '#ffffff',
            'tab_active_fg': '#000000',
            'menu_bg': '#f0f0f0',
            'menu_fg': '#000000',
            'status_bg': '#0078d4',
            'status_fg': '#ffffff',
            'sidebar_bg': '#f8f8f8',
            'sidebar_fg': '#000000',
            'terminal_bg': '#ffffff',
            'terminal_fg': '#000000'
        }
        
    def create_menu(self):
        """Create the main menu bar"""
        self.menubar = tk.Menu(self.root)
        self.root.config(menu=self.menubar)
        
        # File menu
        file_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="New File", command=self.new_file, accelerator="Ctrl+N")
        file_menu.add_command(label="Open File", command=self.open_file, accelerator="Ctrl+O")
        file_menu.add_command(label="Open Folder", command=self.open_folder, accelerator="Ctrl+Shift+O")
        file_menu.add_separator()
        
        # Recent files submenu
        self.recent_menu = tk.Menu(file_menu, tearoff=0)
        file_menu.add_cascade(label="Recent Files", menu=self.recent_menu)
        self.update_recent_menu()
        
        file_menu.add_separator()
        file_menu.add_command(label="Save", command=self.save_file, accelerator="Ctrl+S")
        file_menu.add_command(label="Save As", command=self.save_as_file, accelerator="Ctrl+Shift+S")
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.quit_app, accelerator="Ctrl+Q")
        
        # Edit menu
        edit_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="Edit", menu=edit_menu)
        edit_menu.add_command(label="Find", command=self.show_search, accelerator="Ctrl+F")
        edit_menu.add_command(label="Replace", command=self.show_replace, accelerator="Ctrl+H")
        
        # View menu
        view_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Toggle Sidebar", command=self.toggle_sidebar, accelerator="Ctrl+B")
        view_menu.add_command(label="Toggle Terminal", command=self.toggle_terminal, accelerator="Ctrl+`")
        view_menu.add_command(label="Toggle AI Assistant", command=self.toggle_ai_assistant, accelerator="Ctrl+Shift+A")
        
        # Terminal menu
        terminal_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="Terminal", menu=terminal_menu)
        terminal_menu.add_command(label="New Terminal", command=self.new_terminal)
        terminal_menu.add_command(label="Clear Terminal", command=self.clear_terminal)
        terminal_menu.add_command(label="Kill Process", command=self.kill_terminal_process)
        
    def create_toolbar(self):
        """Create toolbar with common actions"""
        self.toolbar = ttk.Frame(self.root)
        self.toolbar.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)
        
        # File operations
        ttk.Button(self.toolbar, text="New", command=self.new_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="Open", command=self.open_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="Save", command=self.save_file).pack(side=tk.LEFT, padx=2)
        
        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        # Folder operations
        ttk.Button(self.toolbar, text="Open Folder", command=self.open_folder).pack(side=tk.LEFT, padx=2)
        
        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        # Search
        ttk.Button(self.toolbar, text="Find", command=self.show_search).pack(side=tk.LEFT, padx=2)
        
        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        # View toggles
        ttk.Button(self.toolbar, text="Sidebar", command=self.toggle_sidebar).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="Terminal", command=self.toggle_terminal).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar, text="👤 AI", command=self.toggle_ai_assistant).pack(side=tk.LEFT, padx=2)
        
        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        ttk.Button(self.toolbar, text="Dark/Light", command=self.toggle_theme).pack(side=tk.LEFT, padx=2)
        
    def create_main_layout(self):
        """Create the main editor layout with sidebar, AI assistant, and terminal"""
        # Main container with PanedWindow for resizable panes
        self.main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        self.main_paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create left sidebar (file explorer)
        self.create_sidebar()
        
        # Create center pane for editor and terminal
        self.center_paned = ttk.PanedWindow(self.main_paned, orient=tk.VERTICAL)
        self.main_paned.add(self.center_paned, weight=2)
        
        # Create editor area
        self.create_editor_area()
        
        # Create terminal
        self.create_terminal()
        
        # Create AI assistant sidebar
        self.create_ai_assistant()
        
    def create_sidebar(self):
        """Create the file explorer sidebar"""
        self.sidebar_frame = ttk.Frame(self.main_paned, width=250)
        self.main_paned.add(self.sidebar_frame, weight=1)
        
        # Sidebar header
        sidebar_header = ttk.Frame(self.sidebar_frame)
        sidebar_header.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(sidebar_header, text="EXPLORER", font=('Arial', 9, 'bold')).pack(side=tk.LEFT)
        
        # Refresh button
        ttk.Button(sidebar_header, text="↻", width=3, command=self.refresh_file_list).pack(side=tk.RIGHT)
        
        # Folder selection
        folder_frame = ttk.Frame(self.sidebar_frame)
        folder_frame.pack(fill=tk.X, padx=5, pady=2)
        
        ttk.Button(folder_frame, text="Open Folder", command=self.open_folder).pack(fill=tk.X)
        
        # Current folder label
        self.current_folder_label = ttk.Label(self.sidebar_frame, text="No folder selected", 
                                            font=('Arial', 8), foreground='gray')
        self.current_folder_label.pack(fill=tk.X, padx=5, pady=2)
        
        # File list
        list_frame = ttk.Frame(self.sidebar_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Scrollable file list
        self.file_listbox = tk.Listbox(list_frame, font=('Consolas', 9))
        scrollbar_files = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.file_listbox.yview)
        self.file_listbox.config(yscrollcommand=scrollbar_files.set)
        
        scrollbar_files.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_listbox.pack(fill=tk.BOTH, expand=True)
        
        # Bind events
        self.file_listbox.bind('<Double-Button-1>', self.on_file_double_click)
        self.file_listbox.bind('<Button-3>', self.show_file_context_menu)  # Right click
        
    def create_editor_area(self):
        """Create the main editor area with tabs"""
        self.editor_frame = ttk.Frame(self.center_paned)
        self.center_paned.add(self.editor_frame, weight=2)
        
        # Breadcrumb navigation
        self.breadcrumb_frame = ttk.Frame(self.editor_frame)
        self.breadcrumb_frame.pack(fill=tk.X, padx=5, pady=2)
        
        self.breadcrumb_label = ttk.Label(self.breadcrumb_frame, text="", font=('Arial', 8))
        self.breadcrumb_label.pack(side=tk.LEFT)
        
        # Notebook for tabs
        self.notebook = ttk.Notebook(self.editor_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)
        
    def create_terminal(self):
        """Create the integrated terminal"""
        self.terminal_frame = ttk.Frame(self.center_paned)
        self.center_paned.add(self.terminal_frame, weight=1)
        
        # Terminal header
        terminal_header = ttk.Frame(self.terminal_frame)
        terminal_header.pack(fill=tk.X, padx=5, pady=2)
        
        ttk.Label(terminal_header, text="TERMINAL", font=('Arial', 9, 'bold')).pack(side=tk.LEFT)
        
        # Terminal controls
        controls_frame = ttk.Frame(terminal_header)
        controls_frame.pack(side=tk.RIGHT)
        
        ttk.Button(controls_frame, text="Clear", command=self.clear_terminal).pack(side=tk.LEFT, padx=2)
        ttk.Button(controls_frame, text="Kill", command=self.kill_terminal_process).pack(side=tk.LEFT, padx=2)
        
        # Terminal output area
        terminal_content = ttk.Frame(self.terminal_frame)
        terminal_content.pack(fill=tk.BOTH, expand=True, padx=5, pady=2)
        
        # Terminal text widget with scrollbar
        self.terminal_text = tk.Text(
            terminal_content,
            wrap=tk.WORD,
            font=('Consolas', 9),
            height=10,
            state=tk.DISABLED
        )
        
        terminal_scrollbar = ttk.Scrollbar(terminal_content, orient=tk.VERTICAL, 
                                         command=self.terminal_text.yview)
        self.terminal_text.config(yscrollcommand=terminal_scrollbar.set)
        
        terminal_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.terminal_text.pack(fill=tk.BOTH, expand=True)
        
        # Terminal input
        input_frame = ttk.Frame(self.terminal_frame)
        input_frame.pack(fill=tk.X, padx=5, pady=2)
        
        ttk.Label(input_frame, text="$", font=('Consolas', 9, 'bold')).pack(side=tk.LEFT, padx=(0, 5))
        
        self.terminal_input = ttk.Entry(input_frame, font=('Consolas', 9))
        self.terminal_input.pack(fill=tk.X, expand=True)
        self.terminal_input.bind('<Return>', self.execute_terminal_command)
        
        # Initialize terminal
        self.new_terminal()
        
    def create_ai_assistant(self):
        """Create the AI assistant sidebar"""
        self.ai_frame = ttk.Frame(self.main_paned, width=350)
        self.main_paned.add(self.ai_frame, weight=1)
        
        # AI Assistant header
        ai_header = ttk.Frame(self.ai_frame)
        ai_header.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(ai_header, text="🤖 AI COPILOT", font=('Arial', 9, 'bold')).pack(side=tk.LEFT)
        
        # Clear conversation button
        ttk.Button(ai_header, text="🗑️", width=3, command=self.clear_ai_conversation).pack(side=tk.RIGHT)
        
        # AI conversation area
        conversation_frame = ttk.Frame(self.ai_frame)
        conversation_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=2)
        
        # Scrollable conversation history
        self.ai_conversation = tk.Text(
            conversation_frame,
            wrap=tk.WORD,
            font=('Consolas', 9),
            state=tk.DISABLED,
            height=20
        )
        
        ai_scrollbar = ttk.Scrollbar(conversation_frame, orient=tk.VERTICAL, 
                                command=self.ai_conversation.yview)
        self.ai_conversation.config(yscrollcommand=ai_scrollbar.set)
        
        ai_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.ai_conversation.pack(fill=tk.BOTH, expand=True)
        
        # Input area
        input_frame = ttk.Frame(self.ai_frame)
        input_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Input label
        ttk.Label(input_frame, text="Ask AI:", font=('Arial', 8)).pack(anchor=tk.W)
        
        # Multi-line input
        input_container = ttk.Frame(input_frame)
        input_container.pack(fill=tk.X, pady=2)
        
        self.ai_input = tk.Text(
            input_container,
            height=3,
            font=('Consolas', 9),
            wrap=tk.WORD
        )
        
        input_scrollbar = ttk.Scrollbar(input_container, orient=tk.VERTICAL,
                                   command=self.ai_input.yview)
        self.ai_input.config(yscrollcommand=input_scrollbar.set)
        
        input_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.ai_input.pack(fill=tk.BOTH, expand=True)
        
        # Button frame
        button_frame = ttk.Frame(input_frame)
        button_frame.pack(fill=tk.X, pady=2)
        
        self.send_button = ttk.Button(button_frame, text="Send", command=self.send_ai_query)
        self.send_button.pack(side=tk.RIGHT, padx=2)
        
        ttk.Button(button_frame, text="Copy Last", command=self.copy_last_response).pack(side=tk.RIGHT, padx=2)
        
        # Status label
        self.ai_status = ttk.Label(input_frame, text="AI Assistant Ready", font=('Arial', 8))
        self.ai_status.pack(anchor=tk.W, pady=2)
        
        # Bind events
        self.ai_input.bind('<Control-Return>', lambda e: self.send_ai_query())
        self.ai_input.bind('<Shift-Return>', lambda e: self.send_ai_query())
        
        # Initialize with welcome message
        self.add_ai_message("AI", "👋 Hello! I'm your AI coding assistant. I can help you with:\n\n• Python syntax and best practices\n• Code debugging and optimization\n• Explaining code snippets\n• Writing functions and classes\n• General programming questions\n\nJust type your question and press Send or Ctrl+Enter!")
        
        # Store last response for copying
        self.last_ai_response = ""

    def toggle_ai_assistant(self):
        """Toggle AI assistant visibility"""
        if self.ai_assistant_visible:
            self.main_paned.forget(self.ai_frame)
            self.ai_assistant_visible = False
        else:
            self.main_paned.add(self.ai_frame, weight=1)
            self.ai_assistant_visible = True

    def send_ai_query(self):
        """Send query to AI assistant"""
        query = self.ai_input.get("1.0", tk.END).strip()
        if not query:
            return
        # Clear input
        self.ai_input.delete("1.0", tk.END)
        # Add user message
        self.add_ai_message("You", query)
        # Show thinking indicator
        self.ai_status.config(text="🤔 AI is thinking...")
        self.send_button.config(state=tk.DISABLED)
        # Use Gemini API for real response
        self.process_ai_query(query)

    def process_ai_query(self, query):
        """Process AI query using Gemini API"""
        def run_gemini():
            response = ask_gemini(query)
            self.root.after(0, self.handle_ai_response, response)
        threading.Thread(target=run_gemini, daemon=True).start()

    def handle_ai_response(self, response):
        """Handle AI response in main thread"""
        self.add_ai_message("AI", response)
        self.last_ai_response = response
        self.ai_status.config(text="AI Assistant Ready")
        self.send_button.config(state=tk.NORMAL)

    def add_ai_message(self, sender, message):
        """Add message to AI conversation"""
        self.ai_conversation.config(state=tk.NORMAL)
        # Add timestamp
        timestamp = datetime.now().strftime("%H:%M")
        # Add sender header
        if sender == "You":
            header = f"\n👤 You ({timestamp}):\n"
            self.ai_conversation.insert(tk.END, header)
            self.ai_conversation.tag_add("user_header", f"end-{len(header)}c", "end-1c")
        else:
            header = f"\n🤖 AI Assistant ({timestamp}):\n"
            self.ai_conversation.insert(tk.END, header)
            self.ai_conversation.tag_add("ai_header", f"end-{len(header)}c", "end-1c")
        # Add message content
        self.ai_conversation.insert(tk.END, message + "\n")
        # Apply formatting
        self.format_ai_message()
        self.ai_conversation.see(tk.END)
        self.ai_conversation.config(state=tk.DISABLED)

    def format_ai_message(self):
        """Apply formatting to AI conversation: code blocks, bold, italic, bullets"""
        content = self.ai_conversation.get("1.0", tk.END)
        import re
        # Clear previous tags
        for tag in ["code_block", "bold", "italic", "bullet"]:
            self.ai_conversation.tag_remove(tag, "1.0", tk.END)
        # Code blocks (```python ... ``` or ``` ... ```)
        code_pattern = r'```(?:python)?\\n(.*?)\\n```'
        for match in re.finditer(code_pattern, content, re.DOTALL):
            start_pos = match.start(1)
            end_pos = match.end(1)
            start_idx = f"1.0+{start_pos}c"
            end_idx = f"1.0+{end_pos}c"
            self.ai_conversation.tag_add("code_block", start_idx, end_idx)
        # Bold (**text**)
        for match in re.finditer(r'\\*\\*(.+?)\\*\\*', content):
            start_pos = match.start(1)
            end_pos = match.end(1)
            start_idx = f"1.0+{start_pos}c"
            end_idx = f"1.0+{end_pos}c"
            self.ai_conversation.tag_add("bold", start_idx, end_idx)
        # Italic (*text* or _text_)
        for match in re.finditer(r'(?:\\*|_)([^\\*_]+?)(?:\\*|_)', content):
            start_pos = match.start(1)
            end_pos = match.end(1)
            start_idx = f"1.0+{start_pos}c"
            end_idx = f"1.0+{end_pos}c"
            self.ai_conversation.tag_add("italic", start_idx, end_idx)
        # Bullets (lines starting with • or -)
        for match in re.finditer(r'^(\\s*[•\-] .+)$', content, re.MULTILINE):
            start_pos = match.start(1)
            end_pos = match.end(1)
            start_idx = f"1.0+{start_pos}c"
            end_idx = f"1.0+{end_pos}c"
            self.ai_conversation.tag_add("bullet", start_idx, end_idx)
        # Tag configs (call once)
        self.ai_conversation.tag_configure("code_block", background="#23272e", foreground="#d4d4d4", font=("Consolas", 10), lmargin1=12, lmargin2=12, spacing1=6, spacing3=6)
        self.ai_conversation.tag_configure("bold", font=("Arial", 9, "bold"))
        self.ai_conversation.tag_configure("italic", font=("Arial", 9, "italic"))
        self.ai_conversation.tag_configure("bullet", lmargin1=18, lmargin2=24)

    def highlight_ai_code_blocks(self):
        """(Deprecated) Use format_ai_message instead for advanced formatting."""
        pass

    def copy_last_response(self):
        """Copy last AI response to clipboard"""
        if self.last_ai_response:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.last_ai_response)
            self.ai_status.config(text="Response copied to clipboard!")
            self.root.after(2000, lambda: self.ai_status.config(text="AI Assistant Ready"))

    def clear_ai_conversation(self):
        """Clear AI conversation history"""
        self.ai_conversation.config(state=tk.NORMAL)
        self.ai_conversation.delete("1.0", tk.END)
        self.ai_conversation.config(state=tk.DISABLED)
        self.add_ai_message("AI", "Conversation cleared. How can I help you?")

    def show_ai_context_menu(self, event):
        """Show AI context menu for selected code"""
        try:
            # Get selected text
            selected_text = self.get_selected_text()
            if not selected_text:
                return
            
            # Create context menu
            context_menu = tk.Menu(self.root, tearoff=0)
            context_menu.add_command(
                label="Ask AI about this code",
                command=lambda: self.ask_ai_about_code(selected_text)
            )
            context_menu.add_command(
                label="Ask AI to explain this",
                command=lambda: self.ask_ai_to_explain(selected_text)
            )
            context_menu.add_command(
                label="Ask AI to optimize this",
                command=lambda: self.ask_ai_to_optimize(selected_text)
            )
            
            # Show context menu
            context_menu.tk_popup(event.x_root, event.y_root)
            
        except Exception as e:
            pass
        finally:
            try:
                context_menu.grab_release()
            except:
                pass

    def get_selected_text(self):
        """Get currently selected text from active editor"""
        tab_id = self.get_current_tab_id()
        if not tab_id:
            return ""
        
        text_widget = self.open_files[tab_id]['text_widget']
        try:
            return text_widget.get(tk.SEL_FIRST, tk.SEL_LAST)
        except tk.TclError:
            return ""

    def ask_ai_about_code(self, code):
        """Ask AI about selected code"""
        query = f"Can you explain this code and suggest improvements?\n\n```python\n{code}\n```"
        self.ai_input.delete("1.0", tk.END)
        self.ai_input.insert("1.0", query)
        if not self.ai_assistant_visible:
            self.toggle_ai_assistant()
        self.send_ai_query()

    def ask_ai_to_explain(self, code):
        """Ask AI to explain selected code"""
        query = f"Please explain what this code does:\n\n```python\n{code}\n```"
        self.ai_input.delete("1.0", tk.END)
        self.ai_input.insert("1.0", query)
        if not self.ai_assistant_visible:
            self.toggle_ai_assistant()
        self.send_ai_query()

    def ask_ai_to_optimize(self, code):
        """Ask AI to optimize selected code"""
        query = f"How can I optimize this code for better performance?\n\n```python\n{code}\n```"
        self.ai_input.delete("1.0", tk.END)
        self.ai_input.insert("1.0", query)
        if not self.ai_assistant_visible:
            self.toggle_ai_assistant()
        self.send_ai_query()
        
    def create_status_bar(self):
        """Create status bar showing file info"""
        self.status_frame = ttk.Frame(self.root)
        self.status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Status labels
        self.status_file = ttk.Label(self.status_frame, text="Untitled")
        self.status_file.pack(side=tk.LEFT, padx=5)
        
        self.status_position = ttk.Label(self.status_frame, text="Line 1, Col 1")
        self.status_position.pack(side=tk.RIGHT, padx=5)
        
        self.status_stats = ttk.Label(self.status_frame, text="0 words, 0 chars")
        self.status_stats.pack(side=tk.RIGHT, padx=5)
        
        # Terminal status
        self.terminal_status = ttk.Label(self.status_frame, text="Terminal: Ready")
        self.terminal_status.pack(side=tk.RIGHT, padx=5)
        
    def setup_keyboard_shortcuts(self):
        """Setup keyboard shortcuts"""
        self.root.bind('<Control-n>', lambda e: self.new_file())
        self.root.bind('<Control-o>', lambda e: self.open_file())
        self.root.bind('<Control-O>', lambda e: self.open_folder())
        self.root.bind('<Control-s>', lambda e: self.save_file())
        self.root.bind('<Control-S>', lambda e: self.save_as_file())
        self.root.bind('<Control-q>', lambda e: self.quit_app())
        self.root.bind('<Control-f>', lambda e: self.show_search())
        self.root.bind('<Control-h>', lambda e: self.show_replace())
        self.root.bind('<Control-b>', lambda e: self.toggle_sidebar())
        self.root.bind('<Control-grave>', lambda e: self.toggle_terminal())  # Ctrl+`
        self.root.bind('<Control-Shift-A>', lambda e: self.toggle_ai_assistant())
        
    def open_folder(self):
        """Open a folder in the file explorer"""
        folder_path = filedialog.askdirectory(title="Select Folder")
        if folder_path:
            self.current_directory = folder_path
            self.current_folder_label.config(text=f"📁 {os.path.basename(folder_path)}")
            self.refresh_file_list()
            
    def refresh_file_list(self):
        """Refresh the file list in the sidebar"""
        if not self.current_directory:
            return
            
        self.file_listbox.delete(0, tk.END)
        
        try:
            # Get all files (not directories) in the current directory
            files = []
            for item in os.listdir(self.current_directory):
                item_path = os.path.join(self.current_directory, item)
                if os.path.isfile(item_path):
                    files.append(item)
            
            # Sort files alphabetically
            files.sort()
            
            # Add files to listbox with icons based on extension
            for file in files:
                ext = os.path.splitext(file)[1].lower()
                icon = self.get_file_icon(ext)
                self.file_listbox.insert(tk.END, f"{icon} {file}")
                
            # Highlight currently opened files
            self.highlight_opened_files()
            
        except Exception as e:
            self.terminal_output(f"Error reading directory: {str(e)}")
            
    def get_file_icon(self, extension):
        """Get icon for file based on extension"""
        icons = {
            '.py': '🐍',
            '.txt': '📄',
            '.md': '📝',
            '.html': '🌐',
            '.css': '🎨',
            '.js': '⚡',
            '.json': '📋',
            '.xml': '📰',
            '.csv': '📊',
            '.log': '📜'
        }
        return icons.get(extension, '📄')
        
    def highlight_opened_files(self):
        """Highlight currently opened files in the file list"""
        if not self.current_directory:
            return
            
        # Get list of opened file names
        opened_files = set()
        for file_info in self.open_files.values():
            if file_info['file_path']:
                opened_files.add(os.path.basename(file_info['file_path']))
        
        # Highlight opened files in the listbox
        for i in range(self.file_listbox.size()):
            item_text = self.file_listbox.get(i)
            file_name = item_text.split(' ', 1)[1] if ' ' in item_text else item_text
            
            if file_name in opened_files:
                self.file_listbox.selection_set(i)
            else:
                self.file_listbox.selection_clear(i)
                
    def on_file_double_click(self, event):
        """Handle double-click on file in sidebar"""
        selection = self.file_listbox.curselection()
        if selection:
            item_text = self.file_listbox.get(selection[0])
            file_name = item_text.split(' ', 1)[1] if ' ' in item_text else item_text
            file_path = os.path.join(self.current_directory, file_name)
            
            # Check if it's actually a file
            if os.path.isfile(file_path):
                self.open_file_from_path(file_path)
            else:
                messagebox.showerror("Error", "Cannot open folders. Please select a file.")
                
    def show_file_context_menu(self, event):
        """Show context menu for file in sidebar"""
        selection = self.file_listbox.curselection()
        if not selection:
            return
            
        item_text = self.file_listbox.get(selection[0])
        file_name = item_text.split(' ', 1)[1] if ' ' in item_text else item_text
        file_path = os.path.join(self.current_directory, file_name)
        
        # Create context menu
        context_menu = tk.Menu(self.root, tearoff=0)
        context_menu.add_command(label="Open", command=lambda: self.open_file_from_path(file_path))
        context_menu.add_command(label="Open with System Editor", 
                               command=lambda: self.open_with_system(file_path))
        context_menu.add_separator()
        context_menu.add_command(label="Delete", command=lambda: self.delete_file(file_path))
        context_menu.add_command(label="Rename", command=lambda: self.rename_file(file_path))
        context_menu.add_separator()
        context_menu.add_command(label="Copy Path", command=lambda: self.copy_path(file_path))
        
        # Show context menu
        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()
            
    def open_with_system(self, file_path):
        """Open file with system default editor"""
        try:
            if sys.platform.startswith('win'):
                os.startfile(file_path)
            elif sys.platform.startswith('darwin'):
                subprocess.run(['open', file_path])
            else:
                subprocess.run(['xdg-open', file_path])
        except Exception as e:
            messagebox.showerror("Error", f"Could not open file with system editor: {str(e)}")
            
    def delete_file(self, file_path):
        """Delete a file"""
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete {os.path.basename(file_path)}?"):
            try:
                os.remove(file_path)
                self.refresh_file_list()
                self.terminal_output(f"Deleted: {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Could not delete file: {str(e)}")
                
    def rename_file(self, file_path):
        """Rename a file"""
        old_name = os.path.basename(file_path)
        new_name = tk.simpledialog.askstring("Rename File", f"Rename '{old_name}' to:", initialvalue=old_name)
        
        if new_name and new_name != old_name:
            try:
                new_path = os.path.join(os.path.dirname(file_path), new_name)
                os.rename(file_path, new_path)
                self.refresh_file_list()
                self.terminal_output(f"Renamed: {old_name} -> {new_name}")
            except Exception as e:
                messagebox.showerror("Error", f"Could not rename file: {str(e)}")
                
    def copy_path(self, file_path):
        """Copy file path to clipboard"""
        self.root.clipboard_clear()
        self.root.clipboard_append(file_path)
        self.terminal_output(f"Copied path: {file_path}")
        
    def toggle_sidebar(self):
        """Toggle sidebar visibility"""
        if self.sidebar_visible:
            self.main_paned.forget(self.sidebar_frame)
            self.sidebar_visible = False
        else:
            self.main_paned.insert(0, self.sidebar_frame)
            self.sidebar_visible = True
            
    def toggle_terminal(self):
        """Toggle terminal visibility"""
        if self.terminal_visible:
            self.center_paned.forget(self.terminal_frame)
            self.terminal_visible = False
        else:
            self.center_paned.add(self.terminal_frame, weight=1)
            self.terminal_visible = True
            
    def new_terminal(self):
        """Initialize a new terminal session"""
        try:
            # Kill existing process if any
            if self.terminal_process:
                self.terminal_process.terminate()
                
            # Start new shell process
            if sys.platform.startswith('win'):
                self.terminal_process = subprocess.Popen(
                    'cmd',
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=0,
                    cwd=self.current_directory or os.getcwd()
                )
            else:
                self.terminal_process = subprocess.Popen(
                    ['/bin/bash'],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=0,
                    cwd=self.current_directory or os.getcwd()
                )
                
            self.terminal_output(f"Terminal started at {datetime.now().strftime('%H:%M:%S')}")
            self.terminal_status.config(text="Terminal: Running")
            
        except Exception as e:
            self.terminal_output(f"Error starting terminal: {str(e)}")
            self.terminal_status.config(text="Terminal: Error")
            
    def execute_terminal_command(self, event):
        """Execute command in terminal"""
        command = self.terminal_input.get().strip()
        if not command:
            return
            
        self.terminal_input.delete(0, tk.END)
        
        # Display command in terminal
        self.terminal_output(f"$ {command}")
        
        if not self.terminal_process:
            self.new_terminal()
            
        try:
            # Send command to process
            self.terminal_process.stdin.write(command + '\n')
            self.terminal_process.stdin.flush()
            
            # Start thread to read output
            threading.Thread(target=self.read_terminal_output, daemon=True).start()
            
        except Exception as e:
            self.terminal_output(f"Error executing command: {str(e)}")
            
    def read_terminal_output(self):
        """Read output from terminal process"""
        try:
            if self.terminal_process and self.terminal_process.stdout:
                # Read output with timeout
                import select
                import sys
                
                if sys.platform.startswith('win'):
                    # Windows doesn't support select on pipes, use a different approach
                    output = ""
                    while True:
                        char = self.terminal_process.stdout.read(1)
                        if not char:
                            break
                        output += char
                        if char == '\n' or len(output) > 1000:
                            self.terminal_queue.put(output)
                            output = ""
                else:
                    # Unix-like systems
                    ready, _, _ = select.select([self.terminal_process.stdout], [], [], 1.0)
                    if ready:
                        output = self.terminal_process.stdout.readline()
                        if output:
                            self.terminal_queue.put(output)
                            
        except Exception as e:
            self.terminal_queue.put(f"Error reading output: {str(e)}\n")
            
    def monitor_terminal_output(self):
        """Monitor terminal output queue and update UI"""
        try:
            while True:
                output = self.terminal_queue.get_nowait()
                self.terminal_output(output.rstrip())
        except queue.Empty:
            pass
        finally:
            # Schedule next check
            self.root.after(100, self.monitor_terminal_output)
            
    def terminal_output(self, text):
        """Add text to terminal output"""
        self.terminal_text.config(state=tk.NORMAL)
        self.terminal_text.insert(tk.END, text + '\n')
        self.terminal_text.see(tk.END)
        self.terminal_text.config(state=tk.DISABLED)
        
    def clear_terminal(self):
        """Clear terminal output"""
        self.terminal_text.config(state=tk.NORMAL)
        self.terminal_text.delete(1.0, tk.END)
        self.terminal_text.config(state=tk.DISABLED)
        
    def kill_terminal_process(self):
        """Kill the current terminal process"""
        if self.terminal_process:
            try:
                self.terminal_process.terminate()
                self.terminal_process = None
                self.terminal_output("Process terminated")
                self.terminal_status.config(text="Terminal: Stopped")
            except Exception as e:
                self.terminal_output(f"Error terminating process: {str(e)}")
                
    def update_breadcrumb(self, file_path):
        """Update breadcrumb navigation"""
        if file_path:
            # Show relative path if file is in current directory
            if self.current_directory and file_path.startswith(self.current_directory):
                rel_path = os.path.relpath(file_path, self.current_directory)
                self.breadcrumb_label.config(text=f"📁 {os.path.basename(self.current_directory)} > {rel_path}")
            else:
                self.breadcrumb_label.config(text=f"📄 {file_path}")
        else:
            self.breadcrumb_label.config(text="")
            
    def new_file(self):
        """Create a new file tab"""
        self.tab_counter += 1
        tab_id = f"tab_{self.tab_counter}"
        
        # Create text widget with scrollbar
        frame = ttk.Frame(self.notebook)
        
        # Text widget with scrollbar
        text_frame = ttk.Frame(frame)
        text_frame.pack(fill=tk.BOTH, expand=True)
        
        text_widget = tk.Text(
            text_frame,
            wrap=tk.NONE,
            undo=True,
            font=('Consolas', 11),
            insertbackground='white',
            selectbackground='#264f78',
            selectforeground='white'
        )
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=text_widget.yview)
        h_scrollbar = ttk.Scrollbar(text_frame, orient=tk.HORIZONTAL, command=text_widget.xview)
        
        text_widget.config(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack scrollbars and text widget
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        text_widget.pack(fill=tk.BOTH, expand=True)
        
        # Add tab to notebook
        tab_name = f"Untitled-{self.tab_counter}"
        self.notebook.add(frame, text=tab_name)
        
        # Store file info
        self.open_files[tab_id] = {
            'frame': frame,
            'text_widget': text_widget,
            'file_path': None,
            'modified': False,
            'tab_name': tab_name
        }
        
        # Bind events
        text_widget.bind('<KeyRelease>', lambda e: self.on_text_change(tab_id))
        text_widget.bind('<Button-1>', lambda e: self.update_status_bar())
        text_widget.bind('<KeyPress>', lambda e: self.update_status_bar())
        text_widget.bind('<Button-3>', self.show_ai_context_menu)  # Right-click for AI context menu
        
        # Select the new tab
        self.notebook.select(frame)
        text_widget.focus_set()
        
        # Apply syntax highlighting
        self.setup_syntax_highlighting(text_widget)
        
        return tab_id
        
    def open_file_from_path(self, file_path):
        """Open a file from given path"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            # Check if file is already open
            for tab_id, file_info in self.open_files.items():
                if file_info['file_path'] == file_path:
                    # File already open, just select the tab
                    self.notebook.select(file_info['frame'])
                    return
            
            # Create new tab
            tab_id = self.new_file()
            file_info = self.open_files[tab_id]
            
            # Set content
            file_info['text_widget'].delete("1.0", tk.END)
            file_info['text_widget'].insert("1.0", content)
            
            # Update file info
            file_info['file_path'] = file_path
            file_info['modified'] = False
            file_name = os.path.basename(file_path)
            file_info['tab_name'] = file_name
            
            # Update tab title
            self.notebook.tab(file_info['frame'], text=file_name)
            
            # Add to recent files
            self.add_to_recent_files(file_path)
            
            # Update UI
            self.update_status_bar()
            self.update_breadcrumb(file_path)
            self.highlight_opened_files()
            
            # Apply appropriate syntax highlighting
            self.setup_syntax_highlighting(file_info['text_widget'], file_path)
            
        except Exception as e:
            messagebox.showerror("Error", f"Could not open file: {str(e)}")
            
    def setup_syntax_highlighting(self, text_widget, file_path=None):
        """Setup syntax highlighting based on file type"""
        # Determine file type
        if file_path:
            ext = os.path.splitext(file_path)[1].lower()
        else:
            ext = '.py'  # Default to Python
            
        # Configure tags based on theme
        if self.current_theme == "dark":
            syntax_colors = {
                "keyword": "#569cd6",
                "string": "#ce9178", 
                "comment": "#6a9955",
                "number": "#b5cea8",
                "builtin": "#4ec9b0",
                "html_tag": "#569cd6",
                "html_attr": "#92c5f7",
                "css_property": "#9cdcfe",
                "css_value": "#ce9178"
            }
        else:
            syntax_colors = {
                "keyword": "#0000ff",
                "string": "#008000",
                "comment": "#808080", 
                "number": "#ff0000",
                "builtin": "#800080",
                "html_tag": "#0000ff",
                "html_attr": "#ff0000",
                "css_property": "#ff0000",
                "css_value": "#008000"
            }
            
        # Apply syntax colors
        for tag, color in syntax_colors.items():
            text_widget.tag_configure(tag, foreground=color)
            
        # Setup highlighting based on file type
        if ext == '.py':
            self.setup_python_highlighting(text_widget)
        elif ext in ['.html', '.htm']:
            self.setup_html_highlighting(text_widget)
        elif ext == '.css':
            self.setup_css_highlighting(text_widget)
        elif ext == '.js':
            self.setup_javascript_highlighting(text_widget)
        else:
            # Basic highlighting for other text files
            self.setup_basic_highlighting(text_widget)
            
    def setup_python_highlighting(self, text_widget):
        """Setup Python syntax highlighting"""
        keywords = [
            'def', 'class', 'if', 'elif', 'else', 'for', 'while', 'try', 'except',
            'finally', 'with', 'as', 'import', 'from', 'return', 'yield', 'lambda',
            'and', 'or', 'not', 'in', 'is', 'True', 'False', 'None', 'pass', 'break',
            'continue', 'global', 'nonlocal', 'assert', 'del', 'raise'
        ]
        
        builtins = [
            'print', 'len', 'str', 'int', 'float', 'list', 'dict', 'tuple', 'set',
            'range', 'enumerate', 'zip', 'map', 'filter', 'sorted', 'reversed',
            'sum', 'min', 'max', 'abs', 'round', 'type', 'isinstance', 'hasattr'
        ]
        
        self.apply_syntax_patterns(text_widget, keywords, builtins)
        
    def setup_html_highlighting(self, text_widget):
        """Setup HTML syntax highlighting"""
        def highlight_html():
            content = text_widget.get("1.0", tk.END)
            
            # Clear existing tags
            for tag in ["html_tag", "html_attr", "string", "comment"]:
                text_widget.tag_remove(tag, "1.0", tk.END)
            
            # Highlight HTML tags
            for match in re.finditer(r'<[^>]+>', content):
                start_idx = f"1.0+{match.start()}c"
                end_idx = f"1.0+{match.end()}c"
                text_widget.tag_add("html_tag", start_idx, end_idx)
            
            # Highlight HTML comments
            for match in re.finditer(r'<!--.*?-->', content, re.DOTALL):
                start_idx = f"1.0+{match.start()}c"
                end_idx = f"1.0+{match.end()}c"
                text_widget.tag_add("comment", start_idx, end_idx)
                
        text_widget.bind('<KeyRelease>', lambda e: text_widget.after_idle(highlight_html))
        text_widget.after_idle(highlight_html)
        
    def setup_css_highlighting(self, text_widget):
        """Setup CSS syntax highlighting"""
        def highlight_css():
            content = text_widget.get("1.0", tk.END)
            
            # Clear existing tags
            for tag in ["css_property", "css_value", "string", "comment"]:
                text_widget.tag_remove(tag, "1.0", tk.END)
            
            # Highlight CSS properties
            for match in re.finditer(r'([a-zA-Z-]+)\s*:', content):
                start_idx = f"1.0+{match.start(1)}c"
                end_idx = f"1.0+{match.end(1)}c"
                text_widget.tag_add("css_property", start_idx, end_idx)
            
            # Highlight CSS comments
            for match in re.finditer(r'/\*.*?\*/', content, re.DOTALL):
                start_idx = f"1.0+{match.start()}c"
                end_idx = f"1.0+{match.end()}c"
                text_widget.tag_add("comment", start_idx, end_idx)
                
        text_widget.bind('<KeyRelease>', lambda e: text_widget.after_idle(highlight_css))
        text_widget.after_idle(highlight_css)
        
    def setup_javascript_highlighting(self, text_widget):
        """Setup JavaScript syntax highlighting"""
        keywords = [
            'var', 'let', 'const', 'function', 'if', 'else', 'for', 'while', 'do',
            'switch', 'case', 'default', 'break', 'continue', 'return', 'try', 'catch',
            'finally', 'throw', 'new', 'this', 'typeof', 'instanceof', 'in', 'of'
        ]
        
        builtins = [
            'console', 'document', 'window', 'Array', 'Object', 'String', 'Number',
            'Boolean', 'Date', 'Math', 'JSON', 'parseInt', 'parseFloat', 'isNaN'
        ]
        
        self.apply_syntax_patterns(text_widget, keywords, builtins)
        
    def setup_basic_highlighting(self, text_widget):
        """Setup basic syntax highlighting for text files"""
        def highlight_basic():
            content = text_widget.get("1.0", tk.END)
            
            # Clear existing tags
            for tag in ["string", "comment", "number"]:
                text_widget.tag_remove(tag, "1.0", tk.END)
            
            # Highlight strings
            for pattern in [r'"[^"]*"', r"'[^']*'"]:
                for match in re.finditer(pattern, content):
                    start_idx = f"1.0+{match.start()}c"
                    end_idx = f"1.0+{match.end()}c"
                    text_widget.tag_add("string", start_idx, end_idx)
            
            # Highlight numbers
            for match in re.finditer(r'\b\d+\.?\d*\b', content):
                start_idx = f"1.0+{match.start()}c"
                end_idx = f"1.0+{match.end()}c"
                text_widget.tag_add("number", start_idx, end_idx)
                
        text_widget.bind('<KeyRelease>', lambda e: text_widget.after_idle(highlight_basic))
        text_widget.after_idle(highlight_basic)
        
    def apply_syntax_patterns(self, text_widget, keywords, builtins):
        """Apply syntax highlighting patterns"""
        def highlight_syntax():
            content = text_widget.get("1.0", tk.END)
            
            # Clear existing tags
            for tag in ["keyword", "string", "comment", "number", "builtin"]:
                text_widget.tag_remove(tag, "1.0", tk.END)
            
            # Highlight keywords
            for keyword in keywords:
                for match in re.finditer(r'\b' + re.escape(keyword) + r'\b', content):
                    start_idx = f"1.0+{match.start()}c"
                    end_idx = f"1.0+{match.end()}c"
                    text_widget.tag_add("keyword", start_idx, end_idx)
            
            # Highlight built-ins
            for builtin in builtins:
                for match in re.finditer(r'\b' + re.escape(builtin) + r'\b', content):
                    start_idx = f"1.0+{match.start()}c"
                    end_idx = f"1.0+{match.end()}c"
                    text_widget.tag_add("builtin", start_idx, end_idx)
            
            # Highlight strings
            for pattern in [r'"[^"]*"', r"'[^']*'"]:
                for match in re.finditer(pattern, content):
                    start_idx = f"1.0+{match.start()}c"
                    end_idx = f"1.0+{match.end()}c"
                    text_widget.tag_add("string", start_idx, end_idx)
            
            # Highlight comments
            for match in re.finditer(r'#.*$', content, re.MULTILINE):
                start_idx = f"1.0+{match.start()}c"
                end_idx = f"1.0+{match.end()}c"
                text_widget.tag_add("comment", start_idx, end_idx)
            
            # Highlight numbers
            for match in re.finditer(r'\b\d+\.?\d*\b', content):
                start_idx = f"1.0+{match.start()}c"
                end_idx = f"1.0+{match.end()}c"
                text_widget.tag_add("number", start_idx, end_idx)
                
        text_widget.bind('<KeyRelease>', lambda e: text_widget.after_idle(highlight_syntax))
        text_widget.after_idle(highlight_syntax)
        
    def get_current_tab_id(self):
        """Get the current active tab ID"""
        try:
            current_frame = self.notebook.nametowidget(self.notebook.select())
            for tab_id, info in self.open_files.items():
                if info['frame'] == current_frame:
                    return tab_id
        except:
            pass
        return None
        
    def open_file(self):
        """Open a file"""
        file_path = filedialog.askopenfilename(
            title="Open File",
            filetypes=[
                ("Python files", "*.py"),
                ("Text files", "*.txt"),
                ("Markdown files", "*.md"),
                ("HTML files", "*.html;*.htm"),
                ("CSS files", "*.css"),
                ("JavaScript files", "*.js"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            # Check if trying to open a directory
            if os.path.isdir(file_path):
                messagebox.showerror("Error", "Cannot open folders as files. Use 'Open Folder' to browse folders.")
                return
                
            self.open_file_from_path(file_path)
            
    def save_file(self):
        """Save the current file"""
        tab_id = self.get_current_tab_id()
        if not tab_id:
            return
            
        file_info = self.open_files[tab_id]
        
        if file_info['file_path']:
            self._save_to_path(tab_id, file_info['file_path'])
        else:
            self.save_as_file()
            
    def save_as_file(self):
        """Save the current file with a new name"""
        tab_id = self.get_current_tab_id()
        if not tab_id:
            return
            
        file_path = filedialog.asksaveasfilename(
            title="Save As",
            defaultextension=".py",
            filetypes=[
                ("Python files", "*.py"),
                ("Text files", "*.txt"),
                ("Markdown files", "*.md"),
                ("HTML files", "*.html"),
                ("CSS files", "*.css"),
                ("JavaScript files", "*.js"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            self._save_to_path(tab_id, file_path)
            
    def _save_to_path(self, tab_id, file_path):
        """Save file to specified path"""
        try:
            file_info = self.open_files[tab_id]
            content = file_info['text_widget'].get("1.0", tk.END + "-1c")
            
            with open(file_path, 'w', encoding='utf-8') as file:
                file.write(content)
            
            # Update file info
            file_info['file_path'] = file_path
            file_info['modified'] = False
            file_name = os.path.basename(file_path)
            file_info['tab_name'] = file_name
            
            # Update tab title (remove * if present)
            self.notebook.tab(file_info['frame'], text=file_name)
            
            # Add to recent files
            self.add_to_recent_files(file_path)
            
            # Update UI
            self.update_status_bar()
            self.update_breadcrumb(file_path)
            self.highlight_opened_files()
            self.refresh_file_list()
            
            # Re-apply syntax highlighting for the new file type
            self.setup_syntax_highlighting(file_info['text_widget'], file_path)
            
            self.terminal_output(f"Saved: {file_name}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file: {str(e)}")
            
    def on_text_change(self, tab_id):
        """Handle text changes in editor"""
        file_info = self.open_files[tab_id]
        if not file_info['modified']:
            file_info['modified'] = True
            current_title = self.notebook.tab(file_info['frame'], "text")
            if not current_title.endswith("*"):
                self.notebook.tab(file_info['frame'], text=current_title + "*")
        
        self.update_status_bar()
        
    def on_tab_changed(self, event):
        """Handle tab selection change"""
        self.update_status_bar()
        tab_id = self.get_current_tab_id()
        if tab_id:
            file_info = self.open_files[tab_id]
            self.update_breadcrumb(file_info['file_path'])
            self.highlight_opened_files()
            
    def update_status_bar(self):
        """Update status bar information"""
        tab_id = self.get_current_tab_id()
        if not tab_id:
            return
            
        file_info = self.open_files[tab_id]
        text_widget = file_info['text_widget']
        
        # Get cursor position
        cursor_pos = text_widget.index(tk.INSERT)
        line, col = cursor_pos.split('.')
        
        # Get text statistics
        content = text_widget.get("1.0", tk.END + "-1c")
        word_count = len(content.split())
        char_count = len(content)
        
        # Update status labels
        file_name = file_info['tab_name']
        if file_info['file_path']:
            self.status_file.config(text=f"File: {file_name}")
        else:
            self.status_file.config(text=f"File: {file_name} (unsaved)")
            
        self.status_position.config(text=f"Line {line}, Col {int(col)+1}")
        self.status_stats.config(text=f"{word_count} words, {char_count} chars")
        
    def show_search(self):
        """Show search dialog"""
        if self.search_window and self.search_window.winfo_exists():
            self.search_window.focus()
            return
            
        self.search_window = tk.Toplevel(self.root)
        self.search_window.title("Find")
        self.search_window.geometry("400x150")
        self.search_window.resizable(False, False)
        
        # Search entry
        ttk.Label(self.search_window, text="Find:").pack(pady=5)
        self.search_entry = ttk.Entry(self.search_window, width=40)
        self.search_entry.pack(pady=5)
        self.search_entry.focus()
        
        # Buttons
        button_frame = ttk.Frame(self.search_window)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="Find Next", command=self.find_next).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Find Previous", command=self.find_previous).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Close", command=self.search_window.destroy).pack(side=tk.LEFT, padx=5)
        
        # Bind Enter key
        self.search_entry.bind('<Return>', lambda e: self.find_next())
        
    def show_replace(self):
        """Show replace dialog"""
        if self.search_window and self.search_window.winfo_exists():
            self.search_window.destroy()
            
        self.search_window = tk.Toplevel(self.root)
        self.search_window.title("Find and Replace")
        self.search_window.geometry("400x200")
        self.search_window.resizable(False, False)
        
        # Find entry
        ttk.Label(self.search_window, text="Find:").pack(pady=5)
        self.search_entry = ttk.Entry(self.search_window, width=40)
        self.search_entry.pack(pady=5)
        
        # Replace entry
        ttk.Label(self.search_window, text="Replace with:").pack(pady=5)
        self.replace_entry = ttk.Entry(self.search_window, width=40)
        self.replace_entry.pack(pady=5)
        
        # Buttons
        button_frame = ttk.Frame(self.search_window)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="Find Next", command=self.find_next).pack(side=tk.LEFT, padx=2)
        ttk.Button(button_frame, text="Replace", command=self.replace_current).pack(side=tk.LEFT, padx=2)
        ttk.Button(button_frame, text="Replace All", command=self.replace_all).pack(side=tk.LEFT, padx=2)
        ttk.Button(button_frame, text="Close", command=self.search_window.destroy).pack(side=tk.LEFT, padx=2)
        
        self.search_entry.focus()
        
    def find_next(self):
        """Find next occurrence of search term"""
        if not hasattr(self, 'search_entry') or not self.search_entry.get():
            return
            
        tab_id = self.get_current_tab_id()
        if not tab_id:
            return
            
        text_widget = self.open_files[tab_id]['text_widget']
        search_term = self.search_entry.get()
        
        # Start search from current cursor position
        start_pos = text_widget.index(tk.INSERT)
        pos = text_widget.search(search_term, start_pos, tk.END)
        
        if pos:
            # Select found text
            end_pos = f"{pos}+{len(search_term)}c"
            text_widget.tag_remove(tk.SEL, "1.0", tk.END)
            text_widget.tag_add(tk.SEL, pos, end_pos)
            text_widget.mark_set(tk.INSERT, end_pos)
            text_widget.see(pos)
        else:
            # Search from beginning
            pos = text_widget.search(search_term, "1.0", start_pos)
            if pos:
                end_pos = f"{pos}+{len(search_term)}c"
                text_widget.tag_remove(tk.SEL, "1.0", tk.END)
                text_widget.tag_add(tk.SEL, pos, end_pos)
                text_widget.mark_set(tk.INSERT, end_pos)
                text_widget.see(pos)
            else:
                messagebox.showinfo("Not Found", f"'{search_term}' not found")
                
    def find_previous(self):
        """Find previous occurrence of search term"""
        if not hasattr(self, 'search_entry') or not self.search_entry.get():
            return
            
        tab_id = self.get_current_tab_id()
        if not tab_id:
            return
            
        text_widget = self.open_files[tab_id]['text_widget']
        search_term = self.search_entry.get()
        
        # Start search from current cursor position backwards
        start_pos = text_widget.index(tk.INSERT)
        pos = text_widget.search(search_term, start_pos, "1.0", backwards=True)
        
        if pos:
            # Select found text
            end_pos = f"{pos}+{len(search_term)}c"
            text_widget.tag_remove(tk.SEL, "1.0", tk.END)
            text_widget.tag_add(tk.SEL, pos, end_pos)
            text_widget.mark_set(tk.INSERT, pos)
            text_widget.see(pos)
        else:
            # Search from end
            pos = text_widget.search(search_term, tk.END, start_pos, backwards=True)
            if pos:
                end_pos = f"{pos}+{len(search_term)}c"
                text_widget.tag_remove(tk.SEL, "1.0", tk.END)
                text_widget.tag_add(tk.SEL, pos, end_pos)
                text_widget.mark_set(tk.INSERT, pos)
                text_widget.see(pos)
            else:
                messagebox.showinfo("Not Found", f"'{search_term}' not found")
                
    def replace_current(self):
        """Replace currently selected text"""
        if not hasattr(self, 'replace_entry'):
            return
            
        tab_id = self.get_current_tab_id()
        if not tab_id:
            return
            
        text_widget = self.open_files[tab_id]['text_widget']
        
        try:
            # Replace selected text
            text_widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
            text_widget.insert(tk.INSERT, self.replace_entry.get())
            self.find_next()  # Find next occurrence
        except tk.TclError:
            # No selection, find first occurrence
            self.find_next()
            
    def replace_all(self):
        """Replace all occurrences"""
        if not hasattr(self, 'search_entry') or not hasattr(self, 'replace_entry'):
            return
            
        tab_id = self.get_current_tab_id()
        if not tab_id:
            return
            
        text_widget = self.open_files[tab_id]['text_widget']
        search_term = self.search_entry.get()
        replace_term = self.replace_entry.get()
        
        if not search_term:
            return
            
        content = text_widget.get("1.0", tk.END + "-1c")
        count = content.count(search_term)
        
        if count > 0:
            new_content = content.replace(search_term, replace_term)
            text_widget.delete("1.0", tk.END)
            text_widget.insert("1.0", new_content)
            messagebox.showinfo("Replace All", f"Replaced {count} occurrences")
        else:
            messagebox.showinfo("Replace All", "No occurrences found")
            
    def toggle_theme(self):
        """Toggle between dark and light themes"""
        self.current_theme = "light" if self.current_theme == "dark" else "dark"
        self.apply_theme()
        
    def apply_theme(self):
        """Apply the current theme to all components"""
        colors = self.dark_colors if self.current_theme == "dark" else self.light_colors
        
        # Configure root window
        self.root.configure(bg=colors['bg'])
        
        # Configure menu
        self.menubar.configure(
            bg=colors['menu_bg'],
            fg=colors['menu_fg'],
            activebackground=colors['select_bg'],
            activeforeground=colors['select_fg']
        )
        
        # Configure sidebar
        self.file_listbox.configure(
            bg=colors['sidebar_bg'],
            fg=colors['sidebar_fg'],
            selectbackground=colors['select_bg'],
            selectforeground=colors['select_fg']
        )
        
        # Configure terminal
        self.terminal_text.configure(
            bg=colors['terminal_bg'],
            fg=colors['terminal_fg'],
            insertbackground=colors['terminal_fg'],
            selectbackground=colors['select_bg'],
            selectforeground=colors['select_fg']
        )
        
        # Configure all text widgets
        for file_info in self.open_files.values():
            text_widget = file_info['text_widget']
            text_widget.configure(
                bg=colors['bg'],
                fg=colors['fg'],
                insertbackground=colors['fg'],
                selectbackground=colors['select_bg'],
                selectforeground=colors['select_fg']
            )
            
            # Re-apply syntax highlighting with new colors
            self.setup_syntax_highlighting(text_widget, file_info['file_path'])
            
        # Configure AI assistant components
        if hasattr(self, 'ai_conversation'):
            self.ai_conversation.configure(
                bg=colors['bg'],
                fg=colors['fg'],
                insertbackground=colors['fg'],
                selectbackground=colors['select_bg'],
                selectforeground=colors['select_fg']
            )
            
            # Configure AI conversation tags
            self.ai_conversation.tag_configure("user_header", foreground=colors['status_bg'], font=('Arial', 9, 'bold'))
            self.ai_conversation.tag_configure("ai_header", foreground='#4CAF50', font=('Arial', 9, 'bold'))
            self.ai_conversation.tag_configure("code_block", 
                                         background=colors['sidebar_bg'], 
                                         foreground=colors['fg'],
                                         font=('Consolas', 9))

        if hasattr(self, 'ai_input'):
            self.ai_input.configure(
                bg=colors['bg'],
                fg=colors['fg'],
                insertbackground=colors['fg'],
                selectbackground=colors['select_bg'],
                selectforeground=colors['select_fg']
            )
            
    def add_to_recent_files(self, file_path):
        """Add file to recent files list"""
        if file_path in self.recent_files:
            self.recent_files.remove(file_path)
        self.recent_files.insert(0, file_path)
        self.recent_files = self.recent_files[:10]  # Keep only 10 recent files
        self.save_recent_files()
        self.update_recent_menu()
        
    def update_recent_menu(self):
        """Update the recent files menu"""
        self.recent_menu.delete(0, tk.END)
        
        if not self.recent_files:
            self.recent_menu.add_command(label="No recent files", state=tk.DISABLED)
        else:
            for file_path in self.recent_files:
                file_name = os.path.basename(file_path)
                self.recent_menu.add_command(
                    label=file_name,
                    command=lambda path=file_path: self.open_file_from_path(path)
                )
                
    def load_recent_files(self):
        """Load recent files from config"""
        try:
            config_path = os.path.join(os.path.expanduser("~"), ".vscode_editor_config.json")
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    config = json.load(f)
                    self.recent_files = config.get('recent_files', [])
        except:
            self.recent_files = []
            
    def save_recent_files(self):
        """Save recent files to config"""
        try:
            config_path = os.path.join(os.path.expanduser("~"), ".vscode_editor_config.json")
            config = {'recent_files': self.recent_files}
            with open(config_path, 'w') as f:
                json.dump(config, f)
        except:
            pass  # Ignore save errors
            
    def quit_app(self):
        """Quit the application"""
        # Kill terminal process
        if self.terminal_process:
            try:
                self.terminal_process.terminate()
            except:
                pass
                
        # Check for unsaved changes
        unsaved_files = []
        for tab_id, file_info in self.open_files.items():
            if file_info['modified']:
                unsaved_files.append(file_info['tab_name'])
                
        if unsaved_files:
            result = messagebox.askyesnocancel(
                "Unsaved Changes",
                f"You have unsaved changes in:\n{', '.join(unsaved_files)}\n\nSave before closing?"
            )
            
            if result is None:  # Cancel
                return
            elif result:  # Yes, save
                for tab_id, file_info in self.open_files.items():
                    if file_info['modified']:
                        if file_info['file_path']:
                            self._save_to_path(tab_id, file_info['file_path'])
                        else:
                            # For unsaved files, prompt for save location
                            file_path = filedialog.asksaveasfilename(
                                title=f"Save {file_info['tab_name']}",
                                defaultextension=".py",
                                filetypes=[
                                    ("Python files", "*.py"),
                                    ("Text files", "*.txt"),
                                    ("Markdown files", "*.md"),
                                    ("HTML files", "*.html"),
                                    ("CSS files", "*.css"),
                                    ("JavaScript files", "*.js"),
                                    ("All files", "*.*")
                                ]
                            )
                            if file_path:
                                self._save_to_path(tab_id, file_path)
        
        self.root.quit()
        
    def run(self):
        """Start the application"""
        self.root.mainloop()

if __name__ == "__main__":
    editor = VSCodeEditor()
    editor.run()