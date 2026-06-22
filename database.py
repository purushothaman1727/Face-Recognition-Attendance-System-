# database.py
"""
Database Module for Face Recognition Attendance System
Handles all SQLite database operations for student management.
"""

import sys
import io

# Safely configure standard output and error encoding to prevent UnicodeEncodeError on Windows
for stream in (sys.stdout, sys.stderr):
    if stream and hasattr(stream, 'reconfigure'):
        try:
            stream.reconfigure(encoding='utf-8')
        except Exception:
            try:
                stream.reconfigure(errors='replace')
            except Exception:
                pass

import sqlite3
import os
from datetime import datetime
from typing import List, Tuple, Optional, Dict


class DatabaseManager:
    """
    Singleton-like class to manage SQLite database connections and operations.
    """
    def __init__(self, db_path: str = "database/attendance.db"):
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._connect()
        self._create_tables()

    def _connect(self):
        """Establish database connection."""
        try:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.cursor = self.conn.cursor()
            print(f"✅ Database connected: {self.db_path}")
        except sqlite3.Error as e:
            print(f"❌ Database connection error: {e}")
            raise

    def _create_tables(self):
        """Create necessary tables if they don't exist."""
        try:
            # Students Table
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS students (
                    student_id TEXT PRIMARY KEY,
                    student_name TEXT NOT NULL,
                    department TEXT,
                    year TEXT,
                    registered_date TEXT,
                    face_encoded INTEGER DEFAULT 0
                )
            ''')

            # Attendance Table (for better querying than CSV alone)
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS attendance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT,
                    student_name TEXT,
                    date TEXT,
                    time TEXT,
                    status TEXT DEFAULT 'Present',
                    FOREIGN KEY (student_id) REFERENCES students(student_id)
                )
            ''')

            self.conn.commit()
            print("✅ Database tables created successfully.")
        except sqlite3.Error as e:
            print(f"❌ Table creation error: {e}")

    def insert_student(self, student_id: str, student_name: str, 
                      department: str, year: str) -> bool:
        """Insert a new student into the database."""
        try:
            registered_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.cursor.execute('''
                INSERT INTO students 
                (student_id, student_name, department, year, registered_date)
                VALUES (?, ?, ?, ?, ?)
            ''', (student_id, student_name, department, year, registered_date))
            self.conn.commit()
            print(f"✅ Student {student_id} - {student_name} registered successfully.")
            return True
        except sqlite3.IntegrityError:
            print(f"❌ Student with ID {student_id} already exists.")
            return False
        except sqlite3.Error as e:
            print(f"❌ Error inserting student: {e}")
            return False

    def update_student(self, student_id: str, **kwargs) -> bool:
        """Update student information."""
        try:
            update_fields = []
            values = []
            for key, value in kwargs.items():
                update_fields.append(f"{key} = ?")
                values.append(value)
            values.append(student_id)

            query = f"UPDATE students SET {', '.join(update_fields)} WHERE student_id = ?"
            self.cursor.execute(query, values)
            self.conn.commit()
            return self.cursor.rowcount > 0
        except sqlite3.Error as e:
            print(f"❌ Error updating student: {e}")
            return False

    def delete_student(self, student_id: str) -> bool:
        """Delete a student from the database."""
        try:
            self.cursor.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
            self.cursor.execute("DELETE FROM attendance WHERE student_id = ?", (student_id,))
            self.conn.commit()
            return self.cursor.rowcount > 0
        except sqlite3.Error as e:
            print(f"❌ Error deleting student: {e}")
            return False

    def get_student(self, student_id: str) -> Optional[Dict]:
        """Get single student by ID."""
        try:
            self.cursor.execute("""
                SELECT student_id, student_name, department, year, registered_date 
                FROM students WHERE student_id = ?
            """, (student_id,))
            row = self.cursor.fetchone()
            if row:
                return {
                    "student_id": row[0],
                    "student_name": row[1],
                    "department": row[2],
                    "year": row[3],
                    "registered_date": row[4]
                }
            return None
        except sqlite3.Error as e:
            print(f"❌ Error fetching student: {e}")
            return None

    def get_all_students(self) -> List[Dict]:
        """Get all students."""
        try:
            self.cursor.execute("""
                SELECT student_id, student_name, department, year, registered_date, face_encoded 
                FROM students ORDER BY student_name
            """)
            rows = self.cursor.fetchall()
            return [{
                "student_id": row[0],
                "student_name": row[1],
                "department": row[2],
                "year": row[3],
                "registered_date": row[4],
                "face_encoded": row[5]
            } for row in rows]
        except sqlite3.Error as e:
            print(f"❌ Error fetching all students: {e}")
            return []

    def mark_attendance(self, student_id: str, student_name: str, status: str = "Present") -> bool:
        """Mark attendance for a student (prevents duplicate on same day)."""
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            current_time = datetime.now().strftime("%H:%M:%S")

            # Check if already marked today
            self.cursor.execute("""
                SELECT id FROM attendance 
                WHERE student_id = ? AND date = ?
            """, (student_id, today))
            
            if self.cursor.fetchone():
                print(f"⚠️ Attendance already marked for {student_id} today.")
                return False

            self.cursor.execute('''
                INSERT INTO attendance 
                (student_id, student_name, date, time, status)
                VALUES (?, ?, ?, ?, ?)
            ''', (student_id, student_name, today, current_time, status))
            self.conn.commit()
            print(f"✅ Attendance marked for {student_name} ({student_id})")
            return True
        except sqlite3.Error as e:
            print(f"❌ Error marking attendance: {e}")
            return False

    def get_attendance_by_date(self, date: str = None) -> List[Dict]:
        """Get attendance records for a specific date (default: today)."""
        try:
            if not date:
                date = datetime.now().strftime("%Y-%m-%d")
            
            self.cursor.execute("""
                SELECT a.student_id, a.student_name, a.date, a.time, a.status,
                       s.department, s.year
                FROM attendance a
                LEFT JOIN students s ON a.student_id = s.student_id
                WHERE a.date = ?
                ORDER BY a.time
            """, (date,))
            
            rows = self.cursor.fetchall()
            return [{
                "student_id": row[0],
                "student_name": row[1],
                "date": row[2],
                "time": row[3],
                "status": row[4],
                "department": row[5],
                "year": row[6]
            } for row in rows]
        except sqlite3.Error as e:
            print(f"❌ Error fetching attendance: {e}")
            return []

    def get_attendance_summary(self, date: str = None) -> Dict:
        """Get summary statistics for dashboard."""
        try:
            if not date:
                date = datetime.now().strftime("%Y-%m-%d")
            
            # Total registered students
            self.cursor.execute("SELECT COUNT(*) FROM students")
            total_students = self.cursor.fetchone()[0]

            # Present today
            self.cursor.execute("""
                SELECT COUNT(DISTINCT student_id) FROM attendance 
                WHERE date = ? AND status = 'Present'
            """, (date,))
            present_today = self.cursor.fetchone()[0]

            return {
                "total_students": total_students,
                "present_today": present_today,
                "absent_today": total_students - present_today,
                "attendance_percentage": round((present_today / total_students * 100), 2) if total_students > 0 else 0
            }
        except sqlite3.Error as e:
            print(f"❌ Error getting summary: {e}")
            return {"total_students": 0, "present_today": 0, "absent_today": 0, "attendance_percentage": 0}

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            print("✅ Database connection closed.")


# For testing the module independently
if __name__ == "__main__":
    db = DatabaseManager()
    # Test insertion
    db.insert_student("STU001", "John Doe", "Computer Science", "2025")
    print("All students:", db.get_all_students())
    db.close()