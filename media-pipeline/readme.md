# Intelligent Media Processing Pipeline 🚀

## Overview
This repository contains a backend API designed to accept uploaded vehicle images from the field and process them asynchronously to detect quality issues (blur, low light, bad framing). Built with **Python, FastAPI, SQLite, and OpenCV**, focusing on pragmatism, local testability, and fast execution for a 48-hour take-home assignment.

## Architecture
* **Service Flow:** The system exposes a REST API via FastAPI. Users upload images, which are immediately saved locally.
* **Processing Flow:** Upon upload, a unique UUID is generated. The system records a `pending` state in the SQLite database and instantly returns the UUID to the client, ensuring a non-blocking API.
* **Queue Strategy:** To avoid the overhead of setting up external brokers (like Redis/RabbitMQ) for a local prototype, this system leverages **FastAPI's built-in `BackgroundTasks`**. This allows asynchronous execution in the same memory space, keeping the project zero-config and highly portable.
* **Database:** **SQLite** is used for persistence (`pipeline.db`). It tracks file metadata, processing status (`pending`, `processing`, `completed`, `failed`), and the JSON results of the OpenCV heuristics.

## Image Analysis Heuristics
The async worker implements 4 primary checks using OpenCV and algorithmic geometry:
1. **Blur Detection:** Calculates the Variance of the Laplacian. Scores under 100 are flagged as blurry.
2. **Brightness Analysis:** Evaluates the average pixel intensity of the grayscale image. Scores under 50 flag the image as low-light.
3. **Dimension Validation:** Checks image width/height. Extremely small images (under 300x300) trigger a warning flag (often indicating a thumbnail or bad crop).
4. **Formatting/Framing (Pseudo-OCR):** Calculates the aspect ratio. Checks if the framing aligns with standard rectangular aspect ratios (1.5 - 5.0) typical of vehicle/number plate framing.

## Mandatory AI Usage Disclosure
I utilized AI (Google Gemini) extensively as a pair-programmer for this assignment.
* **Where I used AI:** Architectural brainstorming, scaffolding the FastAPI boilerplate, and writing the OpenCV mathematical heuristic formulas.
* **What it helped with:** It significantly sped up the development process by generating the exact SQLite SQL statements and debugging stubborn Windows PowerShell path execution errors.
* **Where AI output was wrong:** The AI initially assumed standard `pip` and `uvicorn` commands would work natively in my Windows terminal. It failed to account for my specific machine having multiple Python paths and PowerShell's quirk of misinterpreting quotes.
* **How I validated the code:** I iteratively tested every script and command in my VS Code terminal, reading the error logs, adjusting paths, and manually testing the endpoints via FastAPI's interactive `/docs` UI until I successfully hit a 200 OK response.

## Trade-Offs & Future Improvements
To meet the 48-hour deadline while optimizing for a "practical and debuggable" system, I made several intentional shortcuts:
* **Simplified Queue:** I used in-memory background tasks. **Improvement:** In production, I would migrate to Celery + Redis or an SQS-based worker to allow horizontal scaling and survive server restarts.
* **Local Storage:** Images are saved to the local disk. **Improvement:** I would integrate AWS S3 (via `boto3`) so multiple API nodes can access the same files.
* **Basic Heuristics vs. ML Models:** I used OpenCV math to simulate ML logic. **Improvement:** With more time, I would plug in AWS Rekognition or a lightweight PyTorch model for true duplicate detection (pHash) and actual OCR extraction.

## Running Instructions (Local)
This project is designed to run instantly on any Windows machine with Python installed, zero Docker or Redis configuration required.

1. **Install Dependencies:**
   ```bash
   &" pip install -r requirements.txt "