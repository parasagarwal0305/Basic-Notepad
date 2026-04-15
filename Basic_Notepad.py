"""
Author: Paras Agarwal
SAP ID: 590022877
Structure:
  - NotepadApp     : Main application class
  - TabManager     : Manages multiple file tabs
  - StatusBar      : Bottom info bar
  - FindReplaceDialog : Search/Replace UI
  - FontDialog     : Font picker
  - ThemeManager   : Dark/Light mode
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog, font
import os
import re


# ─────────────────────────────────────────────
#  THEME CONSTANTS
# ─────────────────────────────────────────────
DARK = {
    "bg":           "#1a1b26",   # Main background (deep navy)
    "bg2":          "#16161e",   # Slightly darker (tab bar)
    "bg3":          "#24283b",   # Card / input areas
    "text":         "#c0caf5",   # Primary text (soft lavender)
    "text_dim":     "#565f89",   # Dimmed text
    "accent":       "#7aa2f7",   # Blue accent
    "accent2":      "#bb9af7",   # Purple accent
    "selection":    "#283457",   # Text selection
    "cursor":       "#c0caf5",   # Cursor color
    "border":       "#292e42",   # Border color
    "tab_active":   "#1a1b26",   # Active tab bg
    "tab_inactive": "#16161e",   # Inactive tab bg
    "menu_bg":      "#1a1b26",
    "menu_fg":      "#c0caf5",
    "menu_active":  "#283457",
    "status_bg":    "#16161e",
    "scrollbar":    "#292e42",
    "line_num":     "#3b4261",   # Line number text
}

LIGHT = {
    "bg":           "#f8f8f2",
    "bg2":          "#eeeeee",
    "bg3":          "#ffffff",
    "text":         "#272822",
    "text_dim":     "#aaaaaa",
    "accent":       "#4e88e5",
    "accent2":      "#7c53c7",
    "selection":    "#c5d8f9",
    "cursor":       "#272822",
    "border":       "#dddddd",
    "tab_active":   "#ffffff",
    "tab_inactive": "#eeeeee",
    "menu_bg":      "#f5f5f5",
    "menu_fg":      "#272822",
    "menu_active":  "#c5d8f9",
    "status_bg":    "#eeeeee",
    "scrollbar":    "#cccccc",
    "line_num":     "#aaaaaa",
}


# ─────────────────────────────────────────────
#  FIND / REPLACE DIALOG
# ─────────────────────────────────────────────
class FindReplaceDialog(tk.Toplevel):
    def __init__(self, parent, app, mode="find"):
        super().__init__(parent)
        self.app = app
        self.mode = mode
        self.title("Replace" if mode == "replace" else "Find")
        self.resizable(False, False)
        self.transient(parent)

        th = app.theme
        self.configure(bg=th["bg3"])

        pad = {"padx": 10, "pady": 5}

        # Find row
        tk.Label(self, text="Find:", bg=th["bg3"], fg=th["text"],
                 font=("Consolas", 10)).grid(row=0, column=0, sticky="e", **pad)
        self.find_var = tk.StringVar()
        self.find_entry = tk.Entry(self, textvariable=self.find_var, width=30,
                                   bg=th["bg"], fg=th["text"], insertbackground=th["cursor"],
                                   relief="flat", bd=4, font=("Consolas", 10))
        self.find_entry.grid(row=0, column=1, columnspan=2, **pad)

        # Replace row (only in replace mode)
        if mode == "replace":
            tk.Label(self, text="Replace:", bg=th["bg3"], fg=th["text"],
                     font=("Consolas", 10)).grid(row=1, column=0, sticky="e", **pad)
            self.replace_var = tk.StringVar()
            self.replace_entry = tk.Entry(self, textvariable=self.replace_var, width=30,
                                          bg=th["bg"], fg=th["text"], insertbackground=th["cursor"],
                                          relief="flat", bd=4, font=("Consolas", 10))
            self.replace_entry.grid(row=1, column=1, columnspan=2, **pad)

        # Options
        self.case_var = tk.BooleanVar()
        tk.Checkbutton(self, text="Match Case", variable=self.case_var,
                       bg=th["bg3"], fg=th["text"], selectcolor=th["bg"],
                       activebackground=th["bg3"], activeforeground=th["accent"],
                       font=("Consolas", 9)).grid(row=2, column=0, columnspan=2, sticky="w", padx=10)

        # Buttons
        btn_row = 3 if mode == "replace" else 2
        btn_cfg = dict(bg=th["accent"], fg="#ffffff", relief="flat",
                       padx=10, pady=4, cursor="hand2", font=("Consolas", 9, "bold"))

        tk.Button(self, text="Find Next", command=self.find_next, **btn_cfg
                  ).grid(row=btn_row, column=0, padx=10, pady=8)
        if mode == "replace":
            tk.Button(self, text="Replace", command=self.replace_one,
                      **btn_cfg).grid(row=btn_row, column=1, padx=5, pady=8)
            tk.Button(self, text="Replace All", command=self.replace_all,
                      **btn_cfg).grid(row=btn_row, column=2, padx=5, pady=8)

        self.find_entry.focus_set()
        self.bind("<Return>", lambda e: self.find_next())
        self.bind("<Escape>", lambda e: self.destroy())

        # Center dialog
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    def _get_text_widget(self):
        return self.app.tab_manager.current_tab()["text"]

    def find_next(self):
        tw = self._get_text_widget()
        tw.tag_remove("found", "1.0", tk.END)
        term = self.find_var.get()
        if not term:
            return
        flags = {} if self.case_var.get() else {"nocase": True}
        start = tw.search(term, "insert+1c", stopindex=tk.END, **flags)
        if not start:
            start = tw.search(term, "1.0", stopindex=tk.END, **flags)
        if start:
            end = f"{start}+{len(term)}c"
            tw.tag_remove("sel", "1.0", tk.END)
            tw.tag_add("sel", start, end)
            tw.mark_set("insert", start)
            tw.see(start)
        else:
            messagebox.showinfo("Find", f'"{term}" not found.', parent=self)

    def replace_one(self):
        tw = self._get_text_widget()
        if tw.tag_ranges("sel"):
            sel_text = tw.get("sel.first", "sel.last")
            term = self.find_var.get()
            if (self.case_var.get() and sel_text == term) or \
               (not self.case_var.get() and sel_text.lower() == term.lower()):
                tw.delete("sel.first", "sel.last")
                tw.insert("insert", self.replace_var.get())
        self.find_next()

    def replace_all(self):
        tw = self._get_text_widget()
        term = self.find_var.get()
        replacement = self.replace_var.get()
        if not term:
            return
        content = tw.get("1.0", tk.END)
        flags = 0 if self.case_var.get() else re.IGNORECASE
        new_content, count = re.subn(re.escape(term), replacement, content, flags=flags)
        if count:
            tw.delete("1.0", tk.END)
            tw.insert("1.0", new_content.rstrip("\n"))
            messagebox.showinfo("Replace All", f"Replaced {count} occurrence(s).", parent=self)
        else:
            messagebox.showinfo("Replace All", f'"{term}" not found.', parent=self)


# ─────────────────────────────────────────────
#  STATUS BAR
# ─────────────────────────────────────────────
class StatusBar(tk.Frame):
    def __init__(self, parent, app):
        th = app.theme
        super().__init__(parent, bg=th["status_bg"], height=26)
        self.app = app
        self.pack_propagate(False)

        # Left: line/col info
        self.pos_label = tk.Label(self, text="Ln 1, Col 1",
                                  bg=th["status_bg"], fg=th["text_dim"],
                                  font=("Consolas", 9), padx=12)
        self.pos_label.pack(side="left")

        # Separator
        tk.Label(self, text="│", bg=th["status_bg"], fg=th["border"],
                 font=("Consolas", 9)).pack(side="left")

        # Word count
        self.word_label = tk.Label(self, text="Words: 0",
                                   bg=th["status_bg"], fg=th["text_dim"],
                                   font=("Consolas", 9), padx=12)
        self.word_label.pack(side="left")

        # Separator
        tk.Label(self, text="│", bg=th["status_bg"], fg=th["border"],
                 font=("Consolas", 9)).pack(side="left")

        # Char count
        self.char_label = tk.Label(self, text="Chars: 0",
                                   bg=th["status_bg"], fg=th["text_dim"],
                                   font=("Consolas", 9), padx=12)
        self.char_label.pack(side="left")

        # Right side: mode/encoding
        self.mode_label = tk.Label(self, text="UTF-8  |  Dark Mode",
                                   bg=th["status_bg"], fg=th["accent"],
                                   font=("Consolas", 9), padx=12)
        self.mode_label.pack(side="right")

        # Thin top border
        self.top_border = tk.Frame(self, height=1, bg=th["border"])
        self.top_border.place(relx=0, rely=0, relwidth=1, height=1)

    def update(self, line, col, words, chars, mode_text=""):
        self.pos_label.config(text=f"Ln {line}, Col {col}")
        self.word_label.config(text=f"Words: {words}")
        self.char_label.config(text=f"Chars: {chars}")
        if mode_text:
            self.mode_label.config(text=mode_text)

    def retheme(self, th):
        self.config(bg=th["status_bg"])
        for w in (self.pos_label, self.word_label, self.char_label):
            w.config(bg=th["status_bg"], fg=th["text_dim"])
        self.mode_label.config(bg=th["status_bg"], fg=th["accent"])
        self.top_border.config(bg=th["border"])


# ─────────────────────────────────────────────
#  TAB MANAGER  (multiple files)
# ─────────────────────────────────────────────
class TabManager:
    """Manages a notebook widget with per-tab state."""

    def __init__(self, parent, app):
        self.app = app
        self.tabs = {}      # tab_id -> {text, filepath, modified, font_size, wrap}
        self._counter = 0   # for "Untitled-N" names

        th = app.theme

        # Style the ttk.Notebook
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Custom.TNotebook",
                        background=th["bg2"],
                        borderwidth=0,
                        tabmargins=[0, 0, 0, 0])
        style.configure("Custom.TNotebook.Tab",
                        background=th["tab_inactive"],
                        foreground=th["text_dim"],
                        padding=[16, 6],
                        font=("Consolas", 9),
                        borderwidth=0,
                        focuscolor="")
        style.map("Custom.TNotebook.Tab",
                  background=[("selected", th["tab_active"])],
                  foreground=[("selected", th["text"])])

        self.notebook = ttk.Notebook(parent, style="Custom.TNotebook")
        self.notebook.pack(fill="both", expand=True)
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_change)
        self.notebook.bind("<Button-2>", self._close_tab_middle_click)   # middle-click to close

    def new_tab(self, filepath=None, content=""):
        """Create a new tab, optionally with a file."""
        self._counter += 1
        name = os.path.basename(filepath) if filepath else f"Untitled-{self._counter}"

        th = self.app.theme

        # Frame inside the tab
        frame = tk.Frame(self.notebook, bg=th["bg"])
        frame.pack(fill="both", expand=True)

        # Text + scrollbars
        text_frame = tk.Frame(frame, bg=th["bg"])
        text_frame.pack(fill="both", expand=True)

        vscroll = tk.Scrollbar(text_frame, orient="vertical",
                               bg=th["bg2"], troughcolor=th["bg"],
                               activebackground=th["accent"])
        vscroll.pack(side="right", fill="y")

        hscroll = tk.Scrollbar(text_frame, orient="horizontal",
                               bg=th["bg2"], troughcolor=th["bg"],
                               activebackground=th["accent"])
        hscroll.pack(side="bottom", fill="x")

        tw = tk.Text(text_frame,
                     bg=th["bg"], fg=th["text"],
                     insertbackground=th["cursor"],
                     selectbackground=th["selection"],
                     selectforeground=th["text"],
                     relief="flat", bd=0,
                     font=("Consolas", 12),
                     undo=True, maxundo=-1,
                     wrap="word",
                     padx=20, pady=16,
                     spacing1=2, spacing2=2, spacing3=2,
                     yscrollcommand=vscroll.set,
                     xscrollcommand=hscroll.set,
                     tabs="4c")
        tw.pack(side="left", fill="both", expand=True)
        vscroll.config(command=tw.yview)
        hscroll.config(command=tw.xview)

        if content:
            tw.insert("1.0", content)
            tw.mark_set("insert", "1.0")

        # Bind events
        tw.bind("<KeyRelease>", lambda e: self.app._on_text_change())
        tw.bind("<ButtonRelease>", lambda e: self.app._update_status())

        self.notebook.add(frame, text=f"  {name}  ")
        tab_id = self.notebook.tabs()[-1]
        self.tabs[tab_id] = {
            "text": tw, "frame": frame,
            "filepath": filepath, "modified": False,
            "font_size": 12, "wrap": True,
            "vscroll": vscroll, "hscroll": hscroll,
        }
        self.notebook.select(tab_id)
        tw.focus_set()
        return tab_id

    def current_tab(self):
        sel = self.notebook.select()
        return self.tabs.get(sel)

    def current_tab_id(self):
        return self.notebook.select()

    def _on_tab_change(self, event):
        self.app._update_status()
        self.app._update_title()

    def _close_tab_middle_click(self, event):
        index = self.notebook.index(f"@{event.x},{event.y}")
        tab_id = self.notebook.tabs()[index]
        self.app.close_tab(tab_id)

    def mark_modified(self, modified=True):
        tab_id = self.current_tab_id()
        if not tab_id:
            return
        self.tabs[tab_id]["modified"] = modified
        tab = self.tabs[tab_id]
        fp = tab["filepath"]
        name = os.path.basename(fp) if fp else "Untitled"
        prefix = "● " if modified else "  "
        self.notebook.tab(tab_id, text=f"{prefix}{name}  ")

    def retheme(self, th):
        style = ttk.Style()
        style.configure("Custom.TNotebook", background=th["bg2"])
        style.configure("Custom.TNotebook.Tab",
                        background=th["tab_inactive"],
                        foreground=th["text_dim"])
        style.map("Custom.TNotebook.Tab",
                  background=[("selected", th["tab_active"])],
                  foreground=[("selected", th["text"])])
        for tab_id, tab in self.tabs.items():
            tab["frame"].config(bg=th["bg"])
            tab["text"].config(
                bg=th["bg"], fg=th["text"],
                insertbackground=th["cursor"],
                selectbackground=th["selection"])
            tab["vscroll"].config(bg=th["bg2"], troughcolor=th["bg"])
            tab["hscroll"].config(bg=th["bg2"], troughcolor=th["bg"])


# ─────────────────────────────────────────────
#  MAIN APPLICATION
# ─────────────────────────────────────────────
class NotepadApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Basic Notepad")
        self.root.geometry("1000x680")
        self.root.minsize(600, 400)

        # State
        self._dark_mode = True
        self.theme = DARK
        self._status_visible = True
        self._recent_files = []    # list of file paths

        # Window icon color hint via title bar
        self.root.configure(bg=self.theme["bg"])

        # Build UI
        self._build_menu()
        self._build_tab_manager()
        self._build_status_bar()

        # Open a blank tab on start
        self.tab_manager.new_tab()

        # Keyboard shortcuts
        self._bind_shortcuts()

        # Close-window handler
        self.root.protocol("WM_DELETE_WINDOW", self.exit_app)

    # ── UI BUILDERS ──────────────────────────

    def _build_menu(self):
        th = self.theme
        self.menu_bar = tk.Menu(self.root,
                                bg=th["menu_bg"], fg=th["menu_fg"],
                                activebackground=th["menu_active"],
                                activeforeground=th["text"],
                                relief="flat", bd=0,
                                font=("Segoe UI", 9))
        self.root.config(menu=self.menu_bar)

        def m(label, tearoff=0):
            menu = tk.Menu(self.menu_bar, tearoff=tearoff,
                           bg=th["menu_bg"], fg=th["menu_fg"],
                           activebackground=th["accent"],
                           activeforeground="#ffffff",
                           relief="flat", bd=0,
                           font=("Segoe UI", 9))
            self.menu_bar.add_cascade(label=f" {label} ", menu=menu)
            return menu

        # FILE
        file_menu = m("File")
        file_menu.add_command(label="New Tab          Ctrl+T", command=lambda: self.tab_manager.new_tab())
        file_menu.add_command(label="New Window       Ctrl+Shift+N", command=self.new_window)
        file_menu.add_separator()
        file_menu.add_command(label="Open…            Ctrl+O", command=self.open_file)
        self.recent_menu = tk.Menu(file_menu, tearoff=0,
                                   bg=th["menu_bg"], fg=th["menu_fg"],
                                   activebackground=th["accent"],
                                   activeforeground="#ffffff",
                                   font=("Segoe UI", 9))
        file_menu.add_cascade(label="Recent Files", menu=self.recent_menu)
        file_menu.add_separator()
        file_menu.add_command(label="Save             Ctrl+S", command=self.save_file)
        file_menu.add_command(label="Save As…         Ctrl+Shift+S", command=self.save_as)
        file_menu.add_separator()
        file_menu.add_command(label="Exit             Alt+F4", command=self.exit_app)

        # EDIT
        edit_menu = m("Edit")
        edit_menu.add_command(label="Undo             Ctrl+Z", command=self.undo)
        edit_menu.add_command(label="Redo             Ctrl+Y", command=self.redo)
        edit_menu.add_separator()
        edit_menu.add_command(label="Cut              Ctrl+X", command=self.cut)
        edit_menu.add_command(label="Copy             Ctrl+C", command=self.copy)
        edit_menu.add_command(label="Paste            Ctrl+V", command=self.paste)
        edit_menu.add_command(label="Delete           Del", command=self.delete_sel)
        edit_menu.add_separator()
        edit_menu.add_command(label="Select All       Ctrl+A", command=self.select_all)
        edit_menu.add_separator()
        edit_menu.add_command(label="Find…            Ctrl+F", command=self.open_find)
        edit_menu.add_command(label="Replace…         Ctrl+H", command=self.open_replace)
        edit_menu.add_command(label="Go To Line…      Ctrl+G", command=self.goto_line)

        # FORMAT
        fmt_menu = m("Format")
        fmt_menu.add_command(label="Font…", command=self.open_font_dialog)
        fmt_menu.add_separator()
        fmt_menu.add_command(label="Zoom In          Ctrl+=", command=self.zoom_in)
        fmt_menu.add_command(label="Zoom Out         Ctrl+-", command=self.zoom_out)
        fmt_menu.add_command(label="Reset Zoom       Ctrl+0", command=self.zoom_reset)
        fmt_menu.add_separator()
        fmt_menu.add_command(label="Bold             Ctrl+B", command=lambda: self.toggle_style("bold"))
        fmt_menu.add_command(label="Italic           Ctrl+I", command=lambda: self.toggle_style("italic"))

        # VIEW
        view_menu = m("View")
        self._wrap_var = tk.BooleanVar(value=True)
        view_menu.add_checkbutton(label="Word Wrap", variable=self._wrap_var,
                                  command=self.toggle_wrap,
                                  selectcolor=th["accent"])
        self._status_var = tk.BooleanVar(value=True)
        view_menu.add_checkbutton(label="Status Bar", variable=self._status_var,
                                  command=self.toggle_status_bar,
                                  selectcolor=th["accent"])
        view_menu.add_separator()
        view_menu.add_command(label="Toggle Dark/Light Mode   Ctrl+D",
                              command=self.toggle_theme)

    def _build_tab_manager(self):
        self.tab_manager = TabManager(self.root, self)

    def _build_status_bar(self):
        self.status_bar = StatusBar(self.root, self)
        self.status_bar.pack(side="bottom", fill="x")

    def _bind_shortcuts(self):
        r = self.root
        r.bind("<Control-t>",       lambda e: self.tab_manager.new_tab())
        r.bind("<Control-o>",       lambda e: self.open_file())
        r.bind("<Control-s>",       lambda e: self.save_file())
        r.bind("<Control-S>",       lambda e: self.save_as())   # Shift+S
        r.bind("<Control-z>",       lambda e: self.undo())
        r.bind("<Control-y>",       lambda e: self.redo())
        r.bind("<Control-f>",       lambda e: self.open_find())
        r.bind("<Control-h>",       lambda e: self.open_replace())
        r.bind("<Control-g>",       lambda e: self.goto_line())
        r.bind("<Control-a>",       lambda e: self.select_all())
        r.bind("<Control-equal>",   lambda e: self.zoom_in())
        r.bind("<Control-minus>",   lambda e: self.zoom_out())
        r.bind("<Control-0>",       lambda e: self.zoom_reset())
        r.bind("<Control-d>",       lambda e: self.toggle_theme())
        r.bind("<Control-b>",       lambda e: self.toggle_style("bold"))
        r.bind("<Control-i>",       lambda e: self.toggle_style("italic"))
        r.bind("<Control-w>",       lambda e: self.close_tab())

    # ── HELPERS ──────────────────────────────

    def _current_text(self):
        tab = self.tab_manager.current_tab()
        return tab["text"] if tab else None

    def _on_text_change(self):
        self.tab_manager.mark_modified(True)
        self._update_status()

    def _update_status(self):
        tw = self._current_text()
        if not tw:
            return
        idx = tw.index("insert")
        line, col = idx.split(".")
        content = tw.get("1.0", "end-1c")
        words = len(content.split()) if content.strip() else 0
        chars = len(content)
        mode = "UTF-8  |  " + ("Dark Mode" if self._dark_mode else "Light Mode")
        self.status_bar.update(line, int(col) + 1, words, chars, mode)

    def _update_title(self):
        tab = self.tab_manager.current_tab()
        if not tab:
            
            return
        fp = tab["filepath"]
        name = os.path.basename(fp) if fp else "Untitled"
        mod = " ●" if tab["modified"] else ""
        self.root.title(f"{name}{mod}  —  Basic Notepad")

    # ── FILE OPERATIONS ───────────────────────

    def new_window(self):
        import subprocess, sys
        subprocess.Popen([sys.executable, __file__])

    def open_file(self, filepath=None):
        if not filepath:
            filepath = filedialog.askopenfilename(
                filetypes=[("Text Files", "*.txt"),
                           ("Python Files", "*.py"),
                           ("Markdown", "*.md"),
                           ("All Files", "*.*")])
        if not filepath:
            return
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            messagebox.showerror("Open Error", str(e))
            return

        # If current tab is empty/untitled, reuse it
        tab = self.tab_manager.current_tab()
        if tab and not tab["filepath"] and not tab["modified"]:
            tab["text"].delete("1.0", tk.END)
            tab["text"].insert("1.0", content)
            tab_id = self.tab_manager.current_tab_id()
            self.tab_manager.tabs[tab_id]["filepath"] = filepath
            self.tab_manager.tabs[tab_id]["modified"] = False
            name = os.path.basename(filepath)
            self.tab_manager.notebook.tab(tab_id, text=f"  {name}  ")
        else:
            self.tab_manager.new_tab(filepath=filepath, content=content)

        self._add_recent(filepath)
        self._update_title()

    def save_file(self):
        tab = self.tab_manager.current_tab()
        if not tab:
            return
        if tab["filepath"]:
            self._write_file(tab["filepath"])
        else:
            self.save_as()

    def save_as(self):
        filepath = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"),
                       ("Python Files", "*.py"),
                       ("Markdown", "*.md"),
                       ("All Files", "*.*")])
        if filepath:
            self._write_file(filepath)

    def _write_file(self, filepath):
        tab = self.tab_manager.current_tab()
        if not tab:
            return
        try:
            content = tab["text"].get("1.0", "end-1c")
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            tab_id = self.tab_manager.current_tab_id()
            self.tab_manager.tabs[tab_id]["filepath"] = filepath
            self.tab_manager.tabs[tab_id]["modified"] = False
            name = os.path.basename(filepath)
            self.tab_manager.notebook.tab(tab_id, text=f"  {name}  ")
            self._add_recent(filepath)
            self._update_title()
        except Exception as e:
            messagebox.showerror("Save Error", str(e))

    def close_tab(self, tab_id=None):
        if tab_id is None:
            tab_id = self.tab_manager.current_tab_id()
        if not tab_id or tab_id not in self.tab_manager.tabs:
            return
        tab = self.tab_manager.tabs[tab_id]
        if tab["modified"]:
            name = os.path.basename(tab["filepath"]) if tab["filepath"] else "Untitled"
            ans = messagebox.askyesnocancel("Unsaved Changes",
                                            f'"{name}" has unsaved changes. Save before closing?')
            if ans is None:
                return
            if ans:
                self.save_file()
        self.tab_manager.notebook.forget(tab_id)
        del self.tab_manager.tabs[tab_id]
        # Open a fresh tab if none left
        if not self.tab_manager.tabs:
            self.tab_manager.new_tab()

    def exit_app(self):
        for tab_id in list(self.tab_manager.tabs.keys()):
            self.tab_manager.notebook.select(tab_id)
            tab = self.tab_manager.tabs[tab_id]
            if tab["modified"]:
                name = os.path.basename(tab["filepath"]) if tab["filepath"] else "Untitled"
                ans = messagebox.askyesnocancel("Unsaved Changes",
                                                f'"{name}" has unsaved changes. Save?')
                if ans is None:
                    return
                if ans:
                    self.save_file()
        self.root.destroy()

    # ── RECENT FILES ─────────────────────────

    def _add_recent(self, filepath):
        if filepath in self._recent_files:
            self._recent_files.remove(filepath)
        self._recent_files.insert(0, filepath)
        self._recent_files = self._recent_files[:10]
        self._rebuild_recent_menu()

    def _rebuild_recent_menu(self):
        self.recent_menu.delete(0, tk.END)
        if not self._recent_files:
            self.recent_menu.add_command(label="(empty)", state="disabled")
            return
        for fp in self._recent_files:
            self.recent_menu.add_command(
                label=os.path.basename(fp),
                command=lambda f=fp: self.open_file(f))

    # ── EDIT OPERATIONS ───────────────────────

    def undo(self):
        try:
            self._current_text().edit_undo()
        except Exception:
            pass

    def redo(self):
        try:
            self._current_text().edit_redo()
        except Exception:
            pass

    def cut(self):
        tw = self._current_text()
        if tw:
            tw.event_generate("<<Cut>>")

    def copy(self):
        tw = self._current_text()
        if tw:
            tw.event_generate("<<Copy>>")

    def paste(self):
        tw = self._current_text()
        if tw:
            tw.event_generate("<<Paste>>")

    def delete_sel(self):
        tw = self._current_text()
        if tw and tw.tag_ranges("sel"):
            tw.delete("sel.first", "sel.last")

    def select_all(self):
        tw = self._current_text()
        if tw:
            tw.tag_add("sel", "1.0", tk.END)
            tw.mark_set("insert", tk.END)

    def open_find(self):
        FindReplaceDialog(self.root, self, mode="find")

    def open_replace(self):
        FindReplaceDialog(self.root, self, mode="replace")

    def goto_line(self):
        tw = self._current_text()
        if not tw:
            return
        line = simpledialog.askinteger("Go To Line", "Line number:",
                                       parent=self.root, minvalue=1)
        if line:
            tw.mark_set("insert", f"{line}.0")
            tw.see(f"{line}.0")
            tw.focus_set()

    # ── FORMAT OPERATIONS ────────────────────

    def zoom_in(self):
        tab = self.tab_manager.current_tab()
        if tab:
            tab["font_size"] = min(tab["font_size"] + 1, 48)
            tab["text"].config(font=("Consolas", tab["font_size"]))

    def zoom_out(self):
        tab = self.tab_manager.current_tab()
        if tab:
            tab["font_size"] = max(tab["font_size"] - 1, 6)
            tab["text"].config(font=("Consolas", tab["font_size"]))

    def zoom_reset(self):
        tab = self.tab_manager.current_tab()
        if tab:
            tab["font_size"] = 12
            tab["text"].config(font=("Consolas", 12))

    def toggle_style(self, style):
        """Toggle bold or italic on selected text (or whole widget font)."""
        tab = self.tab_manager.current_tab()
        if not tab:
            return
        tw = tab["text"]
        current_font = font.Font(font=tw["font"])
        weight = current_font.actual("weight")
        slant = current_font.actual("slant")

        if style == "bold":
            new_weight = "normal" if weight == "bold" else "bold"
            tw.config(font=(current_font.actual("family"),
                            tab["font_size"], new_weight, slant))
        elif style == "italic":
            new_slant = "roman" if slant == "italic" else "italic"
            tw.config(font=(current_font.actual("family"),
                            tab["font_size"], weight, new_slant))

    def open_font_dialog(self):
        """Simple font family + size picker."""
        tab = self.tab_manager.current_tab()
        if not tab:
            return

        th = self.theme
        dlg = tk.Toplevel(self.root)
        dlg.title("Font")
        dlg.configure(bg=th["bg3"])
        dlg.transient(self.root)
        dlg.resizable(False, False)

        available_fonts = sorted(font.families())

        tk.Label(dlg, text="Font Family:", bg=th["bg3"], fg=th["text"],
                 font=("Consolas", 10)).grid(row=0, column=0, sticky="w", padx=14, pady=(14, 4))

        listbox_frame = tk.Frame(dlg, bg=th["bg"])
        listbox_frame.grid(row=1, column=0, padx=14, pady=4)

        lb = tk.Listbox(listbox_frame, width=34, height=12,
                        bg=th["bg"], fg=th["text"],
                        selectbackground=th["accent"],
                        selectforeground="#fff",
                        relief="flat", bd=0,
                        font=("Consolas", 10),
                        activestyle="none")
        lb_scroll = tk.Scrollbar(listbox_frame, command=lb.yview,
                                 bg=th["bg2"], troughcolor=th["bg"])
        lb.config(yscrollcommand=lb_scroll.set)
        lb.pack(side="left")
        lb_scroll.pack(side="right", fill="y")

        for f_name in available_fonts:
            lb.insert(tk.END, f_name)

        current_family = font.Font(font=tab["text"]["font"]).actual("family")
        if current_family in available_fonts:
            idx = available_fonts.index(current_family)
            lb.selection_set(idx)
            lb.see(idx)

        tk.Label(dlg, text="Size:", bg=th["bg3"], fg=th["text"],
                 font=("Consolas", 10)).grid(row=0, column=1, sticky="w", padx=14, pady=(14, 4))
        size_var = tk.StringVar(value=str(tab["font_size"]))
        size_entry = tk.Entry(dlg, textvariable=size_var, width=6,
                              bg=th["bg"], fg=th["text"],
                              insertbackground=th["cursor"],
                              relief="flat", bd=4,
                              font=("Consolas", 11))
        size_entry.grid(row=1, column=1, padx=14, sticky="n")

        def apply_font():
            sel = lb.curselection()
            family = lb.get(sel[0]) if sel else current_family
            try:
                size = int(size_var.get())
                size = max(6, min(72, size))
            except ValueError:
                size = tab["font_size"]
            tab["text"].config(font=(family, size))
            tab["font_size"] = size
            dlg.destroy()

        tk.Button(dlg, text="Apply", command=apply_font,
                  bg=th["accent"], fg="#ffffff", relief="flat",
                  padx=16, pady=6, cursor="hand2",
                  font=("Consolas", 9, "bold")
                  ).grid(row=2, column=0, columnspan=2, pady=14)

        dlg.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - dlg.winfo_width()) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - dlg.winfo_height()) // 2
        dlg.geometry(f"+{x}+{y}")

    # ── VIEW OPERATIONS ───────────────────────

    def toggle_wrap(self):
        tab = self.tab_manager.current_tab()
        if tab:
            tab["wrap"] = self._wrap_var.get()
            tab["text"].config(wrap="word" if tab["wrap"] else "none")

    def toggle_status_bar(self):
        if self._status_var.get():
            self.status_bar.pack(side="bottom", fill="x")
        else:
            self.status_bar.pack_forget()

    def toggle_theme(self):
        self._dark_mode = not self._dark_mode
        self.theme = DARK if self._dark_mode else LIGHT
        th = self.theme

        self.root.configure(bg=th["bg"])
        self.tab_manager.retheme(th)
        self.status_bar.retheme(th)

        # Rebuild menu with new colors
        self.root.config(menu="")
        self._build_menu()
        self._update_status()


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()

    # Remove default title bar tearoff ugliness on some platforms
    try:
        root.tk.call("tk", "scaling", 1.3)   # sharper rendering on HiDPI
    except Exception:
        pass

    app = NotepadApp(root)
    root.mainloop()