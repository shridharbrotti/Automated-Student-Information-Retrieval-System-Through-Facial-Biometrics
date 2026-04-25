"""
main.py  —  ASIRS v4
=====================
Automated Student Information Retrieval System

Login flow
----------
  Launch  →  Login screen
               ├─ Admin  (username + password)
               │    └─  Full system: register, identify, view, manage, logout
               └─ Student (email + date of birth)
                    └─  View own profile only, then logout

Default admin credentials (change after first login):
  Username : admin
  Password : admin123
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading, os, sys, time

import cv2
import numpy as np
from PIL import Image, ImageTk

# ── local modules ─────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
IMAGES_DIR = os.path.join(BASE_DIR, "assets", "student_images")
os.makedirs(IMAGES_DIR, exist_ok=True)
sys.path.insert(0, BASE_DIR)

from database.db_manager    import DatabaseManager
from face_engine.recognizer import FaceRecognizer

# ── palette ───────────────────────────────────────────────────────────────────
BG      = "#0f1117"
SURFACE = "#1a1d2e"
CARD    = "#222539"
ACCENT  = "#4f6ef7"
ACCENT2 = "#38c98b"
DANGER  = "#e05252"
AMBER   = "#f0a500"
FG      = "#e8eaf6"
FG2     = "#8891b5"
BORDER  = "#2e3250"

FH1  = ("Segoe UI", 20, "bold")
FH2  = ("Segoe UI", 13, "bold")
FB   = ("Segoe UI", 11)
FM   = ("Consolas",  11)
FS   = ("Segoe UI",  9)
FT   = ("Segoe UI", 28, "bold")   # title / hero text


# ══════════════════════════════════════════════════════════════════════════════
#  Helpers
# ══════════════════════════════════════════════════════════════════════════════

def lbl(parent, text, font=FB, fg=FG, **kw):
    return tk.Label(parent, text=text, font=font, fg=fg,
                    bg=kw.pop("bg", parent.cget("bg")), **kw)

def btn(parent, text, cmd, color=ACCENT, fg="white", **kw):
    return tk.Button(parent, text=text, command=cmd,
                     font=FB, bg=color, fg=fg,
                     activebackground=color, activeforeground=fg,
                     relief="flat", bd=0, padx=14, pady=8,
                     cursor="hand2", **kw)

def ent(parent, width=28, show=None, **kw):
    e = tk.Entry(parent, font=FB, width=width,
                 bg=CARD, fg=FG, insertbackground=FG,
                 relief="flat", bd=0,
                 highlightthickness=1,
                 highlightbackground=BORDER,
                 highlightcolor=ACCENT,
                 show=show or "", **kw)
    return e

def sep(parent):
    tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", padx=16, pady=6)

def field_row(parent, label_text, entry_widget, row):
    """Place a label+entry pair in a grid form."""
    lbl(parent, label_text, fg=FG2).grid(
        row=row, column=0, sticky="e", padx=(0, 12), pady=7)
    entry_widget.grid(row=row, column=1, pady=7, sticky="w")


# ══════════════════════════════════════════════════════════════════════════════
#  Root application
# ══════════════════════════════════════════════════════════════════════════════

class App(tk.Tk):
    """
    Manages two top-level states:
      • "login"  — the full-screen login/role-select page
      • "app"    — the main sidebar + content layout

    current_role : "admin" | "student" | None
    current_user : student dict when role=="student", else None
    """

    def __init__(self):
        super().__init__()
        self.title("ASIRS — Automated Student Information Retrieval System")
        self.configure(bg=BG)
        self.state("zoomed")
        try:
            self.attributes("-zoomed", True)
        except Exception:
            pass
        self.minsize(900, 600)

        self.db   = DatabaseManager()
        self.face = FaceRecognizer(self.db)

        self.current_role = None
        self.current_user = None

        # master containers
        self.login_frame = LoginPage(self, self)
        self.app_frame   = tk.Frame(self, bg=BG)

        self._build_app_layout()

        # start on login page
        self.show_login()

    # ── navigation ────────────────────────────────────────────────────────────

    def show_login(self):
        self.app_frame.pack_forget()
        self.login_frame.pack(fill="both", expand=True)
        self.login_frame.reset()

    def show_app(self, role: str, user=None):
        """Switch to main app layout after successful login."""
        self.current_role = role
        self.current_user = user
        self.login_frame.pack_forget()
        self.app_frame.pack(fill="both", expand=True)
        self._configure_sidebar(role)
        if role == "admin":
            self._show_frame("home")
        else:
            self._show_frame("my_profile")

    def logout(self):
        self.current_role = None
        self.current_user = None
        # stop any live webcam
        if hasattr(self.frames.get("identify", object()), "_running"):
            self.frames["identify"].on_show = lambda: None
            try:
                self.frames["identify"]._running = False
            except Exception:
                pass
        self.show_login()

    # ── app layout ────────────────────────────────────────────────────────────

    def _build_app_layout(self):
        f = self.app_frame

        # sidebar
        self.sidebar = tk.Frame(f, bg=SURFACE, width=230)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # logo block
        tk.Frame(self.sidebar, bg=SURFACE, height=16).pack()
        lbl(self.sidebar, "◈", font=("Segoe UI", 26), fg=ACCENT,
            bg=SURFACE).pack(pady=(10, 2))
        lbl(self.sidebar, "ASIRS", font=("Segoe UI", 14, "bold"),
            fg=FG, bg=SURFACE).pack()
        self.role_lbl = lbl(self.sidebar, "", font=FS, fg=FG2, bg=SURFACE)
        self.role_lbl.pack(pady=(2, 14))
        sep(self.sidebar)

        # nav buttons (stored so we can show/hide by role)
        self._nav_btns = {}
        nav_items = [
            ("home",       "⌂  Home",               "admin"),
            ("identify",   "⊙  Identify Student",    "admin"),
            ("register",   "⊕  Register Student",    "admin"),
            ("records",    "≡  View All Records",     "admin"),
            ("manage",     "✎  Update / Delete",      "admin"),
            ("my_profile", "◉  My Profile",           "student"),
        ]
        for tag, text, role in nav_items:
            b = tk.Button(
                self.sidebar, text=text, anchor="w",
                font=FB, bg=SURFACE, fg=FG2,
                activebackground=ACCENT, activeforeground="white",
                relief="flat", bd=0, padx=20, pady=10,
                cursor="hand2",
                command=lambda t=tag: self._show_frame(t)
            )
            b.pack(fill="x", padx=8, pady=1)
            self._nav_btns[tag] = (b, role)

        # logout at bottom
        tk.Frame(self.sidebar, bg=SURFACE).pack(expand=True)
        sep(self.sidebar)
        btn(self.sidebar, "⏻  Logout", self.logout,
            color=DANGER).pack(fill="x", padx=16, pady=12)

        # content area
        self.content = tk.Frame(f, bg=BG)
        self.content.pack(side="right", fill="both", expand=True)

        self.frames = {}
        for Cls, tag in [
            (HomeFrame,      "home"),
            (IdentifyFrame,  "identify"),
            (RegisterFrame,  "register"),
            (RecordsFrame,   "records"),
            (ManageFrame,    "manage"),
            (MyProfileFrame, "my_profile"),
        ]:
            frm = Cls(self.content, self)
            self.frames[tag] = frm
            frm.place(relwidth=1, relheight=1)

    def _configure_sidebar(self, role: str):
        """Show only nav buttons relevant to current role."""
        role_label = "Admin Panel" if role == "admin" else "Student Portal"
        self.role_lbl.config(
            text=role_label,
            fg=ACCENT if role == "admin" else ACCENT2
        )
        for tag, (b, allowed_role) in self._nav_btns.items():
            if role == allowed_role:
                b.pack(fill="x", padx=8, pady=1)
            else:
                b.pack_forget()

    def _show_frame(self, tag: str):
        for t, (b, _) in self._nav_btns.items():
            b.config(
                bg=ACCENT if t == tag else SURFACE,
                fg="white" if t == tag else FG2
            )
        self.frames[tag].tkraise()
        if hasattr(self.frames[tag], "on_show"):
            self.frames[tag].on_show()


# ══════════════════════════════════════════════════════════════════════════════
#  Login Page
# ══════════════════════════════════════════════════════════════════════════════

class LoginPage(tk.Frame):
    """
    Full-screen landing page with two login panels side-by-side:
      LEFT  — Admin login (username + password)
      RIGHT — Student login (email + date of birth)
    """

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        # ── hero header ──────────────────────────────────────────────────────
        hero = tk.Frame(self, bg=BG)
        hero.pack(pady=(50, 10))
        lbl(hero, "◈  ASIRS", font=FT, fg=ACCENT).pack()
        lbl(hero, "Automated Student Information Retrieval System",
            font=FB, fg=FG2).pack(pady=(4, 0))

        # ── two-panel row ─────────────────────────────────────────────────────
        panels = tk.Frame(self, bg=BG)
        panels.pack(pady=30, padx=60)

        # ── Admin panel ───────────────────────────────────────────────────────
        adm = tk.Frame(panels, bg=SURFACE, padx=36, pady=32)
        adm.grid(row=0, column=0, padx=20, sticky="n")

        lbl(adm, "Admin Login", font=FH2, fg=ACCENT, bg=SURFACE).pack(pady=(0, 4))
        lbl(adm, "Full system access", font=FS, fg=FG2, bg=SURFACE).pack(pady=(0, 20))

        form_a = tk.Frame(adm, bg=SURFACE)
        form_a.pack()
        lbl(form_a, "Username", fg=FG2, bg=SURFACE).grid(
            row=0, column=0, sticky="e", padx=(0, 10), pady=8)
        self.adm_user = ent(form_a, width=24)
        self.adm_user.grid(row=0, column=1, pady=8)

        lbl(form_a, "Password", fg=FG2, bg=SURFACE).grid(
            row=1, column=0, sticky="e", padx=(0, 10), pady=8)
        self.adm_pass = ent(form_a, width=24, show="•")
        self.adm_pass.grid(row=1, column=1, pady=8)
        self.adm_pass.bind("<Return>", lambda e: self._admin_login())

        self.adm_err = lbl(adm, "", font=FS, fg=DANGER, bg=SURFACE)
        self.adm_err.pack(pady=(6, 0))

        btn(adm, "Login as Admin", self._admin_login,
            color=ACCENT).pack(pady=(14, 0), fill="x")

        # default creds hint
        lbl(adm, "Default: admin / admin123", font=FS,
            fg=FG2, bg=SURFACE).pack(pady=(10, 0))

        # vertical divider
        tk.Frame(panels, bg=BORDER, width=1).grid(
            row=0, column=1, sticky="ns", padx=10)

        # ── Student panel ─────────────────────────────────────────────────────
        stu = tk.Frame(panels, bg=SURFACE, padx=36, pady=32)
        stu.grid(row=0, column=2, padx=20, sticky="n")

        lbl(stu, "Student Login", font=FH2, fg=ACCENT2, bg=SURFACE).pack(pady=(0, 4))
        lbl(stu, "View your own profile", font=FS, fg=FG2, bg=SURFACE).pack(pady=(0, 20))

        form_s = tk.Frame(stu, bg=SURFACE)
        form_s.pack()
        lbl(form_s, "Email", fg=FG2, bg=SURFACE).grid(
            row=0, column=0, sticky="e", padx=(0, 10), pady=8)
        self.stu_email = ent(form_s, width=24)
        self.stu_email.grid(row=0, column=1, pady=8)

        lbl(form_s, "Date of Birth", fg=FG2, bg=SURFACE).grid(
            row=1, column=0, sticky="e", padx=(0, 10), pady=8)
        self.stu_dob = ent(form_s, width=24)
        self.stu_dob.grid(row=1, column=1, pady=8)
        lbl(form_s, "Format: YYYY-MM-DD", font=FS, fg=FG2,
            bg=SURFACE).grid(row=2, column=1, sticky="w", pady=(0, 4))
        self.stu_dob.bind("<Return>", lambda e: self._student_login())

        self.stu_err = lbl(stu, "", font=FS, fg=DANGER, bg=SURFACE)
        self.stu_err.pack(pady=(6, 0))

        btn(stu, "Login as Student", self._student_login,
            color=ACCENT2).pack(pady=(14, 0), fill="x")

        lbl(stu, "Credentials set by your admin", font=FS,
            fg=FG2, bg=SURFACE).pack(pady=(10, 0))

    # ── auth handlers ─────────────────────────────────────────────────────────

    def _admin_login(self):
        u = self.adm_user.get().strip()
        p = self.adm_pass.get().strip()
        if not u or not p:
            self.adm_err.config(text="Enter username and password.")
            return
        if self.app.db.verify_admin(u, p):
            self.adm_err.config(text="")
            self.app.show_app("admin")
        else:
            self.adm_err.config(text="Invalid username or password.")
            self.adm_pass.delete(0, tk.END)

    def _student_login(self):
        email = self.stu_email.get().strip()
        dob   = self.stu_dob.get().strip()
        if not email or not dob:
            self.stu_err.config(text="Enter email and date of birth.")
            return
        student = self.app.db.verify_student(email, dob)
        if student:
            self.stu_err.config(text="")
            self.app.show_app("student", user=student)
        else:
            self.stu_err.config(
                text="No matching account found.\nCheck email and date of birth.")

    def reset(self):
        """Clear all fields when returning to login page."""
        for w in (self.adm_user, self.adm_pass,
                  self.stu_email, self.stu_dob):
            w.delete(0, tk.END)
        self.adm_err.config(text="")
        self.stu_err.config(text="")
        self.adm_user.focus_set()


# ══════════════════════════════════════════════════════════════════════════════
#  Frame: Home  (admin only)
# ══════════════════════════════════════════════════════════════════════════════

class HomeFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        tk.Frame(self, bg=BG).pack(expand=True)
        lbl(self, "Welcome, Admin", font=FH1, fg=FG).pack(pady=(0, 6))
        lbl(self, "Use the sidebar to manage students and run identifications.",
            font=FB, fg=FG2).pack()

        card = tk.Frame(self, bg=SURFACE, padx=40, pady=22)
        card.pack(pady=28)
        self._stat = tk.Label(card, text="", font=("Consolas", 13),
                              fg=ACCENT, bg=SURFACE)
        self._stat.pack()

        btn_row = tk.Frame(self, bg=BG)
        btn_row.pack(pady=6)
        btn(btn_row, "⊙  Identify Student",
            lambda: app._show_frame("identify")).pack(side="left", padx=8)
        btn(btn_row, "⊕  Register Student",
            lambda: app._show_frame("register"),
            color=ACCENT2).pack(side="left", padx=8)

        tk.Frame(self, bg=BG).pack(expand=True)

    def on_show(self):
        n = self.app.db.count_students()
        self._stat.config(
            text=f"{n}  student{'s' if n != 1 else ''} registered")


# ══════════════════════════════════════════════════════════════════════════════
#  Frame: My Profile  (student only)
# ══════════════════════════════════════════════════════════════════════════════

class MyProfileFrame(tk.Frame):
    """Read-only view of the logged-in student's own record."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=30, pady=(28, 10))
        lbl(hdr, "◉  My Profile", font=FH1, fg=FG).pack(side="left")

        # card container
        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True, padx=30, pady=10)

        # photo panel (left)
        self.photo_lbl = tk.Label(outer, bg=SURFACE, width=22, height=14,
                                  text="No photo", font=FS, fg=FG2)
        self.photo_lbl.pack(side="left", padx=(0, 30), anchor="n")

        # details panel (right)
        detail = tk.Frame(outer, bg=BG)
        detail.pack(side="left", fill="both", expand=True)

        self._vars = {}
        fields = [
            ("Student ID",     "student_id"),
            ("Full Name",      "name"),
            ("Branch",         "branch"),
            ("Year",           "year"),
            ("Email",          "email"),
            ("Phone",          "phone"),
            ("Date of Birth",  "date_of_birth"),
            ("Registered On",  "created_at"),
        ]
        for i, (label_text, key) in enumerate(fields):
            v = tk.StringVar()
            self._vars[key] = v
            row = tk.Frame(detail, bg=BG)
            row.pack(fill="x", pady=5)
            lbl(row, label_text, font=FS, fg=FG2,
                width=16, anchor="e").pack(side="left", padx=(0, 12))
            tk.Label(row, textvariable=v, font=FB, fg=FG,
                     bg=CARD, padx=12, pady=4,
                     anchor="w", relief="flat").pack(side="left", fill="x",
                                                      expand=True)

        # logout hint
        lbl(self, "You can only view your own information. Contact admin for changes.",
            font=FS, fg=FG2).pack(side="bottom", pady=12)

    def on_show(self):
        s = self.app.current_user
        if not s:
            return
        # refresh from DB in case admin updated it
        fresh = self.app.db.get_student(s["student_id"])
        if fresh:
            s = fresh
            self.app.current_user = fresh

        for key, var in self._vars.items():
            val = str(s.get(key, "") or "")
            if key == "created_at":
                val = val[:10]
            var.set(val)

        # load photo if it exists
        img_path = s.get("image_path", "")
        if img_path and os.path.isfile(img_path):
            try:
                img   = Image.open(img_path).resize((200, 200))
                imgtk = ImageTk.PhotoImage(img)
                self.photo_lbl.configure(image=imgtk, text="")
                self.photo_lbl.image = imgtk
            except Exception:
                self.photo_lbl.configure(image="", text="No photo")
        else:
            self.photo_lbl.configure(image="", text="No photo")


