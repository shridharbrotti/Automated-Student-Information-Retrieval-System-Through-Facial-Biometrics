# ASIRS v2 — No Virtual Environment Edition

Automated Student Information Retrieval System using Python,
OpenCV, face_recognition, SQLite, and **pure Tkinter GUI**.

---

## Quick Start (3 steps)

### Windows
```
1. Open Command Prompt as Administrator
2. pip install dlib opencv-python face-recognition Pillow numpy
3. python create_db.py
4. python main.py
```
Or just double-click **run_windows.bat**

### Ubuntu / Linux
```bash
sudo apt-get install build-essential cmake python3-pip python3-tk \
     libopenblas-dev liblapack-dev
pip3 install dlib
pip3 install opencv-python face-recognition Pillow numpy
python3 create_db.py
python3 main.py
```
Or run: `chmod +x run.sh && ./run.sh`

### macOS
```bash
brew install cmake
pip3 install dlib
pip3 install opencv-python face-recognition Pillow numpy
python3 create_db.py
python3 main.py
```

---

## Project Structure

```
ASIRS/
├── main.py                  # Tkinter GUI — all 5 screens
├── create_db.py             # Init SQLite DB (run once)
├── requirements.txt         # pip install -r requirements.txt
├── run_windows.bat          # Windows one-click launcher
├── run.sh                   # Linux/macOS one-click launcher
│
├── database/
│   └── db_manager.py        # SQLite CRUD (students + encodings)
│
├── face_engine/
│   └── recognizer.py        # detect → encode → match pipeline
│
└── assets/
    └── student_images/      # stored student JPEGs (auto-created)
```

---

## No Virtual Environment — Why It Works

All four dependencies (OpenCV, face_recognition, Pillow, NumPy)
are installed globally with `pip install`. Python's built-in
`sqlite3` and `tkinter` modules handle the database and GUI
— no extra packages, no venv needed.

---

## Screens

| Screen | Purpose |
|--------|---------|
| Home | Welcome + registered student count |
| Identify Student | Webcam or file → face match → student record |
| Register Student | Fill form + capture photo → store encoding |
| View All Records | Scrollable table of all students |
| Update / Delete | Search by ID → edit or remove |

---

## How Face Recognition Works

```
Image → HOG detector → bounding boxes
      → ResNet-29    → 128-d vector
      → L2 distance  → nearest match
      → threshold    → student record
```

Threshold: 0.55 (tune in face_engine/recognizer.py)
