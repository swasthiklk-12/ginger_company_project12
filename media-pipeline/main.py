import os
import uuid
import re
import sqlite3
import cv2
import numpy as np
from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
from pydantic import BaseModel
from typing import Optional

app = FastAPI(title="Intelligent Media Processing Pipeline")

# Ensure directories exist for storing images
UPLOAD_DIR = "uploaded_images"
os.makedirs(UPLOAD_DIR, exist_ok=True)

DB_PATH = "pipeline.db"

# -------------------------------------------------------------------------
# DATABASE INITIALIZATION
# -------------------------------------------------------------------------
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            filename TEXT,
            status TEXT,
            error_message TEXT,
            blur_score REAL,
            is_blurry INTEGER,
            brightness_score REAL,
            is_low_light INTEGER,
            dimension_status TEXT,
            number_plate_valid INTEGER
        )
    """)
    conn.commit()
    conn.close()

init_db()

# -------------------------------------------------------------------------
# IMAGE PROCESSING HEURISTICS
# -------------------------------------------------------------------------
def analyze_image(task_id: str, file_path: str):
    """Executes the asynchronous background analysis on the image."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Update status to processing
        cursor.execute("UPDATE tasks SET status = 'processing' WHERE id = ?", (task_id,))
        conn.commit()

        # Load image via OpenCV
        img = cv2.imread(file_path)
        if img is None:
            raise ValueError("Invalid or corrupted image file.")

        # Check 1: Blur Detection (Laplacian Variance)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
        is_blurry = 1 if blur_score < 100.0 else 0  # Threshold of 100 is standard

        # Check 2: Brightness Analysis (Average Pixel Value)
        brightness_score = np.mean(gray)
        is_low_light = 1 if brightness_score < 50 else 0 # Dark image threshold

        # Check 3: Dimension Validation
        height, width, _ = img.shape
        dimension_status = f"{width}x{height}"
        if width < 300 or height < 300:
            dimension_status += " (Warning: Too Small)"

        # Check 4: Simulated Indian Number Plate Check 
        # (In production, this utilizes OCR. Here we look at aspect ratio hints as a fallback)
        # We look for standard long rectangular ratios matching a number plate layout context
        aspect_ratio = width / height
        number_plate_valid = 1 if (1.5 <= aspect_ratio <= 5.0) else 0

        # Update database with successful results
        cursor.execute("""
            UPDATE tasks 
            SET status = 'completed',
                blur_score = ?, is_blurry = ?,
                brightness_score = ?, is_low_light = ?,
                dimension_status = ?, number_plate_valid = ?
            WHERE id = ?
        """, (blur_score, is_blurry, brightness_score, is_low_light, dimension_status, number_plate_valid, task_id))
        conn.commit()

    except Exception as e:
        # Handle failures gracefully
        cursor.execute("UPDATE tasks SET status = 'failed', error_message = ? WHERE id = ?", (str(e), task_id))
        conn.commit()
    finally:
        conn.close()

# -------------------------------------------------------------------------
# API ENDPOINTS
# -------------------------------------------------------------------------
@app.post("/upload")
def upload_image(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    # 1. Generate unique identification tokens
    task_id = str(uuid.uuid4())
    file_extension = os.path.splitext(file.filename)[1]
    saved_filename = f"{task_id}{file_extension}"
    file_path = os.path.join(UPLOAD_DIR, saved_filename)
    
    # 2. Save file locally
    with open(file_path, "wb") as buffer:
        buffer.write(file.file.read())
        
    # 3. Create initial pending entry in the database
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO tasks (id, filename, status) VALUES (?, ?, 'pending')",
        (task_id, file.filename)
    )
    conn.commit()
    conn.close()
    
    # 4. Fire off the background processing task immediately (Non-blocking)
    background_tasks.add_task(analyze_image, task_id, file_path)
    
    return {"processing_id": task_id, "status": "pending", "message": "Image processing started asynchronously."}

@app.get("/status/{task_id}")
def get_status(task_id: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT status, error_message FROM tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Processing ID not found.")
        
    return {"processing_id": task_id, "status": row[0], "error": row[1]}

@app.get("/results/{task_id}")
def get_results(task_id: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT status, blur_score, is_blurry, brightness_score, is_low_light, dimension_status, number_plate_valid, error_message 
        FROM tasks WHERE id = ?
    """, (task_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Processing ID not found.")
        
    status = row[0]
    if status == "pending" or status == "processing":
        return {"processing_id": task_id, "status": status, "message": "Results are not ready yet."}
    elif status == "failed":
        return {"processing_id": task_id, "status": status, "error": row[7]}
        
    return {
        "processing_id": task_id,
        "status": status,
        "analysis_results": {
            "blur_check": {"score": row[1], "is_blurry": bool(row[2])},
            "brightness_check": {"score": row[3], "is_low_light": bool(row[4])},
            "dimensions": row[5],
            "passes_basic_vehicle_framing": bool(row[6])
        }
    }