# ══════════════════════════════════════════════════════════════════════════════
#  Frame: Identify Student  (admin only)
# ══════════════════════════════════════════════════════════════════════════════

class IdentifyFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app          = app
        self._cam         = None
        self._running     = False
        self._after_id    = None
        self._identifying = False
        self._last_id_t   = 0
        self._build()

    def _build(self):
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=24, pady=(20, 6))
        lbl(hdr, "⊙  Identify Student", font=FH1, fg=FG).pack(side="left")

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=24, pady=6)

        # preview
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True)

        pw = tk.Frame(left, bg=SURFACE,
                      highlightthickness=1, highlightbackground=BORDER)
        pw.pack(pady=(0, 10), fill="both", expand=True)
        self.preview = tk.Label(pw, bg=SURFACE,
                                text="Camera preview will appear here",
                                font=FB, fg=FG2)
        self.preview.pack(fill="both", expand=True)

        btn_row = tk.Frame(left, bg=BG)
        btn_row.pack(pady=4)
        btn(btn_row, "▶  Start Webcam",  self._start).pack(side="left", padx=5)
        btn(btn_row, "■  Stop Camera",   self._stop,
            color="#5c5f7a").pack(side="left", padx=5)
        btn(btn_row, "🖿  Load Image",   self._load,
            color=ACCENT2).pack(side="left", padx=5)

        # result panel
        right = tk.Frame(body, bg=SURFACE, width=310, padx=20, pady=20)
        right.pack(side="right", fill="y", padx=(16, 0))
        right.pack_propagate(False)
        lbl(right, "Recognition Result", font=FH2,
            fg=FG, bg=SURFACE).pack(anchor="w", pady=(0, 12))

        self.res_var = tk.StringVar(value="No result yet.")
        self.res_lbl = tk.Label(right, textvariable=self.res_var,
                                font=FM, bg=SURFACE, fg=ACCENT,
                                justify="left", wraplength=270, anchor="nw")
        self.res_lbl.pack(anchor="nw")

        self.status_var = tk.StringVar(value="Ready.")
        tk.Label(self, textvariable=self.status_var,
                 font=FS, bg=SURFACE, fg=FG2,
                 anchor="w", padx=16, pady=5).pack(fill="x", side="bottom")

    def _start(self):
        if self._running:
            return
        self._cam = cv2.VideoCapture(0)
        if not self._cam.isOpened():
            messagebox.showerror("Camera Error",
                                 "Cannot open webcam. Use Load Image instead.")
            return
        self._running   = True
        self._last_id_t = 0
        self.status_var.set("Webcam active — auto-identifying every 2 s …")
        self._loop()

    def _loop(self):
        if not self._running:
            return
        ret, frame = self._cam.read()
        if ret:
            rgb  = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            locs = self.app.face.detect_faces(rgb)
            for (top, right, bottom, left) in locs:
                cv2.rectangle(frame, (left, top), (right, bottom),
                              (79, 110, 247), 2)
            now = time.time() * 1000
            if (locs and not self._identifying
                    and (now - self._last_id_t) >= 2000):
                self._last_id_t = now
                self._identify(rgb)

            img   = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            img   = img.resize((820, 600))
            imgtk = ImageTk.PhotoImage(img)
            self.preview.configure(image=imgtk, text="")
            self.preview.image = imgtk

        self._after_id = self.after(30, self._loop)

    def _stop(self):
        self._running = False
        if self._after_id:
            self.after_cancel(self._after_id)
        if self._cam and self._cam.isOpened():
            self._cam.release()
            self._cam = None
        self.status_var.set("Camera stopped.")

    def _load(self):
        path = filedialog.askopenfilename(
            filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp")])
        if not path:
            return
        frame = cv2.imread(path)
        if frame is None:
            messagebox.showerror("Error", "Cannot read image.")
            return
        rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img   = Image.fromarray(rgb).resize((820, 600))
        imgtk = ImageTk.PhotoImage(img)
        self.preview.configure(image=imgtk, text="")
        self.preview.image = imgtk
        self.status_var.set(f"Loaded: {os.path.basename(path)}")
        self._identify(rgb)

    def _identify(self, rgb):
        self._identifying = True
        self.res_var.set("⏳  Recognising …")
        self.status_var.set("Scanning face …")

        def worker():
            try:
                student, conf = self.app.face.identify(rgb)
                if student:
                    c = f"{conf:.1f}%"
                    msg = (f"✔  MATCH FOUND\n"
                           f"{'─'*28}\n"
                           f"ID     : {student['student_id']}\n"
                           f"Name   : {student['name']}\n"
                           f"Branch : {student['branch']}\n"
                           f"Year   : {student['year']}\n"
                           f"Email  : {student['email']}\n"
                           f"Phone  : {student['phone']}\n"
                           f"{'─'*28}\n"
                           f"Confidence : {c}")
                    self.res_lbl.config(fg=ACCENT2)
                else:
                    msg = "✘  No match found.\n\nFace not in database\nor no face detected."
                    self.res_lbl.config(fg=DANGER)
                self.res_var.set(msg)
                self.status_var.set("Auto-scanning every 2 seconds …")
            finally:
                self._identifying = False
        threading.Thread(target=worker, daemon=True).start()

    def on_show(self):
        self._stop()
        self.res_var.set("No result yet.")
        self.res_lbl.config(fg=ACCENT)
        self.status_var.set("Ready.")


# ══════════════════════════════════════════════════════════════════════════════
#  Frame: Register Student  (admin only)
# ══════════════════════════════════════════════════════════════════════════════

class RegisterFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app    = app
        self._image = None
        self._build()

    def _build(self):
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=24, pady=(20, 6))
        lbl(hdr, "⊕  Register New Student", font=FH1, fg=FG).pack(side="left")

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=24, pady=6)

        # form (left)
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True)
        form = tk.Frame(left, bg=BG)
        form.pack(pady=6)

        fields = [
            ("Student ID",           "sid"),
            ("Full Name",            "name"),
            ("Branch / Department",  "branch"),
            ("Year / Semester",      "year"),
            ("Email Address",        "email"),
            ("Phone Number",         "phone"),
            ("Date of Birth",        "dob"),
        ]
        self._ents = {}
        for i, (lbl_t, key) in enumerate(fields):
            lbl(form, lbl_t, fg=FG2).grid(
                row=i, column=0, sticky="e", padx=(0, 10), pady=6)
            e = ent(form, width=30)
            e.grid(row=i, column=1, pady=6, sticky="w")
            self._ents[key] = e
        # dob hint
        lbl(form, "Format: YYYY-MM-DD", font=FS, fg=FG2).grid(
            row=fields.index(("Date of Birth", "dob")) + 1,
            column=1, sticky="w", pady=(0, 4))

        self._status = tk.StringVar()
        tk.Label(left, textvariable=self._status,
                 font=FB, bg=BG, fg=ACCENT2).pack(pady=4)
        btn(left, "💾  Register Student",
            self._save, color=ACCENT2).pack(pady=6)

        # photo (right)
        right = tk.Frame(body, bg=SURFACE, width=270, padx=20, pady=20)
        right.pack(side="right", fill="y", padx=(20, 0))
        right.pack_propagate(False)
        lbl(right, "Student Photo", font=FH2,
            fg=FG, bg=SURFACE).pack(pady=(0, 10))

        self.thumb = tk.Label(right, bg=CARD, width=24, height=13,
                              text="No photo yet", font=FS, fg=FG2)
        self.thumb.pack(pady=(0, 12))
        btn(right, "📷  Webcam Capture",  self._webcam).pack(fill="x", pady=4)
        btn(right, "🖿  Load from File",  self._load_file,
            color="#5c5f7a").pack(fill="x", pady=4)
        self._img_status = lbl(right, "", font=FS, fg=ACCENT2, bg=SURFACE)
        self._img_status.pack(pady=4)

    def _webcam(self):
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            messagebox.showerror("Camera", "Cannot open webcam.")
            return
        messagebox.showinfo("Webcam", "Press SPACE to capture, ESC to cancel.")
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            cv2.imshow("Capture — SPACE=snap  ESC=cancel", frame)
            k = cv2.waitKey(1) & 0xFF
            if k == 32:
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    self._image = np.ascontiguousarray(np.array(rgb, dtype=np.uint8))
                    break
            elif k == 27:
                break
        cap.release()
        cv2.destroyAllWindows()
        self._show_thumb()

    def _load_file(self):
        path = filedialog.askopenfilename(
            filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp")])
        if not path:
            return
        # Use Pillow to load — handles all formats and always gives uint8 RGB
        try:
            pil_img = Image.open(path).convert("RGB")
            self._image = np.ascontiguousarray(np.array(pil_img, dtype=np.uint8))
        except Exception:
            messagebox.showerror("Error", "Cannot read image.")
            return
        self._show_thumb()

    def _show_thumb(self):
        if self._image is None:
            return
        img   = Image.fromarray(self._image).resize((200, 160))
        imgtk = ImageTk.PhotoImage(img)
        self.thumb.configure(image=imgtk, text="")
        self.thumb.image = imgtk
        self._img_status.config(text="✔  Photo ready")

    def _save(self):
        d = {k: e.get().strip() for k, e in self._ents.items()}

        if not d["sid"]:
            messagebox.showwarning("Missing", "Student ID is required.")
            return
        if not d["name"]:
            messagebox.showwarning("Missing", "Full Name is required.")
            return
        if not d["email"]:
            messagebox.showwarning("Missing", "Email is required (used for student login).")
            return
        if not d["dob"]:
            messagebox.showwarning(
                "Missing",
                "Date of Birth is required (used for student login).\nFormat: YYYY-MM-DD"
            )
            return
        if self._image is None:
            messagebox.showwarning("No Photo", "Please capture or load a photo.")
            return

        # Convert to strict uint8 RGB C-contiguous array (face_recognition requirement)
        pil_img = Image.fromarray(self._image).convert("RGB")
        img_rgb = np.ascontiguousarray(np.array(pil_img, dtype=np.uint8))

        locs = self.app.face.detect_faces(img_rgb)

        if not locs:
            messagebox.showerror(
                "No Face",
                "No face detected. Use a clear, front-facing photo."
            )
            return

        enc = self.app.face.encode_face(img_rgb, locs)

        if enc is None:
            messagebox.showerror(
                "Error",
                "Could not encode face. Try another photo."
            )
            return

        # ✅ Save image
        img_path = os.path.join(IMAGES_DIR, f"{d['sid']}.jpg")
        Image.fromarray(img_rgb).save(img_path)

        # ✅ Save to DB
        ok, msg = self.app.db.add_student(
            student_id=d["sid"],
            name=d["name"],
            branch=d["branch"],
            year=d["year"],
            email=d["email"],
            phone=d["phone"],
            date_of_birth=d["dob"],
            image_path=img_path,
            face_encoding=enc   # ✅ now enc is defined
        )

        if ok:
            self.app.face.reload_encodings()
            messagebox.showinfo(
                "Success",
                f"'{d['name']}' registered!\n\n"
                f"Student login:\n"
                f"  Email       : {d['email']}\n"
                f"  Date of Birth: {d['dob']}"
            )
            self._clear()
        else:
            messagebox.showerror("DB Error", msg)

    def _clear(self):
        for e in self._ents.values():
            e.delete(0, tk.END)
        self._image = None
        self.thumb.configure(image="", text="No photo yet")
        self.thumb.image = None
        self._img_status.config(text="")
        self._status.set("")

    def on_show(self):
        self._clear()


# ══════════════════════════════════════════════════════════════════════════════
#  Frame: View All Records  (admin only)
# ══════════════════════════════════════════════════════════════════════════════

class RecordsFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=24, pady=(20, 6))
        lbl(hdr, "≡  All Student Records", font=FH1, fg=FG).pack(side="left")
        btn(hdr, "↺  Refresh", self._load,
            color="#5c5f7a").pack(side="right")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("S.Treeview",
                        background=CARD, foreground=FG,
                        rowheight=28, fieldbackground=CARD,
                        font=("Consolas", 10))
        style.configure("S.Treeview.Heading",
                        background=SURFACE, foreground=ACCENT,
                        font=("Segoe UI", 10, "bold"))
        style.map("S.Treeview", background=[("selected", ACCENT)])

        wrap = tk.Frame(self, bg=BG)
        wrap.pack(fill="both", expand=True, padx=24, pady=8)

        cols = ("ID", "Name", "Branch", "Year",
                "Email", "Phone", "Date of Birth", "Registered")
        self.tree = ttk.Treeview(wrap, columns=cols,
                                  show="headings", style="S.Treeview")
        widths = [90, 160, 120, 80, 190, 110, 110, 100]
        for col, w in zip(cols, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w, anchor="center")

        vsb = ttk.Scrollbar(wrap, orient="vertical",
                             command=self.tree.yview)
        hsb = ttk.Scrollbar(wrap, orient="horizontal",
                             command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set,
                             xscrollcommand=hsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right",  fill="y")
        hsb.pack(side="bottom", fill="x")

        self._count_var = tk.StringVar()
        tk.Label(self, textvariable=self._count_var,
                 font=FS, fg=FG2, bg=BG).pack(pady=4)

    def _load(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        students = self.app.db.get_all_students()
        for s in students:
            self.tree.insert("", "end", values=(
                s["student_id"], s["name"],
                s["branch"],    s["year"],
                s["email"],     s["phone"],
                s.get("date_of_birth", ""),
                s.get("created_at", "")[:10]
            ))
        n = len(students)
        self._count_var.set(f"{n} student{'s' if n != 1 else ''} total")

    def on_show(self):
        self._load()


# ══════════════════════════════════════════════════════════════════════════════
#  Frame: Update / Delete  (admin only)
# ══════════════════════════════════════════════════════════════════════════════

class ManageFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=24, pady=(20, 6))
        lbl(hdr, "✎  Update / Delete Student", font=FH1, fg=FG).pack(side="left")

        sr = tk.Frame(self, bg=BG)
        sr.pack(padx=24, pady=8, anchor="w")
        lbl(sr, "Student ID:", fg=FG2).pack(side="left", padx=(0, 8))
        self._sid = ent(sr, width=20)
        self._sid.pack(side="left", padx=(0, 8))
        self._sid.bind("<Return>", lambda e: self._search())
        btn(sr, "Search", self._search).pack(side="left")

        form = tk.Frame(self, bg=BG)
        form.pack(padx=24, pady=4)

        fields = [
            ("Full Name",           "name"),
            ("Branch / Department", "branch"),
            ("Year / Semester",     "year"),
            ("Email Address",       "email"),
            ("Phone Number",        "phone"),
            ("Date of Birth",       "dob"),
        ]
        self._ents = {}
        for i, (lbl_t, key) in enumerate(fields):
            lbl(form, lbl_t, fg=FG2).grid(
                row=i, column=0, sticky="e", padx=(0, 10), pady=7)
            e = ent(form, width=32)
            e.grid(row=i, column=1, pady=7, sticky="w")
            self._ents[key] = e
        lbl(form, "Format: YYYY-MM-DD", font=FS, fg=FG2).grid(
            row=len(fields), column=1, sticky="w", pady=(0, 4))

        br = tk.Frame(self, bg=BG)
        br.pack(padx=24, pady=10, anchor="w")
        btn(br, "💾  Save Changes", self._update,
            color=ACCENT2).pack(side="left", padx=(0, 8))
        btn(br, "🗑  Delete Student", self._delete,
            color=DANGER).pack(side="left")

        self._status_var = tk.StringVar()
        tk.Label(self, textvariable=self._status_var,
                 font=FB, bg=BG, fg=ACCENT).pack(padx=24, anchor="w")

    def _search(self):
        sid = self._sid.get().strip()
        if not sid:
            return
        s = self.app.db.get_student(sid)
        if not s:
            messagebox.showwarning("Not Found", f"No student with ID '{sid}'.")
            return
        self._ents["name"].delete(0, tk.END)
        self._ents["name"].insert(0, s["name"])
        self._ents["branch"].delete(0, tk.END)
        self._ents["branch"].insert(0, s["branch"])
        self._ents["year"].delete(0, tk.END)
        self._ents["year"].insert(0, s["year"])
        self._ents["email"].delete(0, tk.END)
        self._ents["email"].insert(0, s["email"])
        self._ents["phone"].delete(0, tk.END)
        self._ents["phone"].insert(0, s["phone"])
        self._ents["dob"].delete(0, tk.END)
        self._ents["dob"].insert(0, s.get("date_of_birth", ""))
        self._status_var.set(f"Loaded record for  {s['name']}")

    def _update(self):
        sid = self._sid.get().strip()
        if not sid:
            messagebox.showwarning("No ID", "Search for a student first.")
            return
        ok, msg = self.app.db.update_student(
            student_id    = sid,
            name          = self._ents["name"].get(),
            branch        = self._ents["branch"].get(),
            year          = self._ents["year"].get(),
            email         = self._ents["email"].get(),
            phone         = self._ents["phone"].get(),
            date_of_birth = self._ents["dob"].get(),
        )
        self._status_var.set(
            "✔  Changes saved." if ok else f"✘  {msg}")

    def _delete(self):
        sid = self._sid.get().strip()
        if not sid:
            return
        if not messagebox.askyesno("Confirm Delete",
                                   f"Permanently delete student '{sid}'?\n"
                                   "This cannot be undone."):
            return
        ok, msg = self.app.db.delete_student(sid)
        if ok:
            self.app.face.reload_encodings()
            self._status_var.set("🗑  Student deleted.")
            self._sid.delete(0, tk.END)
            for e in self._ents.values():
                e.delete(0, tk.END)
        else:
            messagebox.showerror("Error", msg)

    def on_show(self):
        self._status_var.set("")


# ══════════════════════════════════════════════════════════════════════════════
#  Entry point
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    app = App()
    app.mainloop()
