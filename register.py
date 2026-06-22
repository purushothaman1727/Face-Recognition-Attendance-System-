# register.py
"""
Student Registration Module
- GUI for registering new students
- Captures 50 face samples using webcam
- Saves images in dataset/<student_id>/
- Updates database
"""

import os
import cv2
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import numpy as np
from datetime import datetime
import time

# Import our database manager
from database import DatabaseManager


class StudentRegister:
    def __init__(self):
        self.db = DatabaseManager()
        self.cap = None
        self.is_capturing = False
        self.captured_count = 0
        self.student_id = None
        self.student_name = None
        self.dataset_dir = "dataset"
        os.makedirs(self.dataset_dir, exist_ok=True)

    def start_registration(self):
        """Launch the registration GUI window."""
        self.root = tk.Tk()
        self.root.title("Register New Student")
        self.root.geometry("900x700")
        self.root.configure(bg="#0f172a")

        # Title
        title = tk.Label(self.root, text="Student Registration", 
                        font=("Arial", 24, "bold"), bg="#0f172a", fg="#60a5fa")
        title.pack(pady=20)

        # Form Frame
        form_frame = tk.Frame(self.root, bg="#1e2937", padx=20, pady=20)
        form_frame.pack(pady=10, padx=50, fill="x")

        # Student ID
        tk.Label(form_frame, text="Student ID:", font=("Arial", 12), bg="#1e2937", fg="white").grid(row=0, column=0, sticky="w", pady=8)
        self.entry_id = tk.Entry(form_frame, font=("Arial", 12), width=30)
        self.entry_id.grid(row=0, column=1, pady=8, padx=10)

        # Student Name
        tk.Label(form_frame, text="Full Name:", font=("Arial", 12), bg="#1e2937", fg="white").grid(row=1, column=0, sticky="w", pady=8)
        self.entry_name = tk.Entry(form_frame, font=("Arial", 12), width=30)
        self.entry_name.grid(row=1, column=1, pady=8, padx=10)

        # Department
        tk.Label(form_frame, text="Department:", font=("Arial", 12), bg="#1e2937", fg="white").grid(row=2, column=0, sticky="w", pady=8)
        self.entry_dept = tk.Entry(form_frame, font=("Arial", 12), width=30)
        self.entry_dept.grid(row=2, column=1, pady=8, padx=10)
        self.entry_dept.insert(0, "Computer Science")

        # Year
        tk.Label(form_frame, text="Year:", font=("Arial", 12), bg="#1e2937", fg="white").grid(row=3, column=0, sticky="w", pady=8)
        self.entry_year = tk.Entry(form_frame, font=("Arial", 12), width=30)
        self.entry_year.grid(row=3, column=1, pady=8, padx=10)
        self.entry_year.insert(0, "2025")

        # Buttons
        btn_frame = tk.Frame(self.root, bg="#0f172a")
        btn_frame.pack(pady=20)

        self.btn_register = tk.Button(btn_frame, text="Start Registration & Capture Faces", 
                                     font=("Arial", 12, "bold"), bg="#3b82f6", fg="white",
                                     width=30, height=2, command=self.start_capture_process)
        self.btn_register.pack(pady=5)

        self.btn_cancel = tk.Button(btn_frame, text="Cancel", font=("Arial", 12), 
                                   bg="#ef4444", fg="white", width=15, command=self.safe_destroy)
        self.btn_cancel.pack(pady=5)

        # Camera Preview Area
        self.camera_label = tk.Label(self.root, bg="black", width=640, height=480)
        self.camera_label.pack(pady=20)

        self.status_label = tk.Label(self.root, text="Status: Ready", font=("Arial", 11), 
                                    bg="#0f172a", fg="#94a3b8")
        self.status_label.pack(pady=5)

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

    def start_capture_process(self):
        """Validate input and start face capture."""
        self.student_id = self.entry_id.get().strip()
        self.student_name = self.entry_name.get().strip()
        department = self.entry_dept.get().strip()
        year = self.entry_year.get().strip()

        if not self.student_id or not self.student_name:
            messagebox.showerror("Error", "Student ID and Name are required!")
            return

        # Check if student already exists
        if self.db.get_student(self.student_id):
            messagebox.showerror("Error", f"Student with ID {self.student_id} already exists!")
            return

        # Insert into database first
        if not self.db.insert_student(self.student_id, self.student_name, department, year):
            return

        # Create student-specific folder
        self.student_folder = os.path.join(self.dataset_dir, self.student_id)
        os.makedirs(self.student_folder, exist_ok=True)

        self.captured_count = 0
        self.is_capturing = True

        self.btn_register.config(state="disabled")
        self.status_label.config(text="Status: Opening Camera...")

        # Start webcam
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            messagebox.showerror("Error", "Cannot open webcam!")
            self.cleanup()
            return

        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.status_label.config(text=f"Status: Capturing faces... {self.captured_count}/50")
        
        # Start non-blocking capture loop
        self.capture_step()

    def capture_step(self):
        """Processes a single frame and schedules the next step."""
        if not self.is_capturing or self.captured_count >= 50:
            self.finish_registration()
            return

        try:
            ret, frame = self.cap.read()
            if not ret:
                self.finish_registration()
                return

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(gray, 1.3, 5)

            display_frame = frame.copy()

            if len(faces) > 0:
                for (x, y, w, h) in faces[:1]:  # Take first detected face
                    cv2.rectangle(display_frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                    
                    # Save image every few frames to avoid too similar images
                    if self.captured_count < 50 and (self.captured_count % 2 == 0 or self.captured_count < 10):
                        img_path = os.path.join(self.student_folder, f"{self.student_id}_{self.captured_count + 1}.jpg")
                        face_crop = frame[y:y+h, x:x+w]
                        cv2.imwrite(img_path, face_crop)
                        self.captured_count += 1

            # Convert for Tkinter
            rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(rgb_frame)
            img = img.resize((640, 480))
            imgtk = ImageTk.PhotoImage(image=img)

            if hasattr(self, 'root') and self.root.winfo_exists():
                self.camera_label.imgtk = imgtk
                self.camera_label.configure(image=imgtk)
                self.status_label.config(
                    text=f"Status: Capturing faces... {self.captured_count}/50"
                )
                self.root.after(100, self.capture_step)
            else:
                self.cleanup()
        except Exception as e:
            print(f"Error in capture step: {e}")
            self.finish_registration()

    def finish_registration(self):
        """Finalize registration."""
        if self.cap:
            self.cap.release()

        # Check if window/root still exists to avoid TclErrors
        root_exists = hasattr(self, 'root') and self.root.winfo_exists()

        if self.captured_count >= 30:  # At least 30 good images
            if root_exists:
                messagebox.showinfo("Success", 
                    f"✅ Student {self.student_name} registered successfully!\n"
                    f"Captured {self.captured_count} face images.")
            self.safe_destroy()
        else:
            if root_exists:
                messagebox.showwarning("Warning", 
                    f"Only {self.captured_count} images captured.\n"
                    "Please register again for better accuracy.")
            # Optionally delete from DB if too few images
            self.db.delete_student(self.student_id)
            self.safe_destroy()

    def on_closing(self):
        """Clean up on window close."""
        self.cleanup()
        self.safe_destroy()

    def safe_destroy(self):
        """Safely destroy the Tkinter window."""
        try:
            if hasattr(self, 'root') and self.root.winfo_exists():
                self.root.destroy()
        except Exception:
            pass

    def cleanup(self):
        """Release resources."""
        self.is_capturing = False
        if self.cap:
            self.cap.release()


# For testing this module independently
if __name__ == "__main__":
    register = StudentRegister()
    register.start_registration()