"""
SmartMark — Face Recognition Attendance System
Professional dark-theme Tkinter GUI with animated canvas visuals.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import face_recognition
import os
import csv
import sys
import math
import random
import threading
import json
import hashlib
import secrets
import re
import shutil
from datetime import datetime
from PIL import Image, ImageTk

# Constants 
KNOWN_FACES_DIR = "known_faces"
ATTENDANCE_FILE = "attendance.csv"
STUDENTS_FILE = "students.csv"
USERS_FILE = "users.json"
EXPORTS_DIR = "exports"

#color Palette 
BG          = "#0d0d0f"
SURFACE     = "#16161a"
SURFACE2    = "#1e1e24"
BORDER      = "#2a2a35"
RED         = "#e63946"
RED_DARK    = "#c1121f"
TEXT        = "#f0eff4"
TEXT_DIM    = "#8e8ea0"
TEXT_MUTED  = "#4a4a5a"
WHITE       = "#ffffff"
GREEN       = "#06d6a0"
BLUE        = "#4F8EF7"

FONT_TITLE  = ("Georgia", 36, "bold")
FONT_SUB    = ("Helvetica", 12)
FONT_LABEL  = ("Helvetica", 13, "bold")
FONT_ENTRY  = ("Helvetica", 14)
FONT_BTN    = ("Helvetica", 13, "bold")
FONT_SMALL  = ("Helvetica", 10)
FONT_MONO   = ("Courier", 11)
FONT_HEAD   = ("Georgia", 28, "bold")
FONT_TABLE  = ("Helvetica", 12)
FONT_TBL_H  = ("Helvetica", 12, "bold")
FONT_NAV    = ("Helvetica", 12, "bold")


# ── Helpers 


def resource_path(relative):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)

def make_password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return {"salt": salt, "hash": hashed.hex()}

def verify_password(password, password_record):
    if not isinstance(password_record, dict):
        return False
    test_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        password_record.get("salt", "").encode("utf-8"),
        100000,
    ).hex()
    return test_hash == password_record.get("hash", "")

def safe_filename(value):
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", value.strip())
    return cleaned.strip("_") or "student"

def ensure_dirs():
    os.makedirs(KNOWN_FACES_DIR, exist_ok=True)
    os.makedirs(EXPORTS_DIR, exist_ok=True)

    if not os.path.exists(ATTENDANCE_FILE):
        with open(ATTENDANCE_FILE, "w", newline="") as f:
            csv.writer(f).writerow(["StudentID", "Name", "Date", "Time", "Status"])

    if not os.path.exists(STUDENTS_FILE):
        with open(STUDENTS_FILE, "w", newline="") as f:
            csv.writer(f).writerow(["StudentID", "Name", "ImageFile", "CreatedAt"])

    if not os.path.exists(USERS_FILE):
        default_users = {
            "admin": {
                "password": make_password_hash("1234"),
                "role": "admin"
            },
            "instructor": {
                "password": make_password_hash("1234"),
                "role": "instructor"
            }
        }
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(default_users, f, indent=2)

def load_users():
    ensure_dirs()
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def load_students():
    ensure_dirs()
    students = []
    if os.path.exists(STUDENTS_FILE):
        with open(STUDENTS_FILE, newline="", encoding="utf-8") as f:
            students = list(csv.DictReader(f))
    return students

def save_students(rows):
    with open(STUDENTS_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["StudentID", "Name", "ImageFile", "CreatedAt"])
        writer.writeheader()
        writer.writerows(rows)

def get_student_by_id(student_id):
    for student in load_students():
        if student.get("StudentID", "").strip() == student_id.strip():
            return student
    return None

def load_attendance_rows():
    ensure_dirs()
    rows = []
    if os.path.exists(ATTENDANCE_FILE):
        with open(ATTENDANCE_FILE, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if "StudentID" not in row:
                    row = {
                        "StudentID": "",
                        "Name": row.get("Name", ""),
                        "Date": row.get("Date", ""),
                        "Time": row.get("Time", ""),
                        "Status": row.get("Status", ""),
                    }
                rows.append(row)
    return rows

def save_attendance_rows(rows):
    with open(ATTENDANCE_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["StudentID", "Name", "Date", "Time", "Status"])
        writer.writeheader()
        writer.writerows(rows)

def attendance_already_marked(student_id, name, date_str):
    for row in load_attendance_rows():
        same_person = False
        if student_id and row.get("StudentID", "") == student_id:
            same_person = True
        elif not student_id and row.get("Name", "") == name:
            same_person = True
        if same_person and row.get("Date", "") == date_str and row.get("Status", "") == "Present":
            return True
    return False

def load_known_faces():
    encodings, students = [], []
    student_map = {row.get("ImageFile", ""): row for row in load_students()}
    if not os.path.isdir(KNOWN_FACES_DIR):
        return encodings, students

    for fn in os.listdir(KNOWN_FACES_DIR):
        if fn.lower().endswith((".jpg", ".jpeg", ".png")):
            path = os.path.join(KNOWN_FACES_DIR, fn)
            img = face_recognition.load_image_file(path)
            enc = face_recognition.face_encodings(img)
            if enc:
                student = student_map.get(fn, {})
                if not student:
                    student_id = os.path.splitext(fn)[0].split("__")[0]
                    display_name = os.path.splitext(fn)[0].split("__")[-1].replace("_", " ")
                    student = {
                        "StudentID": student_id,
                        "Name": display_name,
                        "ImageFile": fn,
                    }
                encodings.append(enc[0])
                students.append(student)
    return encodings, students
    for fn in os.listdir(KNOWN_FACES_DIR):
        if fn.lower().endswith((".jpg", ".jpeg", ".png")):
            path = os.path.join(KNOWN_FACES_DIR, fn)
            img  = face_recognition.load_image_file(path)
            enc  = face_recognition.face_encodings(img)
            if enc:
                encodings.append(enc[0])
                names.append(os.path.splitext(fn)[0])
    return encodings, names



#  login background with animation

class ParticleCanvas(tk.Canvas):
    """Subtle floating-dot network animation."""

    NUM  = 55
    DIST = 130

    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG, highlightthickness=0, **kw)
        self._particles = []
        self._job       = None
        self.bind("<Configure>", self._on_resize)

    def _on_resize(self, event):
        self._init_particles(event.width, event.height)
        if not self._job:
            self._tick()

    def _init_particles(self, w, h):
        self._particles = []
        for _ in range(self.NUM):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(0.15, 0.4)
            self._particles.append({
                "x":  random.uniform(0, w),
                "y":  random.uniform(0, h),
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed,
                "r":  random.uniform(1.5, 3.0),
            })

    def _tick(self):
        try:
            w = self.winfo_width()
            h = self.winfo_height()
        except tk.TclError:
            return

        if w < 2 or h < 2:
            self._job = self.after(30, self._tick)
            return

        self.delete("all")
        pts = self._particles

        for p in pts:
            p["x"] += p["vx"]
            p["y"] += p["vy"]

            if p["x"] < 0:
                p["x"] = 0
                p["vx"] *= -1
            elif p["x"] > w:
                p["x"] = w
                p["vx"] *= -1

            if p["y"] < 0:
                p["y"] = 0
                p["vy"] *= -1
            elif p["y"] > h:
                p["y"] = h
                p["vy"] *= -1

        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                dx = pts[i]["x"] - pts[j]["x"]
                dy = pts[i]["y"] - pts[j]["y"]
                d  = math.sqrt(dx * dx + dy * dy)
                if d < self.DIST:
                    alpha = int(55 * (1 - d / self.DIST))
                    col   = f"#{alpha:02x}{alpha:02x}{min(alpha + 12, 255):02x}"
                    self.create_line(
                        pts[i]["x"], pts[i]["y"],
                        pts[j]["x"], pts[j]["y"],
                        fill=col, width=1
                    )

        for p in pts:
            x, y, r = p["x"], p["y"], p["r"]
            self.create_oval(x-r, y-r, x+r, y+r, fill="#2a2a3a", outline="")

        self._job = self.after(30, self._tick)

    def stop(self):
        if self._job:
            try:
                self.after_cancel(self._job)
            except:
                pass
            self._job = None



#  FACE SCAN CANVAS  


class FaceScanCanvas(tk.Canvas):
    """Animated face-scan overlay with landmark mesh and sweep line."""

    def __init__(self, parent, size=300, **kw):
        super().__init__(parent, width=size, height=size,
                         bg=BG, highlightthickness=0, **kw)
        self._size     = size
        self._cx       = size // 2
        self._cy       = size // 2 + 5
        self._scan_y   = 0
        self._scan_dir = 1
        self._angle    = 0
        self._blink    = 0
        self._tick()

    def _tick(self):
        try:
            self.delete("all")
        except tk.TclError:
            return

        cx, cy = self._cx, self._cy
        fw, fh = 108, 130

        # Face oval

        self.create_oval(cx - fw, cy - fh, cx + fw, cy + fh,
                         outline="#2a2a3a", width=1.5)

        # Corner brackets

        bx = cx - 76
        by = cy - 98
        bw, bh = 24, 24
        for sx, sy, dx, dy in [
            (bx,       by,           1,  1),
            (bx + 152, by,          -1,  1),
            (bx,       by + 196,     1, -1),
            (bx + 152, by + 196,    -1, -1),
        ]:
            self.create_line(sx, sy, sx + dx * bw, sy, fill=RED, width=2)
            self.create_line(sx, sy, sx, sy + dy * bh, fill=RED, width=2)

        # Landmark positions

        landmarks = [
            (cx - 38, cy - 22),   
            (cx + 38, cy - 22),   
            (cx,      cy + 18),   
            (cx - 22, cy + 42),   
            (cx + 22, cy + 42),   
            (cx - 58, cy - 36),   
            (cx + 58, cy - 36),   
            (cx,      cy - 72),   
        ]

        # Mesh connections

        connections = [
            (0, 2), (1, 2), (0, 5), (1, 6),
            (5, 7), (6, 7), (3, 4), (0, 3), (1, 4)
        ]
        for a, b in connections:
            x1, y1 = landmarks[a]
            x2, y2 = landmarks[b]
            self.create_line(x1, y1, x2, y2,
                             fill=BLUE, width=1, dash=(2, 4))

        # Landmark dots

        for i, (lx, ly) in enumerate(landmarks):
            col = RED if i < 5 else BLUE
            r = 3
            self.create_oval(lx - r, ly - r, lx + r, ly + r,
                             fill=col, outline="")

        # Scanning line 

        scan_min = cy - fh + 10
        scan_max = cy + fh - 10
        scan_range = scan_max - scan_min
        self._scan_y += 1.2 * self._scan_dir
        if self._scan_y >= scan_range:
            self._scan_dir = -1
        elif self._scan_y <= 0:
            self._scan_dir = 1

        sy = int(scan_min + self._scan_y)
        self.create_line(cx - fw + 8, sy, cx + fw - 8, sy,
                         fill=RED, width=1, dash=(5, 4))
        

        # Eyes with periodic blink


        self._blink = (self._blink + 1) % 90
        eye_col = "#080A12" if self._blink < 4 else BLUE
        for ex, ey in [(cx - 38, cy - 22), (cx + 38, cy - 22)]:
            self.create_oval(ex - 12, ey - 8, ex + 12, ey + 8,
                             outline=eye_col, width=1)
            inner_fill = eye_col if self._blink >= 4 else "#080A12"
            self.create_oval(ex - 4, ey - 4, ex + 4, ey + 4,
                             fill=inner_fill, outline="")

        # Animated status text


        self._angle = (self._angle + 1) % 60
        dot_count = (self._angle // 15) + 1
        dots = "." * dot_count
        self.create_text(cx, cy + fh + 22,
                         text=f"SCANNING{dots}",
                         font=("Courier", 9), fill=BLUE)
        self.create_text(cx, cy + fh + 36,
                         text="FACE RECOGNITION ACTIVE",
                         font=("Courier", 8), fill=TEXT_MUTED)

        self.after(20, self._tick)



#  animated stars backgroud


class LiveStatsBar(tk.Frame):
    """Animated counter cards shown at the top of the dashboard."""

    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG, **kw)
        self._labels  = {}
        self._targets = {}
        self._current = {}

        for key, title, icon in [
            ("enrolled", "Enrolled Faces", "👤"),
            ("today",    "Present Today",  "✓"),
            ("total",    "Total Records",  "📋"),
        ]:
            col = tk.Frame(self, bg=SURFACE, highlightthickness=1,
                           highlightbackground=BORDER)
            col.pack(side="left", expand=True, fill="both",
                     padx=10, pady=4, ipadx=24, ipady=16)

            tk.Label(col, text=icon, font=("Helvetica", 20),
                     bg=SURFACE, fg=TEXT_DIM).pack()

            lbl = tk.Label(col, text="0",
                           font=("Georgia", 28, "bold"),
                           bg=SURFACE, fg=RED)
            lbl.pack()

            tk.Label(col, text=title, font=FONT_SMALL,
                     bg=SURFACE, fg=TEXT_DIM).pack()

            self._labels[key]  = lbl
            self._current[key] = 0
            self._targets[key] = 0

        self.refresh()

    def refresh(self):
        enrolled = sum(
            1 for f in os.listdir(KNOWN_FACES_DIR)
            if f.lower().endswith((".jpg", ".jpeg", ".png"))
        ) if os.path.isdir(KNOWN_FACES_DIR) else 0

        today_str = datetime.now().strftime("%Y-%m-%d")
        today_count = 0
        total = 0

        if os.path.exists(ATTENDANCE_FILE):
            with open(ATTENDANCE_FILE, newline="") as f:
                for row in csv.DictReader(f):
                    total += 1
                    if row.get("Date", "") == today_str:
                        today_count += 1

        self._targets = {
            "enrolled": enrolled,
            "today": today_count,
            "total": total
        }
        self._animate()

    def _animate(self):
        done = True
        for key, lbl in self._labels.items():
            cur = self._current[key]
            tgt = self._targets[key]

            if cur != tgt:
                step = max(1, abs(tgt - cur) // 8)
                self._current[key] = cur + step if tgt > cur else cur - step

                if abs(self._current[key] - tgt) < step:
                    self._current[key] = tgt

                lbl.configure(text=str(self._current[key]))
                done = False

        if not done:
            self.after(30, self._animate)




#  MAIN APP




class SmartMarkApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SmartMark")
        self.root.attributes("-fullscreen", True)
        self.root.configure(bg=BG)
        self.root.bind("<Escape>", self.exit_fullscreen)

        ensure_dirs()

        self._cam         = None
        self._cam_running = False
        self._cam_thread  = None
        self._cam_mode    = None
        self._marked      = set()
        self._reg_name    = tk.StringVar()
        self._reg_student_id = tk.StringVar()
        self._reg_frame   = None
        self._bg_canvas   = None
        self._current_user = None
        self._current_role = None

        self.show_login()


    
    # Utilities 


    def exit_fullscreen(self, event=None):
        self.root.attributes("-fullscreen", False)

    def clear_window(self):
        self._stop_camera()
        if self._bg_canvas:
            try:
                self._bg_canvas.stop()
            except:
                pass
            self._bg_canvas = None

        for w in self.root.winfo_children():
            w.destroy()

    def _pill_button(self, parent, text, color, hover, command,
                     width=22, pady=14, fg=WHITE):
        btn = tk.Button(
            parent,
            text=text,
            font=FONT_BTN,
            width=width,
            bg=color,
            fg=fg,
            activebackground=hover,
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            pady=pady,
            cursor="hand2",
            command=command
        )
        btn.bind("<Enter>", lambda e: btn.config(bg=hover))
        btn.bind("<Leave>", lambda e: btn.config(bg=color))
        return btn

    def _nav_bar(self, back_cmd=None):
        nav = tk.Frame(self.root, bg=SURFACE, height=60)
        nav.pack(fill="x")
        nav.pack_propagate(False)

        inner = tk.Frame(nav, bg=SURFACE)
        inner.pack(fill="both", expand=True, padx=32)

        tk.Label(inner, text="Smart", font=("Georgia", 18, "bold"),
                 fg=RED, bg=SURFACE).pack(side="left", pady=16)
        tk.Label(inner, text="Mark", font=("Georgia", 18, "bold"),
                 fg=TEXT, bg=SURFACE).pack(side="left", pady=16)

        clock_lbl = tk.Label(inner, text="", font=FONT_SMALL,
                             fg=TEXT_DIM, bg=SURFACE)
        clock_lbl.pack(side="right", pady=16, padx=(0, 16))
        self._tick_clock(clock_lbl)

        if back_cmd:
            tk.Button(
                inner,
                text="← Dashboard",
                font=FONT_NAV,
                bg=SURFACE,
                fg=TEXT_DIM,
                activebackground=SURFACE2,
                activeforeground=TEXT,
                relief="flat",
                bd=0,
                cursor="hand2",
                command=back_cmd
            ).pack(side="right", pady=16, padx=8)

        tk.Frame(self.root, bg=RED, height=2).pack(fill="x")

    def _tick_clock(self, lbl):
        try:
            lbl.configure(text=datetime.now().strftime("%a %d %b   %H:%M:%S"))
            lbl.after(1000, lambda: self._tick_clock(lbl))
        except tk.TclError:
            pass


    #Camera set


    def _start_camera(self, mode):
        if self._cam_running:
            self._stop_camera()

        self._cam = cv2.VideoCapture(0)

        if not self._cam.isOpened():
            messagebox.showerror(
                "Camera Error",
                "Could not access the webcam.\n"
                "Make sure it is connected and not in use by another app."
            )
            self._cam = None
            return False

        self._cam_running = True
        self._cam_mode    = mode
        self._cam_thread  = threading.Thread(target=self._camera_loop, daemon=True)
        self._cam_thread.start()
        return True

    def _stop_camera(self):
        self._cam_running = False
        self._cam_mode    = None

    def _camera_loop(self):
        known_enc, known_students = [], []
        if self._cam_mode == "attendance":
            known_enc, known_students = load_known_faces()

        while self._cam_running:
            ret, frame = self._cam.read()
            if not ret:
                break

            annotated = frame.copy()

            if self._cam_mode == "attendance" and known_enc:
                small     = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
                rgb_small = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                locs      = face_recognition.face_locations(rgb_small)
                encs      = face_recognition.face_encodings(rgb_small, locs)

                for enc, loc in zip(encs, locs):
                    dists = face_recognition.face_distance(known_enc, enc)
                    student = None
                    display_name = "Unknown"

                    if len(dists):
                        idx = dists.argmin()
                        if face_recognition.compare_faces(known_enc, enc)[idx]:
                            student = known_students[idx]
                            display_name = student.get("Name", "Unknown")

                    top, right, bottom, left = [v * 4 for v in loc]
                    colour = (79, 142, 247) if student else (230, 57, 70)

                    cv2.rectangle(annotated, (left, top), (right, bottom), colour, 2)
                    cv2.rectangle(annotated, (left, bottom - 35),
                                  (right, bottom), colour, cv2.FILLED)
                    cv2.putText(annotated, display_name, (left + 6, bottom - 8),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.75,
                                (255, 255, 255), 2)

                    if student:
                        student_id = student.get("StudentID", "")
                        unique_key = student_id or display_name
                        today = datetime.now().strftime("%Y-%m-%d")
                        if unique_key not in self._marked and not attendance_already_marked(student_id, display_name, today):
                            self._marked.add(unique_key)
                            now = datetime.now()
                            rows = load_attendance_rows()
                            rows.append({
                                "StudentID": student_id,
                                "Name": display_name,
                                "Date": now.strftime("%Y-%m-%d"),
                                "Time": now.strftime("%H:%M:%S"),
                                "Status": "Present",
                            })
                            save_attendance_rows(rows)
                            self.root.after(0, self._att_add_name, student_id, display_name)

            elif self._cam_mode == "register":
                h, w = annotated.shape[:2]
                cx, cy, rw, rh = w // 2, h // 2, 160, 200
                cv2.rectangle(
                    annotated,
                    (cx - rw, cy - rh), (cx + rw, cy + rh),
                    (230, 57, 70), 2
                )
                cv2.putText(
                    annotated,
                    "Position face here",
                    (cx - rw, cy - rh - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (230, 57, 70), 1
                )

            self._reg_frame = frame.copy()

            rgb   = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
            pil   = Image.fromarray(rgb)
            pil.thumbnail((760, 540))
            photo = ImageTk.PhotoImage(pil)

            if self._cam_mode == "register":
                self.root.after(0, self._set_reg_photo, photo)
            elif self._cam_mode == "attendance":
                self.root.after(0, self._set_att_photo, photo)

        if self._cam:
            self._cam.release()
            self._cam = None

    def _set_reg_photo(self, photo):
        try:
            self._reg_cam_lbl.configure(image=photo, text="")
            self._reg_cam_lbl._photo = photo
        except:
            pass

    def _set_att_photo(self, photo):
        try:
            self._att_cam_lbl.configure(image=photo, text="")
            self._att_cam_lbl._photo = photo
        except:
            pass

    def _att_add_name(self, student_id, name):
        try:
            label = f"{student_id} — {name}" if student_id else name
            self._att_listbox.insert("end", f"  ✓  {label}")
            self._att_count_lbl.configure(text=f"{len(self._marked)} student(s) marked")
            if hasattr(self, "_stats_bar"):
                self._stats_bar.refresh()
        except:
            pass


    
    #  LOGIN

    

    def show_login(self):
        self.clear_window()

        bg_canvas = ParticleCanvas(self.root)
        bg_canvas.place(relwidth=1, relheight=1)
        self._bg_canvas = bg_canvas

        center = tk.Frame(self.root, bg=BG)
        center.place(relx=0.5, rely=0.5, anchor="center")


        # Login card


        card = tk.Frame(center, bg=SURFACE, highlightthickness=1,
                        highlightbackground=BORDER)
        card.pack(side="left", ipadx=48, ipady=44, padx=(0, 60))

        logo_row = tk.Frame(card, bg=SURFACE)
        logo_row.pack(pady=(4, 2))
        tk.Label(logo_row, text="Smart", font=FONT_TITLE,
                 fg=RED, bg=SURFACE).pack(side="left")
        tk.Label(logo_row, text="Mark", font=FONT_TITLE,
                 fg=TEXT, bg=SURFACE).pack(side="left")

        tk.Label(card, text="Face Recognition Attendance System",
                 font=FONT_SUB, fg=TEXT_DIM, bg=SURFACE).pack(pady=(0, 28))
        tk.Frame(card, bg=BORDER, height=1).pack(fill="x", pady=(0, 24))

        tk.Label(card, text="USERNAME", font=("Helvetica", 10, "bold"),
                 fg=TEXT_MUTED, bg=SURFACE, anchor="w").pack(fill="x", padx=6)

        self.username_entry = tk.Entry(
            card,
            font=FONT_ENTRY,
            width=28,
            bg=SURFACE2,
            fg=TEXT,
            insertbackground=RED,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=RED
        )
        self.username_entry.pack(pady=(6, 18), ipady=11)
        self.username_entry.focus_set()

        tk.Label(card, text="PASSWORD", font=("Helvetica", 10, "bold"),
                 fg=TEXT_MUTED, bg=SURFACE, anchor="w").pack(fill="x", padx=6)

        self.password_entry = tk.Entry(
            card,
            font=FONT_ENTRY,
            width=28,
            bg=SURFACE2,
            fg=TEXT,
            insertbackground=RED,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=RED,
            show="●"
        )
        self.password_entry.pack(pady=(6, 26), ipady=11)

        self._pill_button(card, "LOG IN →", RED, RED_DARK,
                          self.login, width=28, pady=13).pack(pady=(0, 6))

        tk.Label(card, text="Default users: admin / 1234 and instructor / 1234",
                 font=FONT_SMALL, fg=TEXT_MUTED, bg=SURFACE).pack(pady=(8, 0))
        tk.Label(card, text="Press Esc to exit full screen",
                 font=FONT_SMALL, fg=TEXT_MUTED, bg=SURFACE).pack(pady=(4, 0))
        

        # Right: face scan animation


        right = tk.Frame(center, bg=BG)
        right.pack(side="left")

        FaceScanCanvas(right, size=300).pack()

        self.root.bind("<Return>", lambda e: self.login())

    def login(self):
        u = self.username_entry.get().strip()
        p = self.password_entry.get().strip()
        users = load_users()
        user_record = users.get(u)

        if user_record and verify_password(p, user_record.get("password", {})):
            self._current_user = u
            self._current_role = user_record.get("role", "user")
            self.show_dashboard()
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")


   

    #  DASHBOARD
   


    def show_dashboard(self):
        self.clear_window()
        self._nav_bar()

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True)

        hero = tk.Frame(body, bg=BG)
        hero.pack(pady=(32, 4))

        tk.Label(hero, text="Dashboard", font=FONT_HEAD,
                 fg=TEXT, bg=BG).pack()
        subtitle = "Manage students, mark attendance, and export filtered reports"
        if self._current_role == "instructor":
            subtitle = "Mark attendance, review records, and export reports"
        tk.Label(hero, text=subtitle,
                 font=FONT_SUB, fg=TEXT_DIM, bg=BG).pack(pady=(4, 0))

        stats_wrap = tk.Frame(body, bg=BG)
        stats_wrap.pack(fill="x", padx=60, pady=(20, 0))

        self._stats_bar = LiveStatsBar(stats_wrap)
        self._stats_bar.pack(fill="x")

        grid = tk.Frame(body, bg=BG)
        grid.pack(pady=28)

        cards = []
        if self._current_role == "admin":
            cards.append(("Register\nStudent Face", "→ Capture a new face and save student ID", SURFACE2, BORDER, self.show_register, 0, 0))
            cards.append(("Mark\nAttendance", "→ Start live recognition session", "#1a1a2e", "#0d0d1f", self.show_attendance_cam, 0, 1))
            cards.append(("View\nRecords", "→ Browse, filter, and export logs", SURFACE2, BORDER, self.show_records, 1, 0))
            cards.append(("Logout", "→ Return to the login screen", SURFACE, BORDER, self.show_login, 1, 1))
        else:
            cards.append(("Mark\nAttendance", "→ Start live recognition session", "#1a1a2e", "#0d0d1f", self.show_attendance_cam, 0, 0))
            cards.append(("View\nRecords", "→ Browse, filter, and export logs", SURFACE2, BORDER, self.show_records, 0, 1))
            cards.append(("Logout", "→ Return to the login screen", SURFACE, BORDER, self.show_login, 1, 0))

        for label, desc, bg, hover_bg, cmd, row, col in cards:
            self._dashboard_card(grid, label, desc, bg, hover_bg, cmd, row, col)

        session_text = f"{self._current_user}  ·  role: {self._current_role}"
        tk.Label(body, text=session_text,
                 font=FONT_SMALL, fg=TEXT_MUTED, bg=BG).pack(pady=(0, 16))

    def _dashboard_card(self, parent, label, desc, bg, hover_bg, cmd, row, col):
        frame = tk.Frame(parent, bg=bg, highlightthickness=1,
                         highlightbackground=BORDER, cursor="hand2")
        frame.grid(row=row, column=col, padx=16, pady=16,
                   ipadx=30, ipady=24, sticky="nsew")

        tk.Label(frame, text=label, font=("Georgia", 20, "bold"),
                 fg=TEXT, bg=bg, justify="left").pack(anchor="w", padx=4, pady=(4, 2))
        tk.Label(frame, text=desc, font=FONT_SUB,
                 fg=TEXT_DIM, bg=bg).pack(anchor="w", padx=4)

        def on_enter(e):
            frame.config(highlightbackground=RED)

        def on_leave(e):
            frame.config(highlightbackground=BORDER)

        frame.bind("<Enter>", on_enter)
        frame.bind("<Leave>", on_leave)
        frame.bind("<Button-1>", lambda e: cmd())

        for child in frame.winfo_children():
            child.bind("<Enter>", on_enter)
            child.bind("<Leave>", on_leave)
            child.bind("<Button-1>", lambda e: cmd())

   

    #  REGISTER FACE
    

    def show_register(self):
        if self._current_role != "admin":
            messagebox.showwarning("Access Denied", "Only admins can register new students.")
            return

        self.clear_window()
        self._nav_bar(back_cmd=self.show_dashboard)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=40, pady=20)

        tk.Label(body, text="Register New Face", font=FONT_HEAD,
                 fg=TEXT, bg=BG, anchor="w").pack(fill="x", pady=(0, 16))

        cols = tk.Frame(body, bg=BG)
        cols.pack(fill="both", expand=True)

        cam_frame = tk.Frame(cols, bg=SURFACE, highlightthickness=1,
                             highlightbackground=BORDER)
        cam_frame.pack(side="left", fill="both", expand=True, padx=(0, 20))

        self._reg_cam_lbl = tk.Label(
            cam_frame,
            bg="#080A12",
            text="Camera will appear here",
            font=FONT_MONO,
            fg=TEXT_MUTED
        )
        self._reg_cam_lbl.pack(expand=True, fill="both", padx=2, pady=2)

        ctrl = tk.Frame(cols, bg=BG, width=260)
        ctrl.pack(side="right", fill="y")
        ctrl.pack_propagate(False)

        tk.Label(ctrl, text="STUDENT ID",
                 font=("Helvetica", 10, "bold"),
                 fg=TEXT_DIM, bg=BG, anchor="w").pack(fill="x", pady=(0, 4))

        tk.Entry(
            ctrl,
            textvariable=self._reg_student_id,
            font=FONT_ENTRY,
            bg=SURFACE,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=RED
        ).pack(fill="x", ipady=9, pady=(0, 14))

        tk.Label(ctrl, text="STUDENT NAME",
                 font=("Helvetica", 10, "bold"),
                 fg=TEXT_DIM, bg=BG, anchor="w").pack(fill="x", pady=(0, 4))

        tk.Entry(
            ctrl,
            textvariable=self._reg_name,
            font=FONT_ENTRY,
            bg=SURFACE,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=RED
        ).pack(fill="x", ipady=9, pady=(0, 14))

        self._pill_button(ctrl, "▶  Start Camera", RED, RED_DARK,
                          self._reg_start_camera,
                          width=0, pady=12).pack(fill="x", pady=4)

        self._reg_capture_btn = self._pill_button(
            ctrl, "📸  Capture & Save", "#1e7a3e", "#145c2e",
            self._reg_capture, width=0, pady=12
        )
        self._reg_capture_btn.pack(fill="x", pady=4)
        self._reg_capture_btn.configure(state="disabled", fg=TEXT_MUTED)

        self._pill_button(ctrl, "✕  Stop Camera", SURFACE2, BORDER,
                          self._stop_and_reset_reg,
                          width=0, pady=12, fg=TEXT).pack(fill="x", pady=4)

        tk.Frame(ctrl, bg=BORDER, height=1).pack(fill="x", pady=16)

        for s in [
            "1. Enter the student ID and full name.",
            "2. Click 'Start Camera'.",
            "3. Centre their face in the guide box.",
            "4. Click 'Capture & Save'."
        ]:
            tk.Label(ctrl, text=s, font=FONT_SMALL,
                     bg=BG, fg=TEXT_DIM, anchor="w",
                     justify="left").pack(fill="x", pady=2)

        self._reg_status_lbl = tk.Label(
            ctrl,
            text="",
            font=FONT_SMALL,
            bg=BG,
            fg=GREEN,
            wraplength=240,
            justify="left"
        )
        self._reg_status_lbl.pack(anchor="w", pady=10)

    def _reg_start_camera(self):
        if not self._reg_student_id.get().strip():
            messagebox.showwarning("No Student ID", "Please enter a student ID first.")
            return

        if not self._reg_name.get().strip():
            messagebox.showwarning("No Name", "Please enter a student name first.")
            return

        if self._start_camera("register"):
            self._reg_capture_btn.configure(state="normal", fg=WHITE)
            self._reg_status_lbl.configure(
                text="Camera running — position face and capture.",
                fg=GREEN
            )

    def _reg_capture(self):
        student_id = self._reg_student_id.get().strip()
        name = self._reg_name.get().strip()

        if not student_id:
            messagebox.showwarning("No Student ID", "Please enter a student ID.")
            return

        if not name:
            messagebox.showwarning("No Name", "Please enter a student name.")
            return

        if self._reg_frame is None:
            messagebox.showwarning("No Frame", "No camera frame yet.")
            return

        rgb  = cv2.cvtColor(self._reg_frame, cv2.COLOR_BGR2RGB)
        encs = face_recognition.face_encodings(rgb)

        if not encs:
            messagebox.showwarning(
                "No Face Detected",
                "No face was detected in this frame.\n"
                "Please adjust the position and try again."
            )
            return

        existing = load_students()
        if any(row.get("StudentID", "").strip() == student_id for row in existing):
            if not messagebox.askyesno("Student Exists", "This student ID already exists. Replace the saved face and details?"):
                return
            existing = [row for row in existing if row.get("StudentID", "").strip() != student_id]

        image_name = f"{safe_filename(student_id)}__{safe_filename(name)}.jpg"
        path = os.path.join(KNOWN_FACES_DIR, image_name)
        cv2.imwrite(path, self._reg_frame)

        existing.append({
            "StudentID": student_id,
            "Name": name,
            "ImageFile": image_name,
            "CreatedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
        save_students(existing)

        self._stop_camera()

        try:
            self._reg_cam_lbl.configure(image="", text="Camera will appear here")
            self._reg_capture_btn.configure(state="disabled", fg=TEXT_MUTED)
            self._reg_status_lbl.configure(
                text=f"✓ {student_id} — {name} registered successfully!",
                fg=GREEN
            )
        except:
            pass

        if hasattr(self, "_stats_bar"):
            self._stats_bar.refresh()

        self._reg_student_id.set("")
        self._reg_name.set("")
        messagebox.showinfo("Registered", f"{name} ({student_id}) has been enrolled in SmartMark.")

    def _stop_and_reset_reg(self):
        self._stop_camera()
        try:
            self._reg_cam_lbl.configure(image="", text="Camera will appear here")
            self._reg_capture_btn.configure(state="disabled", fg=TEXT_MUTED)
            self._reg_status_lbl.configure(text="Camera stopped.", fg=TEXT_DIM)
        except:
            pass

    


    #  MARK ATTENDANCE
   



    def show_attendance_cam(self):
        self.clear_window()
        self._nav_bar(back_cmd=lambda: [self._stop_camera(), self.show_dashboard()])

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=40, pady=20)

        tk.Label(body, text="Mark Attendance", font=FONT_HEAD,
                 fg=TEXT, bg=BG, anchor="w").pack(fill="x", pady=(0, 16))

        cols = tk.Frame(body, bg=BG)
        cols.pack(fill="both", expand=True)

        cam_frame = tk.Frame(cols, bg=SURFACE, highlightthickness=1,
                             highlightbackground=BORDER)
        cam_frame.pack(side="left", fill="both", expand=True, padx=(0, 20))

        self._att_cam_lbl = tk.Label(
            cam_frame,
            bg="#080A12",
            text="Camera will appear here",
            font=FONT_MONO,
            fg=TEXT_MUTED
        )
        self._att_cam_lbl.pack(expand=True, fill="both", padx=2, pady=2)

        ctrl = tk.Frame(cols, bg=BG, width=260)
        ctrl.pack(side="right", fill="y")
        ctrl.pack_propagate(False)

        self._pill_button(ctrl, "▶  Start Session", RED, RED_DARK,
                          self._att_start,
                          width=0, pady=12).pack(fill="x", pady=4)

        self._pill_button(ctrl, "■  End Session", SURFACE2, BORDER,
                          self._att_end,
                          width=0, pady=12, fg=TEXT).pack(fill="x", pady=4)

        tk.Frame(ctrl, bg=BORDER, height=1).pack(fill="x", pady=12)

        tk.Label(ctrl, text="MARKED THIS SESSION",
                 font=("Helvetica", 10, "bold"),
                 fg=TEXT_DIM, bg=BG, anchor="w").pack(fill="x")

        list_wrap = tk.Frame(ctrl, bg=SURFACE, highlightthickness=1,
                             highlightbackground=BORDER)
        list_wrap.pack(fill="both", expand=True, pady=8)

        self._att_listbox = tk.Listbox(
            list_wrap,
            bg=SURFACE,
            fg=GREEN,
            font=("Courier", 11),
            bd=0,
            highlightthickness=0,
            selectbackground=RED
        )
        self._att_listbox.pack(fill="both", expand=True, padx=4, pady=4)

        self._att_count_lbl = tk.Label(ctrl, text="0 student(s) marked",
                                       font=FONT_SMALL, bg=BG, fg=TEXT_DIM)
        self._att_count_lbl.pack(anchor="w")

    def _att_start(self):
        faces = (
            [f for f in os.listdir(KNOWN_FACES_DIR)
             if f.lower().endswith((".jpg", ".jpeg", ".png"))]
            if os.path.isdir(KNOWN_FACES_DIR) else []
        )

        if not faces:
            messagebox.showwarning(
                "No Faces Enrolled",
                "No registered faces found.\n"
                "Please register at least one student first."
            )
            return

        self._marked.clear()

        try:
            self._att_listbox.delete(0, "end")
            self._att_count_lbl.configure(text="0 student(s) marked")
        except:
            pass

        self._start_camera("attendance")

    def _att_end(self):
        self._stop_camera()
        try:
            self._att_cam_lbl.configure(image="", text="Camera will appear here")
        except:
            pass

    # ══════════════════════════════════════════════════════════════════════════
    #  VIEW RECORDS
    # ══════════════════════════════════════════════════════════════════════════
    def show_records(self):
        self.clear_window()
        self._nav_bar(back_cmd=self.show_dashboard)

        hdr = tk.Frame(self.root, bg=BG)
        hdr.pack(fill="x", padx=48, pady=(32, 0))

        tk.Label(hdr, text="Attendance Records", font=FONT_HEAD,
                 fg=TEXT, bg=BG, anchor="w").pack(side="left")
        tk.Label(hdr, text="Filter by keyword or date and export the visible report", font=FONT_SUB,
                 fg=TEXT_DIM, bg=BG).pack(side="right")

        tk.Frame(self.root, bg=BORDER, height=1).pack(fill="x",
                                                      padx=48, pady=(14, 14))

        search_row = tk.Frame(self.root, bg=BG)
        search_row.pack(fill="x", padx=48, pady=(0, 12))

        tk.Label(search_row, text="Keyword:", font=FONT_SMALL,
                 bg=BG, fg=TEXT_DIM).pack(side="left", padx=(0, 8))

        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", lambda *_: self._filter_records())

        tk.Entry(
            search_row,
            textvariable=self._search_var,
            font=FONT_ENTRY,
            bg=SURFACE,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=RED
        ).pack(side="left", fill="x", expand=True, ipady=7)

        tk.Label(search_row, text="Date (YYYY-MM-DD):", font=FONT_SMALL,
                 bg=BG, fg=TEXT_DIM).pack(side="left", padx=(16, 8))

        self._date_var = tk.StringVar()
        self._date_var.trace_add("write", lambda *_: self._filter_records())

        tk.Entry(
            search_row,
            textvariable=self._date_var,
            font=FONT_ENTRY,
            width=16,
            bg=SURFACE,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=RED
        ).pack(side="left", ipady=7)

        self._pill_button(search_row, "Export Visible CSV", RED, RED_DARK,
                          self._export_visible_records, width=16, pady=8).pack(side="right", padx=(12, 0))

        self._pill_button(search_row, "Today's Absentees", SURFACE2, BORDER,
                          self._show_absentees, width=16, pady=8, fg=TEXT).pack(side="right", padx=(12, 0))

        table_outer = tk.Frame(self.root, bg=BG)
        table_outer.pack(fill="both", expand=True, padx=48, pady=(0, 32))

        style = ttk.Style()
        style.theme_use("default")

        style.configure(
            "Dark.Treeview",
            background=SURFACE,
            foreground=TEXT,
            rowheight=36,
            fieldbackground=SURFACE,
            font=FONT_TABLE,
            borderwidth=0
        )
        style.configure(
            "Dark.Treeview.Heading",
            background=RED,
            foreground=WHITE,
            font=FONT_TBL_H,
            relief="flat",
            borderwidth=0
        )
        style.map("Dark.Treeview", background=[("selected", RED_DARK)])
        style.map("Dark.Treeview.Heading", background=[("active", RED_DARK)])

        cols = ("StudentID", "Name", "Date", "Time", "Status")
        self._tree = ttk.Treeview(
            table_outer,
            columns=cols,
            show="headings",
            style="Dark.Treeview"
        )

        for col, w in zip(cols, [180, 240, 160, 160, 140]):
            self._tree.heading(col, text=col.upper())
            self._tree.column(col, width=w, anchor="center")

        self._tree.tag_configure("odd", background=SURFACE)
        self._tree.tag_configure("even", background=SURFACE2)

        sb = ttk.Scrollbar(table_outer, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=sb.set)

        self._tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self._all_records = load_attendance_rows()
        self._visible_records = []
        self._filter_records()

    def _filter_records(self):
        query = self._search_var.get().strip().lower()
        date_query = self._date_var.get().strip()

        for item in self._tree.get_children():
            self._tree.delete(item)

        self._visible_records = []
        visible_index = 0
        for row in self._all_records:
            vals = (
                row.get("StudentID", ""),
                row.get("Name", ""),
                row.get("Date", ""),
                row.get("Time", ""),
                row.get("Status", "")
            )

            if query and not any(query in v.lower() for v in vals):
                continue

            if date_query and row.get("Date", "") != date_query:
                continue

            tag = "even" if visible_index % 2 == 0 else "odd"
            self._tree.insert("", "end", values=vals, tags=(tag,))
            self._visible_records.append({
                "StudentID": row.get("StudentID", ""),
                "Name": row.get("Name", ""),
                "Date": row.get("Date", ""),
                "Time": row.get("Time", ""),
                "Status": row.get("Status", ""),
            })
            visible_index += 1

    def _export_visible_records(self):
        if not getattr(self, "_visible_records", None):
            messagebox.showwarning("No Records", "There are no visible records to export.")
            return

        filename = f"attendance_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        export_path = os.path.join(EXPORTS_DIR, filename)
        with open(export_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["StudentID", "Name", "Date", "Time", "Status"])
            writer.writeheader()
            writer.writerows(self._visible_records)

        messagebox.showinfo("Export Complete", f"Exported {len(self._visible_records)} record(s) to:\n{os.path.abspath(export_path)}")



    def _show_absentees(self):
        students = load_students()
        attendance = load_attendance_rows()

        today = datetime.now().strftime("%Y-%m-%d")

        present_ids = {
            row.get("StudentID", "").strip()
            for row in attendance
            if row.get("Date") == today and row.get("Status") == "Present"
        }

        absent_students = [
            s for s in students
            if s.get("StudentID", "").strip() not in present_ids
        ]

        for item in self._tree.get_children():
            self._tree.delete(item)

        self._visible_records = []

        for i, student in enumerate(absent_students):
            vals = (
                student.get("StudentID", ""),
                student.get("Name", ""),
                today,
                "-",
                "Absent"
            )

            tag = "even" if i % 2 == 0 else "odd"

            self._tree.insert("", "end", values=vals, tags=(tag,))

            self._visible_records.append({
                "StudentID": student.get("StudentID", ""),
                "Name": student.get("Name", ""),
                "Date": today,
                "Time": "-",
                "Status": "Absent",
            })

if __name__ == "__main__":
    root = tk.Tk()
    app = SmartMarkApp(root)
    root.mainloop()