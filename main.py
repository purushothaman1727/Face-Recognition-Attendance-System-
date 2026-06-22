# main.py
"""
Face Recognition Attendance System - Central Dashboard Launcher
Brings together registration, training, live attendance tracking, and web reporting under a unified desktop interface.
"""

import tkinter as tk
from tkinter import messagebox
import os
import sys
import subprocess
from datetime import datetime
from database import DatabaseManager


class MainDashboard:
    def __init__(self):
        self.db = DatabaseManager()
        self.root = tk.Tk()
        self.root.title("Biometric Attendance Management System")
        self.root.geometry("850x650")
        self.root.configure(bg="#0f172a")
        
        # Design Palette (Sleek Dark Mode HSL-derived colors)
        self.bg_main = "#0f172a"
        self.bg_card = "#1e293b"
        self.fg_white = "#f8fafc"
        self.fg_gray = "#94a3b8"
        
        # Button Theme Colors & Hovers
        self.color_register = "#3b82f6"       # Blue
        self.hover_register = "#2563eb"
        
        self.color_train = "#8b5cf6"          # Violet
        self.hover_train = "#7c3aed"
        
        self.color_attendance = "#10b981"     # Emerald
        self.hover_attendance = "#059669"
        
        self.color_dashboard = "#f59e0b"      # Amber
        self.hover_dashboard = "#d97706"
        
        self._build_ui()
        self.refresh_stats()
        
        # Event binding to auto-refresh statistics when returning to this dashboard
        self.root.bind("<FocusIn>", lambda event: self.refresh_stats())

    def _build_ui(self):
        """Construct the visual hierarchy of the launcher dashboard."""
        # Top Header Banner
        header = tk.Frame(self.root, bg=self.bg_main)
        header.pack(fill="x", pady=(35, 15), padx=40)
        
        title_lbl = tk.Label(header, text="👤 Biometric Attendance Hub", 
                             font=("Segoe UI", 26, "bold"), bg=self.bg_main, fg="#60a5fa")
        title_lbl.pack(anchor="w")
        
        subtitle_lbl = tk.Label(header, text="Real-time automated facial recognition & record keeping", 
                                font=("Segoe UI", 11), bg=self.bg_main, fg=self.fg_gray)
        subtitle_lbl.pack(anchor="w", pady=(2, 0))

        # Divider line
        divider = tk.Frame(self.root, bg="#334155", height=1)
        divider.pack(fill="x", padx=40, pady=(0, 20))

        # --- Statistics Frame ---
        stats_container = tk.LabelFrame(self.root, text=" TODAY'S STATISTICS ", font=("Segoe UI", 10, "bold"),
                                        bg=self.bg_main, fg="#60a5fa", padx=15, pady=15, borderwidth=1, relief="solid")
        stats_container.pack(fill="x", padx=40, pady=10)
        
        stats_grid = tk.Frame(stats_container, bg=self.bg_main)
        stats_grid.pack(fill="x")
        stats_grid.columnconfigure(0, weight=1)
        stats_grid.columnconfigure(1, weight=1)
        stats_grid.columnconfigure(2, weight=1)
        stats_grid.columnconfigure(3, weight=1)

        # Stat Card Helper
        def create_stat_card(parent, title, col):
            card = tk.Frame(parent, bg=self.bg_card, padx=12, pady=12, highlightthickness=1, highlightbackground="#334155")
            card.grid(row=0, column=col, padx=8, pady=5, sticky="nsew")
            
            title_lbl = tk.Label(card, text=title, font=("Segoe UI", 9), bg=self.bg_card, fg=self.fg_gray)
            title_lbl.pack(anchor="w")
            
            val_lbl = tk.Label(card, text="--", font=("Segoe UI", 20, "bold"), bg=self.bg_card, fg=self.fg_white)
            val_lbl.pack(anchor="w", pady=(4, 0))
            return val_lbl

        self.val_registered = create_stat_card(stats_grid, "Total Registered", 0)
        self.val_present = create_stat_card(stats_grid, "Present Today", 1)
        self.val_absent = create_stat_card(stats_grid, "Absent Today", 2)
        self.val_rate = create_stat_card(stats_grid, "Attendance Rate", 3)

        # --- Actions Frame ---
        actions_container = tk.LabelFrame(self.root, text=" QUICK ACTIONS ", font=("Segoe UI", 10, "bold"),
                                          bg=self.bg_main, fg="#60a5fa", padx=15, pady=15, borderwidth=1, relief="solid")
        actions_container.pack(fill="both", expand=True, padx=40, pady=(15, 20))
        
        actions_grid = tk.Frame(actions_container, bg=self.bg_main)
        actions_grid.pack(fill="both", expand=True, pady=10)
        
        actions_grid.rowconfigure(0, weight=1)
        actions_grid.rowconfigure(1, weight=1)
        actions_grid.columnconfigure(0, weight=1)
        actions_grid.columnconfigure(1, weight=1)

        # Action Button Helper
        def create_action_btn(parent, text, desc, color, hover, row, col, cmd):
            btn_frame = tk.Frame(parent, bg=self.bg_card, padx=10, pady=10, highlightthickness=1, highlightbackground="#334155")
            btn_frame.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
            
            # Label/Desc Container
            text_container = tk.Frame(btn_frame, bg=self.bg_card)
            text_container.pack(side="left", fill="both", expand=True, padx=10)
            
            title = tk.Label(text_container, text=text, font=("Segoe UI", 14, "bold"), bg=self.bg_card, fg=self.fg_white)
            title.pack(anchor="w", pady=(5, 0))
            
            detail = tk.Label(text_container, text=desc, font=("Segoe UI", 9), bg=self.bg_card, fg=self.fg_gray, wraplength=220, justify="left")
            detail.pack(anchor="w", pady=(2, 0))
            
            # Interactive Button
            btn = tk.Button(btn_frame, text="Launch ➔", font=("Segoe UI", 11, "bold"),
                            bg=color, fg="white", activebackground=hover, activeforeground="white",
                            relief="flat", width=12, height=2, command=cmd)
            btn.pack(side="right", padx=10, pady=10)
            
            # Bind hovers
            btn.bind("<Enter>", lambda e: btn.config(bg=hover))
            btn.bind("<Leave>", lambda e: btn.config(bg=color))
            return btn

        create_action_btn(actions_grid, "Register Student", "Add a new student details and capture face samples using webcam.",
                          self.color_register, self.hover_register, 0, 0, self.open_register)
        
        create_action_btn(actions_grid, "Train Model", "Process the captured face images to train the facial recognition system.",
                          self.color_train, self.hover_train, 0, 1, self.open_train)
        
        create_action_btn(actions_grid, "Take Attendance", "Activate webcam to automatically recognize students and log presence.",
                          self.color_attendance, self.hover_attendance, 1, 0, self.open_attendance)
        
        create_action_btn(actions_grid, "Web Dashboard", "Open the Streamlit-based web dashboard to view histories and exports.",
                          self.color_dashboard, self.hover_dashboard, 1, 1, self.open_web_dashboard)

        # Footer Status bar
        footer = tk.Frame(self.root, bg="#1e293b", height=30)
        footer.pack(fill="x", side="bottom")
        
        self.status_label = tk.Label(footer, text="System: Ready", font=("Segoe UI", 9), bg="#1e293b", fg=self.fg_gray, padx=15)
        self.status_label.pack(side="left", pady=4)
        
        refresh_btn = tk.Button(footer, text="🔄 Refresh Stats", font=("Segoe UI", 8), bg="#334155", fg=self.fg_white, 
                                relief="flat", activebackground="#475569", activeforeground="white", command=self.refresh_stats)
        refresh_btn.pack(side="right", padx=10, pady=2)

    def refresh_stats(self):
        """Update live statistics widgets from database."""
        try:
            summary = self.db.get_attendance_summary()
            
            self.val_registered.config(text=str(summary.get("total_students", 0)))
            self.val_present.config(text=str(summary.get("present_today", 0)))
            self.val_absent.config(text=str(summary.get("absent_today", 0)))
            
            rate = summary.get("attendance_percentage", 0)
            self.val_rate.config(text=f"{rate}%")
            self.status_label.config(text=f"System: Statistics updated at {datetime.now().strftime('%H:%M:%S')}")
        except Exception as e:
            self.status_label.config(text=f"System Error: Failed to load stats ({str(e)})")

    def open_register(self):
        self.status_label.config(text="System: Launching registration submodule...")
        subprocess.Popen([sys.executable, "register.py"])

    def open_train(self):
        self.status_label.config(text="System: Launching training submodule...")
        subprocess.Popen([sys.executable, "train.py"])

    def open_attendance(self):
        self.status_label.config(text="System: Launching live attendance camera...")
        subprocess.Popen([sys.executable, "attendance.py"])

    def open_web_dashboard(self):
        self.status_label.config(text="System: Launching Streamlit web dashboard...")
        try:
            # Check if streamlit is installed
            import streamlit
            # Launch asynchronously
            subprocess.Popen([sys.executable, "-m", "streamlit", "run", "dashboard.py"])
            messagebox.showinfo("Streamlit Launching", "The Streamlit Web Dashboard is opening in your default browser.")
        except ImportError:
            messagebox.showerror("Error", "Streamlit package not found!\n\nPlease install it using:\npip install streamlit")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to launch web dashboard:\n{str(e)}")

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = MainDashboard()
    app.run()