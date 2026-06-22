# add_existing_images.py
"""
Add Your Existing Face Images to the Dataset
"""

import os
import shutil
from database import DatabaseManager

def add_student_with_images(student_id, student_name, department, year, image_folder):
    """
    Add student to database and copy your existing images to dataset folder
    """
    db = DatabaseManager()
    
    # Step 1: Register student in database
    success = db.insert_student(student_id, student_name, department, year)
    
    if not success:
        print(f"❌ Student {student_id} already exists!")
        return False

    # Step 2: Create dataset folder
    student_folder = os.path.join("dataset", student_id)
    os.makedirs(student_folder, exist_ok=True)

    # Step 3: Copy your images
    if os.path.exists(image_folder):
        image_count = 0
        for file in os.listdir(image_folder):
            if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                src = os.path.join(image_folder, file)
                dst = os.path.join(student_folder, f"{student_id}_{image_count+1}.jpg")
                shutil.copy(src, dst)
                image_count += 1
        
        print(f"✅ Added {student_name} ({student_id}) - {image_count} images copied")
        return True
    else:
        print(f"❌ Image folder not found: {image_folder}")
        return False


# ============================
# HOW TO USE - Example for 20 students
# ============================

if __name__ == "__main__":
    # Change these paths according to your folders
    students_data = [
        {
            "id": "STU001",
            "name": "purushothaman",
            "dept": "Computer Science",
            "year": "2025",
            "image_path": "images/purusu.jpeg"          # ← Change this path
        },
        {
            "id": "STU002",
            "name": "saran",
            "dept": "Computer Science",
            "year": "2025",
            "image_path": "images/saran.jpeg"
        },
        # Add more students here...
    ]

    print("🚀 Adding Students with Existing Images...\n")
    
    for student in students_data:
        add_student_with_images(
            student["id"], 
            student["name"], 
            student["dept"], 
            student["year"], 
            student["image_path"]
        )

    print("\n✅ Done! Now run: python train.py")