# dashboard.py
import streamlit as st
import pandas as pd
from datetime import datetime
import face_recognition
import cv2
import numpy as np
import os
import sqlite3
from database import DatabaseManager

st.set_page_config(page_title="Attendance Dashboard", layout="wide")
st.title("👨‍💼 Face Recognition Attendance System")

# Sidebar
st.sidebar.header("Navigation")
page = st.sidebar.radio("Go to", ["Live Attendance", "Today's Records", "All Records", "Train New Faces"])

if page == "Live Attendance":
    st.header("Live Camera Attendance")
    
    # Load model encodings
    model_path = "models/face_encodings.pkl"
    known_encodings = []
    known_names = []
    known_ids = []
    if os.path.exists(model_path):
        import pickle
        try:
            with open(model_path, "rb") as f:
                data = pickle.load(f)
            known_encodings = data["encodings"]
            known_names = data["names"]
            known_ids = data["student_ids"]
            st.success(f"Loaded {len(known_encodings)} face encodings from model.")
        except Exception as e:
            st.error(f"Error loading model: {e}")
    else:
        st.warning("No trained model found! Please train the model using main.py first.")

    run = st.checkbox("Start Camera")
    
    if run:
        cap = cv2.VideoCapture(0)
        stframe = st.empty()
        recognized_session = set()
        
        while run:
            ret, frame = cap.read()
            if not ret:
                st.error("Camera error")
                break
                
            # Resize for faster recognition
            small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
            rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            
            # Find face locations and encodings
            face_locations = face_recognition.face_locations(rgb_small_frame)
            face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
            
            for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                top *= 2
                right *= 2
                bottom *= 2
                left *= 2
                
                name = "Unknown"
                student_id = "Unknown"
                
                if len(known_encodings) > 0:
                    matches = face_recognition.compare_faces(known_encodings, face_encoding, tolerance=0.5)
                    if True in matches:
                        first_match_index = matches.index(True)
                        name = known_names[first_match_index]
                        student_id = known_ids[first_match_index]
                        
                        # Mark attendance in database
                        if student_id not in recognized_session:
                            db = DatabaseManager()
                            if db.mark_attendance(student_id, name):
                                recognized_session.add(student_id)
                            db.close()
                
                color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                cv2.putText(frame, f"{name} ({student_id})", (left, top - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            
            stframe.image(frame, channels="BGR", use_container_width=True)
        
        cap.release()

elif page == "Today's Records":
    st.header(f"Attendance - {datetime.now().date()}")
    
    db = DatabaseManager()
    today_str = datetime.now().strftime("%Y-%m-%d")
    records = db.get_attendance_by_date(today_str)
    db.close()
    
    if records:
        df = pd.DataFrame(records)
        df.columns = [col.replace('_', ' ').title() for col in df.columns]
        st.dataframe(df, use_container_width=True)
        st.success(f"Total Present Today: {len(df)}")
    else:
        st.warning("No attendance recorded today yet.")

elif page == "All Records":
    st.header("All Attendance Records")
    
    try:
        conn = sqlite3.connect("database/attendance.db")
        dates_df = pd.read_sql_query("SELECT DISTINCT date FROM attendance ORDER BY date DESC", conn)
        dates = dates_df["date"].tolist()
        
        if dates:
            selected_date = st.selectbox("Select Date to View", dates)
            
            # Query records for selected date
            query = """
                SELECT a.student_id, a.student_name, a.time, a.status, s.department, s.year
                FROM attendance a
                LEFT JOIN students s ON a.student_id = s.student_id
                WHERE a.date = ?
                ORDER BY a.time DESC
            """
            df = pd.read_sql_query(query, conn, params=(selected_date,))
            df.columns = [col.replace('_', ' ').title() for col in df.columns]
            st.dataframe(df, use_container_width=True)
            
            # Export to CSV button
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Export to CSV",
                data=csv,
                file_name=f"attendance_{selected_date}.csv",
                mime="text/csv",
            )
        else:
            st.info("No records found in database.")
        conn.close()
    except Exception as e:
        st.error(f"Failed to load records from database: {e}")

elif page == "Train New Faces":
    st.header("Register & Train Student Faces")
    st.info("To add new students and train models, please launch the desktop launcher dashboard (`main.py`), which handles high-speed camera frame capture and local model training safely.")

# Footer
st.sidebar.info("Made with ❤️ using Streamlit + face_recognition")