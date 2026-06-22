# attendance.py
"""
Face Recognition Attendance Module
- Loads trained encodings
- Opens webcam for real-time recognition
- Marks attendance automatically
- Prevents duplicate attendance on same day
"""

import os
import cv2
import pickle
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
from datetime import datetime
import time

# Import Database
from database import DatabaseManager


class FaceAttendance:
    def __init__(self):
        self.db = DatabaseManager()
        self.cap = None
        self.is_running = False
        self.known_encodings = []
        self.known_names = []
        self.known_ids = []
        self.model_path = "models/face_encodings.pkl"
        
        # Create necessary directories
        os.makedirs("models", exist_ok=True)
        os.makedirs("attendance", exist_ok=True)

    def load_trained_model(self) -> bool:
        """Load face encodings from pickle file."""
        try:
            if not os.path.exists(self.model_path):
                messagebox.showerror("Error", "Trained model not found!\nPlease train the model first.")
                return False

            with open(self.model_path, "rb") as f:
                data = pickle.load(f)
            
            self.known_encodings = data["encodings"]
            self.known_names = data["names"]
            self.known_ids = data["student_ids"]
            
            print(f"✅ Loaded {len(self.known_encodings)} face encodings")
            return True
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load model: {str(e)}")
            return False

    def start_attendance(self):
        """Launch the Attendance GUI."""
        self.root = tk.Tk()
        self.root.title("Take Attendance")
        self.root.geometry("1000x700")
        self.root.configure(bg="#0f172a")

        # Title
        tk.Label(self.root, text="Face Recognition Attendance", 
                font=("Arial", 24, "bold"), bg="#0f172a", fg="#60a5fa").pack(pady=20)

        # Status Frame
        status_frame = tk.Frame(self.root, bg="#1e2937", padx=20, pady=10)
        status_frame.pack(pady=10, fill="x", padx=50)

        self.status_label = tk.Label(status_frame, text="Status: Ready", 
                                    font=("Arial", 12), bg="#1e2937", fg="#94a3b8")
        self.status_label.pack()

        self.count_label = tk.Label(status_frame, text="Recognized Today: 0", 
                                   font=("Arial", 12), bg="#1e2937", fg="#22c55e")
        self.count_label.pack()

        # Camera Area
        self.camera_label = tk.Label(self.root, bg="black")
        self.camera_label.pack(pady=10)

        # Control Buttons
        btn_frame = tk.Frame(self.root, bg="#0f172a")
        btn_frame.pack(pady=15)

        self.btn_start = tk.Button(btn_frame, text="Start Camera", font=("Arial", 12, "bold"),
                                  bg="#22c55e", fg="white", width=15, height=2,
                                  command=self.start_camera)
        self.btn_start.pack(side="left", padx=10)

        self.btn_stop = tk.Button(btn_frame, text="Stop Camera", font=("Arial", 12, "bold"),
                                 bg="#ef4444", fg="white", width=15, height=2,
                                 command=self.stop_camera, state="disabled")
        self.btn_stop.pack(side="left", padx=10)

        tk.Button(btn_frame, text="Close", font=("Arial", 12), bg="#64748b", 
                 fg="white", width=12, command=self.on_closing).pack(side="left", padx=10)

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

    def start_camera(self):
        """Start webcam and recognition."""
        if not self.load_trained_model():
            return

        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            messagebox.showerror("Error", "Cannot access webcam!")
            return

        self.is_running = True
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        self.status_label.config(text="Status: Camera Running - Looking for faces...")

        self.recognized_today = set()
        self.process_frame_step()

    def process_frame_step(self):
        """Processes a single frame and schedules the next step."""
        if not self.is_running:
            return

        try:
            ret, frame = self.cap.read()
            if not ret:
                self.stop_camera()
                return

            # Resize for faster processing
            small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
            rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

            # Find faces
            face_locations = []
            try:
                import face_recognition
                face_locations = face_recognition.face_locations(rgb_small_frame, model="hog")
            except ImportError:
                # Fallback to OpenCV if face_recognition not available
                gray = cv2.cvtColor(small_frame, cv2.COLOR_BGR2GRAY)
                face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
                faces = face_cascade.detectMultiScale(gray, 1.1, 4)
                face_locations = [(y, x+w, y+h, x) for (x,y,w,h) in faces]

            display_frame = frame.copy()

            for (top, right, bottom, left) in face_locations:
                # Scale back up
                top *= 2
                right *= 2
                bottom *= 2
                left *= 2

                name = "Unknown"
                student_id = "Unknown"

                # Get encoding
                try:
                    import face_recognition
                    face_encoding = face_recognition.face_encodings(rgb_small_frame, [(top//2, right//2, bottom//2, left//2)])[0]
                    
                    # Compare with known faces
                    matches = face_recognition.compare_faces(self.known_encodings, face_encoding, tolerance=0.5)

                    if True in matches:
                        first_match_index = matches.index(True)
                        name = self.known_names[first_match_index]
                        student_id = self.known_ids[first_match_index]

                        # Mark attendance
                        if student_id not in self.recognized_today:
                            if self.db.mark_attendance(student_id, name):
                                self.recognized_today.add(student_id)
                                if hasattr(self, 'root') and self.root.winfo_exists():
                                    self.count_label.config(text=f"Recognized Today: {len(self.recognized_today)}")
                except Exception as e:
                    print(f"Error in encoding/matching: {e}")

                # Draw rectangle and label
                color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
                cv2.rectangle(display_frame, (left, top), (right, bottom), color, 2)
                cv2.putText(display_frame, f"{name} ({student_id})", (left, top - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

            # Convert to Tkinter format
            rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(rgb_frame)
            img = img.resize((800, 500))
            imgtk = ImageTk.PhotoImage(image=img)

            if hasattr(self, 'root') and self.root.winfo_exists():
                self.camera_label.imgtk = imgtk
                self.camera_label.configure(image=imgtk)
                # Schedule next frame after 33ms (~30 FPS)
                self.root.after(33, self.process_frame_step)
            else:
                self.is_running = False
                if self.cap:
                    self.cap.release()
        except Exception as e:
            print(f"Error in frame process step: {e}")
            self.stop_camera()

    def stop_camera(self):
        """Stop the camera."""
        self.is_running = False
        if self.cap:
            self.cap.release()
        if hasattr(self, 'root') and self.root.winfo_exists():
            self.btn_start.config(state="normal")
            self.btn_stop.config(state="disabled")
            self.status_label.config(text="Status: Camera Stopped")

    def on_closing(self):
        """Clean up on close."""
        self.is_running = False
        if self.cap:
            self.cap.release()
        try:
            self.db.close()
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass


# For standalone testing
if __name__ == "__main__":
    attendance = FaceAttendance()
    attendance.start_attendance()