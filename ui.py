# ══════════════════════════════════════════════════════════════
# UI — Modern Desktop Chat Interface (CustomTkinter)
# ══════════════════════════════════════════════════════════════

import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import threading
from datetime import datetime

import config
import database
from chat_engine import ChatEngine

# ── Theme ─────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Colors
C = {
    "bg_dark":       "#1a1a2e",
    "bg_sidebar":    "#16213e",
    "bg_chat":       "#0f0f23",
    "bg_input":      "#1a1a2e",
    "bg_user_msg":   "#0077b6",
    "bg_ai_msg":     "#1e1e3f",
    "bg_table":      "#12122b",
    "bg_table_head": "#1a1a40",
    "bg_table_row1": "#15152e",
    "bg_table_row2": "#1a1a38",
    "accent":        "#00b4d8",
    "accent_green":  "#00c853",
    "accent_purple": "#7c4dff",
    "accent_orange": "#ff6d00",
    "accent_red":    "#ff1744",
    "text_primary":  "#e0e0e0",
    "text_secondary":"#90a4ae",
    "text_dim":      "#546e7a",
    "border":        "#2a2a4a",
    "white":         "#ffffff",
}


class CollegeAIAssistant(ctk.CTk):
    """Modern desktop chat application."""

    def __init__(self):
        super().__init__()
        self.title("College AI Assistant")
        self.geometry("1200x750")
        self.minsize(900, 550)
        self.configure(fg_color=C["bg_dark"])

        # Engine
        self.engine = ChatEngine()
        self.is_loading = False
        self.message_widgets = []

        # Grid layout: sidebar + main
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main()

        # Keyboard shortcuts
        self.bind("<Control-n>", lambda e: self._new_chat())
        self.bind("<Escape>", lambda e: self._clear_input())

    # ═══════════════════════════════════════════════════════════
    # Sidebar
    # ═══════════════════════════════════════════════════════════

    def _build_sidebar(self):
        """Left sidebar with logo, examples, and controls."""
        sidebar = ctk.CTkFrame(self, width=280, corner_radius=0, fg_color=C["bg_sidebar"],
                                border_width=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        # ── Logo area ─────────────────────────────────────────
        logo_frame = ctk.CTkFrame(sidebar, fg_color="transparent", height=90)
        logo_frame.pack(fill="x", padx=20, pady=(25, 5))
        logo_frame.pack_propagate(False)

        ctk.CTkLabel(logo_frame, text="College AI",
                     font=ctk.CTkFont(size=24, weight="bold"),
                     text_color=C["accent"]).pack(anchor="w")
        ctk.CTkLabel(logo_frame, text="Assistant",
                     font=ctk.CTkFont(size=24, weight="bold"),
                     text_color=C["white"]).pack(anchor="w")
        ctk.CTkLabel(logo_frame, text="Powered by Groq Cloud",
                     font=ctk.CTkFont(size=11),
                     text_color=C["text_dim"]).pack(anchor="w", pady=(2, 0))

        # ── Separator ────────────────────────────────────────
        sep = ctk.CTkFrame(sidebar, height=1, fg_color=C["border"])
        sep.pack(fill="x", padx=20, pady=15)

        # ── Quick Actions ────────────────────────────────────
        ctk.CTkLabel(sidebar, text="QUICK ACTIONS",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=C["text_dim"]).pack(anchor="w", padx=22, pady=(0, 8))

        ctk.CTkButton(sidebar, text="  New Chat", command=self._new_chat,
                      fg_color=C["accent"], hover_color="#0096c7",
                      font=ctk.CTkFont(size=13, weight="bold"),
                      height=38, corner_radius=10,
                      anchor="w").pack(fill="x", padx=20, pady=2)

        ctk.CTkButton(sidebar, text="  Settings", command=self._open_settings,
                      fg_color="#2a2a4a", hover_color="#3a3a5a",
                      font=ctk.CTkFont(size=13),
                      height=35, corner_radius=10,
                      anchor="w").pack(fill="x", padx=20, pady=2)

        ctk.CTkButton(sidebar, text="  Export Chat", command=self._export_chat,
                      fg_color="#2a2a4a", hover_color="#3a3a5a",
                      font=ctk.CTkFont(size=13),
                      height=35, corner_radius=10,
                      anchor="w").pack(fill="x", padx=20, pady=2)

        # ── Separator ────────────────────────────────────────
        sep2 = ctk.CTkFrame(sidebar, height=1, fg_color=C["border"])
        sep2.pack(fill="x", padx=20, pady=15)

        # ── Example Queries ──────────────────────────────────
        ctk.CTkLabel(sidebar, text="TRY ASKING",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=C["text_dim"]).pack(anchor="w", padx=22, pady=(0, 8))

        examples = [
            ("How many students?", "#00b4d8"),
            ("Show CSE students", "#00c853"),
            ("Top 5 by CGPA", "#7c4dff"),
            ("Attendance < 75%", "#ff6d00"),
            ("Fee defaulters", "#ff1744"),
            ("Marks of Rahul", "#00b4d8"),
            ("Dept. wise count", "#00c853"),
            ("Who is the topper?", "#7c4dff"),
        ]

        for text, color in examples:
            btn = ctk.CTkButton(
                sidebar, text=f"  {text}",
                command=lambda t=text: self._send_example(t),
                fg_color="transparent", hover_color="#2a2a4a",
                font=ctk.CTkFont(size=12),
                text_color=C["text_secondary"],
                height=30, corner_radius=8, anchor="w",
                border_width=1, border_color=C["border"],
            )
            btn.pack(fill="x", padx=20, pady=1)

        # ── Bottom info ──────────────────────────────────────
        bottom_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        bottom_frame.pack(side="bottom", fill="x", padx=20, pady=15)

        ctk.CTkLabel(bottom_frame,
                     text="Ctrl+N  New Chat\nEsc       Clear Input",
                     font=ctk.CTkFont(size=10, family="Consolas"),
                     text_color=C["text_dim"],
                     justify="left").pack(anchor="w")

    # ═══════════════════════════════════════════════════════════
    # Main Chat Area
    # ═══════════════════════════════════════════════════════════

    def _build_main(self):
        """Right side: header + chat + input."""
        main_frame = ctk.CTkFrame(self, fg_color=C["bg_chat"], corner_radius=0)
        main_frame.grid(row=0, column=1, sticky="nsew")
        main_frame.grid_rowconfigure(1, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)

        # ── Header ───────────────────────────────────────────
        header = ctk.CTkFrame(main_frame, height=55, fg_color=C["bg_dark"],
                               corner_radius=0, border_width=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(1, weight=1)

        # Title
        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.grid(row=0, column=0, sticky="w", padx=20, pady=10)

        ctk.CTkLabel(title_frame, text="Chat",
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=C["white"]).pack(side="left")

        # Status indicator
        self.status_dot = ctk.CTkLabel(title_frame, text="  ",
                                        font=ctk.CTkFont(size=8),
                                        text_color=C["accent_green"])
        self.status_dot.pack(side="left", padx=(8, 0))
        self.status_label = ctk.CTkLabel(title_frame, text="Ready",
                                          font=ctk.CTkFont(size=11),
                                          text_color=C["text_secondary"])
        self.status_label.pack(side="left")

        # Model selector (right side of header)
        model_frame = ctk.CTkFrame(header, fg_color="transparent")
        model_frame.grid(row=0, column=1, sticky="e", padx=20, pady=10)

        ctk.CTkLabel(model_frame, text="Model",
                     font=ctk.CTkFont(size=11),
                     text_color=C["text_dim"]).pack(side="left", padx=(0, 8))

        self.model_var = ctk.StringVar(value=config.GROQ_MODELS[0][1])
        self.model_menu = ctk.CTkOptionMenu(
            model_frame, variable=self.model_var,
            values=[label for _, label in config.GROQ_MODELS],
            font=ctk.CTkFont(size=12),
            fg_color="#2a2a4a", button_color="#3a3a5a",
            button_hover_color="#4a4a6a",
            dropdown_fg_color=C["bg_sidebar"],
            dropdown_hover_color="#2a2a4a",
            width=220, height=32, corner_radius=8,
        )
        self.model_menu.pack(side="left")

        # ── Chat scroll area ─────────────────────────────────
        self.chat_scroll = ctk.CTkScrollableFrame(
            main_frame, fg_color=C["bg_chat"],
            corner_radius=0,
            scrollbar_button_color="#2a2a4a",
            scrollbar_button_hover_color="#3a3a5a",
        )
        self.chat_scroll.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        self.chat_scroll.grid_columnconfigure(0, weight=1)

        # Show welcome
        self._show_welcome()

        # ── Input area ───────────────────────────────────────
        input_outer = ctk.CTkFrame(main_frame, fg_color=C["bg_dark"], height=80,
                                    corner_radius=0)
        input_outer.grid(row=2, column=0, sticky="ew")
        input_outer.grid_propagate(False)
        input_outer.grid_columnconfigure(0, weight=1)

        input_container = ctk.CTkFrame(input_outer, fg_color=C["bg_input"],
                                        corner_radius=15, border_width=1,
                                        border_color=C["border"])
        input_container.grid(row=0, column=0, sticky="ew", padx=20, pady=15)
        input_container.grid_columnconfigure(0, weight=1)

        self.input_entry = ctk.CTkEntry(
            input_container,
            placeholder_text="Ask about students, marks, attendance, fees...",
            font=ctk.CTkFont(size=14),
            fg_color="transparent", border_width=0,
            text_color=C["text_primary"],
            placeholder_text_color=C["text_dim"],
            height=40,
        )
        self.input_entry.grid(row=0, column=0, sticky="ew", padx=(15, 5), pady=5)
        self.input_entry.bind("<Return>", self._on_enter)

        self.send_btn = ctk.CTkButton(
            input_container, text="Send",
            command=self._on_send,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=C["accent"], hover_color="#0096c7",
            width=80, height=36, corner_radius=10,
        )
        self.send_btn.grid(row=0, column=1, padx=(0, 5), pady=5)

        # Focus input
        self.input_entry.focus_set()

    # ═══════════════════════════════════════════════════════════
    # Welcome Screen
    # ═══════════════════════════════════════════════════════════

    def _show_welcome(self):
        """Show welcome screen in chat area."""
        welcome = ctk.CTkFrame(self.chat_scroll, fg_color="transparent")
        welcome.grid(row=0, column=0, sticky="ew", padx=30, pady=40)
        welcome.grid_columnconfigure(0, weight=1)

        # Big icon + title
        ctk.CTkLabel(welcome, text="Welcome",
                     font=ctk.CTkFont(size=32, weight="bold"),
                     text_color=C["white"]).grid(row=0, column=0, sticky="w", pady=(0, 5))

        ctk.CTkLabel(welcome, text="Ask me anything about your college data",
                     font=ctk.CTkFont(size=16),
                     text_color=C["text_secondary"]).grid(row=1, column=0, sticky="w", pady=(0, 25))

        # Feature cards
        cards_frame = ctk.CTkFrame(welcome, fg_color="transparent")
        cards_frame.grid(row=2, column=0, sticky="ew")

        features = [
            ("Students", "150 students across 6 departments", C["accent"]),
            ("Academics", "Marks, grades, CGPA tracking", C["accent_green"]),
            ("Attendance", "Monthly subject-wise records", C["accent_purple"]),
            ("Finance", "Fee payments & pending dues", C["accent_orange"]),
        ]

        for i, (title, desc, color) in enumerate(features):
            card = ctk.CTkFrame(cards_frame, fg_color=C["bg_ai_msg"],
                                corner_radius=12, border_width=1,
                                border_color=C["border"])
            card.grid(row=0, column=i, sticky="nsew", padx=5, pady=5)
            cards_frame.grid_columnconfigure(i, weight=1)

            # Color bar at top
            bar = ctk.CTkFrame(card, height=3, fg_color=color, corner_radius=0)
            bar.pack(fill="x")

            ctk.CTkLabel(card, text=title,
                         font=ctk.CTkFont(size=14, weight="bold"),
                         text_color=C["white"]).pack(anchor="w", padx=15, pady=(12, 2))
            ctk.CTkLabel(card, text=desc,
                         font=ctk.CTkFont(size=11),
                         text_color=C["text_dim"],
                         wraplength=150, justify="left").pack(anchor="w", padx=15, pady=(0, 12))

        # Disclaimer
        ctk.CTkLabel(welcome,
                     text="AI responses may not be 100% accurate. Always verify important data.",
                     font=ctk.CTkFont(size=11),
                     text_color=C["text_dim"]).grid(row=3, column=0, sticky="w", pady=(20, 0))

        self.welcome_widget = welcome

    # ═══════════════════════════════════════════════════════════
    # Chat Logic
    # ═══════════════════════════════════════════════════════════

    def _on_enter(self, event):
        self._on_send()

    def _send_example(self, text):
        """Send an example query from sidebar."""
        self.input_entry.delete(0, "end")
        self.input_entry.insert(0, text)
        self._on_send()

    def _on_send(self):
        """Send user query."""
        query = self.input_entry.get().strip()
        if not query or self.is_loading:
            return

        # Remove welcome screen on first message
        if hasattr(self, "welcome_widget") and self.welcome_widget.winfo_exists():
            self.welcome_widget.destroy()

        self.input_entry.delete(0, "end")
        self._add_user_bubble(query)

        # Loading state
        self.is_loading = True
        self.send_btn.configure(state="disabled", text="...")
        self.status_label.configure(text="Thinking...")
        self.status_dot.configure(text_color=C["accent_orange"])

        # Loading indicator
        self.loading_widget = self._add_loading_bubble()

        # Get model
        model_label = self.model_var.get()
        model_name = config.GROQ_MODELS[0][0]
        for m_id, m_label in config.GROQ_MODELS:
            if m_label == model_label:
                model_name = m_id
                break

        thread = threading.Thread(
            target=self._process_query, args=(query, model_name), daemon=True
        )
        thread.start()

    def _process_query(self, query, model_name):
        try:
            result = self.engine.ask(query, model_override=model_name)
            self.after(0, self._display_response, result)
        except Exception as e:
            self.after(0, self._display_error, str(e))

    def _display_response(self, result):
        """Display AI response."""
        # Remove loading bubble
        if hasattr(self, "loading_widget") and self.loading_widget.winfo_exists():
            self.loading_widget.destroy()

        response = result.get("response", "No response.")
        tables = result.get("tables", [])
        resp_time = result.get("response_time", 0)

        self._add_ai_bubble(response, tables, resp_time)

        # Reset state
        self.is_loading = False
        self.send_btn.configure(state="normal", text="Send")
        self.status_label.configure(text="Ready")
        self.status_dot.configure(text_color=C["accent_green"])
        self.input_entry.focus_set()

    def _display_error(self, error_msg):
        if hasattr(self, "loading_widget") and self.loading_widget.winfo_exists():
            self.loading_widget.destroy()

        self._add_ai_bubble(f"Error: {error_msg}", [], 0)
        self.is_loading = False
        self.send_btn.configure(state="normal", text="Send")
        self.status_label.configure(text="Error occurred")
        self.status_dot.configure(text_color=C["accent_red"])

    # ═══════════════════════════════════════════════════════════
    # Chat Bubbles
    # ═══════════════════════════════════════════════════════════

    def _add_user_bubble(self, text):
        """Add a user message bubble (right-aligned, blue)."""
        row = len(self.message_widgets)

        outer = ctk.CTkFrame(self.chat_scroll, fg_color="transparent")
        outer.grid(row=row, column=0, sticky="e", padx=(80, 20), pady=(8, 2))
        self.chat_scroll.grid_columnconfigure(0, weight=1)

        # Label
        ctk.CTkLabel(outer, text="You",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=C["accent"]).pack(anchor="e", padx=5)

        # Bubble
        bubble = ctk.CTkFrame(outer, fg_color=C["bg_user_msg"], corner_radius=16)
        bubble.pack(anchor="e")

        ctk.CTkLabel(bubble, text=text,
                     font=ctk.CTkFont(size=13),
                     text_color=C["white"],
                     wraplength=500, justify="left").pack(padx=18, pady=12)

        self.message_widgets.append(outer)
        self._scroll_to_bottom()

    def _add_ai_bubble(self, text, tables=None, resp_time=0):
        """Add an AI response bubble (left-aligned, dark)."""
        row = len(self.message_widgets)

        outer = ctk.CTkFrame(self.chat_scroll, fg_color="transparent")
        outer.grid(row=row, column=0, sticky="w", padx=(20, 80), pady=(8, 2))

        # Label
        label_frame = ctk.CTkFrame(outer, fg_color="transparent")
        label_frame.pack(anchor="w", padx=5)

        ctk.CTkLabel(label_frame, text="AI Assistant",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=C["accent_green"]).pack(side="left")

        if resp_time:
            ctk.CTkLabel(label_frame, text=f"  {resp_time}s",
                         font=ctk.CTkFont(size=10),
                         text_color=C["text_dim"]).pack(side="left")

        # Bubble
        bubble = ctk.CTkFrame(outer, fg_color=C["bg_ai_msg"], corner_radius=16,
                               border_width=1, border_color=C["border"])
        bubble.pack(anchor="w")

        ctk.CTkLabel(bubble, text=text,
                     font=ctk.CTkFont(size=13),
                     text_color=C["text_primary"],
                     wraplength=600, justify="left").pack(padx=18, pady=12)

        # Copy button
        copy_btn = ctk.CTkButton(
            bubble, text="Copy", width=50, height=22,
            font=ctk.CTkFont(size=10),
            fg_color="transparent", hover_color="#2a2a4a",
            text_color=C["text_dim"], corner_radius=6,
            border_width=1, border_color=C["border"],
            command=lambda: self._copy_text(text),
        )
        copy_btn.pack(anchor="e", padx=10, pady=(0, 8))

        # Tables
        if tables:
            for table in tables:
                if not table.get("success") or not table.get("rows"):
                    continue
                self._add_table_widget(outer, table)

        self.message_widgets.append(outer)
        self._scroll_to_bottom()

    def _add_loading_bubble(self):
        """Add a loading indicator bubble."""
        row = len(self.message_widgets)

        outer = ctk.CTkFrame(self.chat_scroll, fg_color="transparent")
        outer.grid(row=row, column=0, sticky="w", padx=(20, 80), pady=(8, 2))

        bubble = ctk.CTkFrame(outer, fg_color=C["bg_ai_msg"], corner_radius=16,
                               border_width=1, border_color=C["border"])
        bubble.pack(anchor="w")

        loading_label = ctk.CTkLabel(bubble, text="Thinking...",
                                      font=ctk.CTkFont(size=13),
                                      text_color=C["accent"])
        loading_label.pack(padx=18, pady=12)

        # Animate dots
        self._animate_loading(loading_label, 0)

        self.message_widgets.append(outer)
        self._scroll_to_bottom()
        return outer

    def _animate_loading(self, label, count):
        """Animate loading dots."""
        if not label.winfo_exists():
            return
        dots = "." * ((count % 3) + 1)
        label.configure(text=f"Thinking{dots}")
        self.after(400, self._animate_loading, label, count + 1)

    def _add_table_widget(self, parent, table):
        """Add a styled data table."""
        label = table.get("label", "Results")
        columns = table.get("columns", [])
        rows = table.get("rows", [])
        row_count = table.get("row_count", len(rows))

        if not columns or not rows:
            return

        table_frame = ctk.CTkFrame(parent, fg_color=C["bg_table"], corner_radius=12,
                                    border_width=1, border_color=C["border"])
        table_frame.pack(anchor="w", pady=(8, 4), fill="x")

        # Table header bar
        header_bar = ctk.CTkFrame(table_frame, fg_color=C["bg_table_head"],
                                   corner_radius=0, height=36)
        header_bar.pack(fill="x")
        header_bar.pack_propagate(False)

        ctk.CTkLabel(header_bar, text=f"  {label}",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=C["accent_purple"]).pack(side="left", padx=10)

        ctk.CTkLabel(header_bar, text=f"{row_count} records  ",
                     font=ctk.CTkFont(size=11),
                     text_color=C["text_dim"]).pack(side="right", padx=10)

        # Export buttons
        btn_bar = ctk.CTkFrame(header_bar, fg_color="transparent")
        btn_bar.pack(side="right")

        ctk.CTkButton(btn_bar, text="CSV", width=40, height=22,
                      font=ctk.CTkFont(size=10),
                      fg_color="transparent", hover_color="#2a2a4a",
                      text_color=C["accent_green"], corner_radius=5,
                      command=lambda: self._export_table_csv(table)).pack(side="left", padx=2)

        ctk.CTkButton(btn_bar, text="Copy", width=40, height=22,
                      font=ctk.CTkFont(size=10),
                      fg_color="transparent", hover_color="#2a2a4a",
                      text_color=C["text_secondary"], corner_radius=5,
                      command=lambda: self._copy_table(table)).pack(side="left", padx=2)

        # Table content using grid
        content = ctk.CTkFrame(table_frame, fg_color="transparent")
        content.pack(fill="x", padx=2, pady=2)

        # Column headers
        for j, col in enumerate(columns):
            display_name = col.replace("_", " ").title()
            cell = ctk.CTkLabel(content, text=display_name,
                                font=ctk.CTkFont(size=11, weight="bold"),
                                text_color=C["accent"],
                                anchor="w")
            cell.grid(row=0, column=j, sticky="ew", padx=8, pady=6)
            content.grid_columnconfigure(j, weight=1)

        # Separator
        sep = ctk.CTkFrame(content, height=1, fg_color=C["border"])
        sep.grid(row=1, column=0, columnspan=len(columns), sticky="ew", padx=5)

        # Data rows
        max_display = min(len(rows), 25)
        for i in range(max_display):
            row = rows[i]
            bg = C["bg_table_row1"] if i % 2 == 0 else C["bg_table_row2"]

            for j in range(len(columns)):
                val = str(row[j]) if j < len(row) and row[j] is not None else ""
                if len(val) > 35:
                    val = val[:32] + "..."

                cell = ctk.CTkLabel(content, text=val,
                                    font=ctk.CTkFont(size=11),
                                    text_color=C["text_primary"],
                                    anchor="w")
                cell.grid(row=i + 2, column=j, sticky="ew", padx=8, pady=3)

        if row_count > max_display:
            ctk.CTkLabel(content, text=f"... +{row_count - max_display} more rows",
                         font=ctk.CTkFont(size=10),
                         text_color=C["text_dim"]).grid(
                row=max_display + 2, column=0, columnspan=len(columns),
                sticky="w", padx=8, pady=5)

    # ═══════════════════════════════════════════════════════════
    # Helpers
    # ═══════════════════════════════════════════════════════════

    def _scroll_to_bottom(self):
        self.after(50, lambda: self.chat_scroll._parent_canvas.yview_moveto(1.0))

    def _clear_input(self):
        self.input_entry.delete(0, "end")

    def _copy_text(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status_label.configure(text="Copied!")
        self.after(2000, lambda: self.status_label.configure(text="Ready"))

    def _copy_table(self, table):
        columns = table.get("columns", [])
        rows = table.get("rows", [])
        text = "\t".join(columns) + "\n"
        for row in rows:
            text += "\t".join(str(v) if v is not None else "" for v in row) + "\n"
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status_label.configure(text="Table copied!")
        self.after(2000, lambda: self.status_label.configure(text="Ready"))

    def _export_table_csv(self, table):
        import csv
        import io
        columns = table.get("columns", [])
        rows = table.get("rows", [])
        label = table.get("label", "export")

        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"{label.replace(' ', '_')}.csv",
        )
        if filepath:
            with open(filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(columns)
                for row in rows:
                    writer.writerow(row)
            self.status_label.configure(text="CSV exported!")
            self.after(2000, lambda: self.status_label.configure(text="Ready"))

    # ═══════════════════════════════════════════════════════════
    # Actions
    # ═══════════════════════════════════════════════════════════

    def _new_chat(self):
        self.engine.clear_history()
        for w in self.message_widgets:
            if w.winfo_exists():
                w.destroy()
        self.message_widgets = []
        if hasattr(self, "welcome_widget") and self.welcome_widget.winfo_exists():
            self.welcome_widget.destroy()
        self._show_welcome()
        self.input_entry.focus_set()
        self.status_label.configure(text="New chat started")
        self.after(2000, lambda: self.status_label.configure(text="Ready"))

    def _export_chat(self):
        if not self.message_widgets:
            messagebox.showinfo("Export", "No chat to export.")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")],
            initialfile=f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
        )
        if filepath:
            lines = ["College AI Assistant - Chat Export\n", "=" * 50 + "\n\n"]
            for msg in self.engine.conversation_history:
                role = "You" if msg["role"] == "user" else "AI"
                lines.append(f"[{role}]\n{msg['content']}\n\n")
            with open(filepath, "w", encoding="utf-8") as f:
                f.writelines(lines)
            self.status_label.configure(text="Chat exported!")
            self.after(2000, lambda: self.status_label.configure(text="Ready"))

    def _open_settings(self):
        SettingsDialog(self)


class SettingsDialog(ctk.CTkToplevel):
    """Modern settings dialog."""

    def __init__(self, parent):
        super().__init__(parent)
        self.title("Settings")
        self.geometry("520x500")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.configure(fg_color=C["bg_dark"])

        # Center on parent
        self.after(10, lambda: self._center(parent))

        cfg = config.load_config()

        # Content
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=30, pady=25)

        ctk.CTkLabel(content, text="Settings",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color=C["white"]).pack(anchor="w", pady=(0, 20))

        # API Key
        ctk.CTkLabel(content, text="Groq API Key",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=C["text_primary"]).pack(anchor="w")
        ctk.CTkLabel(content, text="Free key from console.groq.com",
                     font=ctk.CTkFont(size=11),
                     text_color=C["text_dim"]).pack(anchor="w", pady=(0, 5))

        self.api_key_var = ctk.StringVar(value=cfg.get("groq_api_key", ""))
        ctk.CTkEntry(content, textvariable=self.api_key_var,
                     font=ctk.CTkFont(size=13), show="*",
                     height=38, corner_radius=10,
                     fg_color=C["bg_ai_msg"],
                     border_color=C["border"]).pack(fill="x", pady=(0, 15))

        # Model
        ctk.CTkLabel(content, text="Default Model",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=C["text_primary"]).pack(anchor="w")

        self.model_var = ctk.StringVar(value=cfg.get("groq_model", "llama-3.3-70b-versatile"))
        ctk.CTkOptionMenu(content, variable=self.model_var,
                          values=[m for m, _ in config.GROQ_MODELS],
                          font=ctk.CTkFont(size=12),
                          fg_color=C["bg_ai_msg"],
                          button_color="#3a3a5a",
                          dropdown_fg_color=C["bg_sidebar"],
                          height=35, corner_radius=10).pack(fill="x", pady=(5, 15))

        # Temperature
        ctk.CTkLabel(content, text="Temperature (factual ← → creative)",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=C["text_primary"]).pack(anchor="w")

        self.temp_var = ctk.DoubleVar(value=cfg.get("temperature", 0.1))
        ctk.CTkSlider(content, from_=0, to=1, number_of_steps=10,
                      variable=self.temp_var,
                      fg_color=C["border"], progress_color=C["accent"],
                      button_color=C["accent"], button_hover_color="#0096c7",
                      width=300).pack(anchor="w", pady=(5, 15))

        # Timeout
        ctk.CTkLabel(content, text="Timeout (seconds)",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=C["text_primary"]).pack(anchor="w")

        self.timeout_var = ctk.StringVar(value=str(cfg.get("timeout", 60)))
        ctk.CTkEntry(content, textvariable=self.timeout_var,
                     font=ctk.CTkFont(size=13), width=100,
                     height=35, corner_radius=10,
                     fg_color=C["bg_ai_msg"],
                     border_color=C["border"]).pack(anchor="w", pady=(5, 20))

        # Buttons
        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x")

        ctk.CTkButton(btn_frame, text="Save", command=self._save,
                      font=ctk.CTkFont(size=13, weight="bold"),
                      fg_color=C["accent_green"], hover_color="#00a846",
                      height=38, corner_radius=10, width=120).pack(side="right", padx=5)

        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy,
                      font=ctk.CTkFont(size=13),
                      fg_color="#2a2a4a", hover_color="#3a3a5a",
                      height=38, corner_radius=10, width=100).pack(side="right", padx=5)

        ctk.CTkButton(btn_frame, text="Reset Database", command=self._reset_db,
                      font=ctk.CTkFont(size=12),
                      fg_color=C["accent_red"], hover_color="#d50000",
                      height=35, corner_radius=10, width=130).pack(side="left")

    def _center(self, parent):
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    def _save(self):
        try:
            timeout = int(self.timeout_var.get())
        except ValueError:
            timeout = 60

        cfg = {
            "groq_api_key": self.api_key_var.get().strip(),
            "groq_model": self.model_var.get(),
            "temperature": self.temp_var.get(),
            "max_tokens": 512,
            "timeout": timeout,
        }
        config.save_config(cfg)
        messagebox.showinfo("Settings", "Settings saved successfully!")
        self.destroy()

    def _reset_db(self):
        if messagebox.askyesno("Reset Database",
                               "Delete all data and re-create with fresh sample data?"):
            import os
            try:
                if os.path.exists(database.DB_PATH):
                    os.remove(database.DB_PATH)
                database.init_database()
                messagebox.showinfo("Reset", "Database reset with fresh data!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed: {e}")
