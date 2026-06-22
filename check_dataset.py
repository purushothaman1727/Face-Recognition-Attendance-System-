# check_dataset.py
import os
from database import DatabaseManager

print("🔍 Checking Dataset...\n")

db = DatabaseManager()
students = db.get_all_students()

print(f"Total Students in Database: {len(students)}\n")

if len(students) == 0:
    print("❌ No students found in database!")
else:
    for s in students:
        sid = s["student_id"]
        name = s["student_name"]
        folder = os.path.join("dataset", sid)
        
        if os.path.exists(folder):
            images = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
            print(f"✅ {sid} - {name} → {len(images)} images")
        else:
            print(f"❌ {sid} - {name} → No image folder found")