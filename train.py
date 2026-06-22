# train.py
"""
Face Training Module
Trains all student faces from dataset folder
"""

import os
import pickle
import face_recognition
import tkinter as tk
from tkinter import ttk, messagebox
from database import DatabaseManager


class FaceTrainer:
    def __init__(self):
        self.db = DatabaseManager()
        self.dataset_dir = "dataset"
        self.models_dir = "models"
        os.makedirs(self.models_dir, exist_ok=True)

        self.encodings = []
        self.names = []
        self.student_ids = []

    def train_model(self):
        """Start the training process with GUI"""
        root = tk.Tk()
        root.title("Face Model Training")
        root.geometry("700x500")
        root.configure(bg="#0f172a")

        tk.Label(root, text="Training Face Recognition Model", 
                font=("Arial", 22, "bold"), bg="#0f172a", fg="#60a5fa").pack(pady=30)

        self.status_label = tk.Label(root, text="Loading students...", 
                                    font=("Arial", 12), bg="#0f172a", fg="#e2e8f0")
        self.status_label.pack(pady=10)

        self.progress = ttk.Progressbar(root, length=550, mode='determinate')
        self.progress.pack(pady=20)

        self.detail_label = tk.Label(root, text="", font=("Arial", 10), 
                                    bg="#0f172a", fg="#94a3b8")
        self.detail_label.pack(pady=10)

        root.update()

        try:
            self._process_training(root)
        except Exception as e:
            messagebox.showerror("Training Error", str(e))
        finally:
            root.destroy()

    def _process_training(self, root):
        students = self.db.get_all_students()
        if not students:
            messagebox.showwarning("No Students", "No students found in database!")
            return

        total_students = len(students)
        processed = 0
        total_faces = 0

        for student in students:
            student_id = student["student_id"]
            student_name = student["student_name"]
            student_folder = os.path.join(self.dataset_dir, student_id)

            self.status_label.config(text=f"Training: {student_name} ({student_id})")
            self.detail_label.config(text=f"Processing folder: {student_folder}")
            self.progress['value'] = (processed / total_students) * 100
            root.update()

            if not os.path.exists(student_folder):
                print(f"⚠️ No folder for {student_id}")
                processed += 1
                continue

            image_files = [f for f in os.listdir(student_folder) 
                          if f.lower().endswith(('.jpg', '.jpeg', '.png'))]

            for img_file in image_files:
                img_path = os.path.join(student_folder, img_file)
                try:
                    image = face_recognition.load_image_file(img_path)
                    encodings = face_recognition.face_encodings(image)

                    if encodings:
                        self.encodings.append(encodings[0])
                        self.names.append(student_name)
                        self.student_ids.append(student_id)
                        total_faces += 1
                except Exception as e:
                    print(f"Error in {img_path}: {e}")

            # Mark as trained in database
            self.db.update_student(student_id, face_encoded=1)
            processed += 1

        # Save the trained model
        if len(self.encodings) > 0:
            data = {
                "encodings": self.encodings,
                "names": self.names,
                "student_ids": self.student_ids
            }

            model_path = os.path.join(self.models_dir, "face_encodings.pkl")
            with open(model_path, "wb") as f:
                pickle.dump(data, f)

            messagebox.showinfo("✅ Training Successful!", 
                f"Training Completed Successfully!\n\n"
                f"Students Trained : {processed}\n"
                f"Total Face Encodings : {total_faces}\n\n"
                f"Model Saved at:\n{model_path}")
        else:
            messagebox.showerror("Training Failed", 
                "No valid face images found!\nPlease add students with images first.")


if __name__ == "__main__":
    trainer = FaceTrainer()
    trainer.train_model()