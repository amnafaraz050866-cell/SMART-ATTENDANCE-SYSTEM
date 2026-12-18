import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import csv
from datetime import date

DB_NAME = "attendance.db"

def connect_db():
    return sqlite3.connect(DB_NAME)

def setup_database():
    with connect_db() as con:
        cur = con.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS students (
                roll_no TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                class_name TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                roll_no TEXT NOT NULL,
                attendance_date TEXT NOT NULL,
                status TEXT NOT NULL,
                UNIQUE(roll_no, attendance_date),
                FOREIGN KEY(roll_no) REFERENCES students(roll_no)
            )
        """)
        con.commit()

def refresh_students():
    for item in student_tree.get_children():
        student_tree.delete(item)
    with connect_db() as con:
        rows = con.execute(
            "SELECT roll_no, name, class_name FROM students ORDER BY roll_no"
        ).fetchall()
    for row in rows:
        student_tree.insert("", tk.END, values=row)
    student_combo["values"] = [f"{r[0]} - {r[1]}" for r in rows]

def add_student():
    roll = roll_entry.get().strip()
    name = name_entry.get().strip()
    class_name = class_entry.get().strip()
    if not roll or not name or not class_name:
        messagebox.showwarning("Missing information", "Please enter roll number, student name, and class.")
        return
    try:
        with connect_db() as con:
            con.execute(
                "INSERT INTO students (roll_no, name, class_name) VALUES (?, ?, ?)",
                (roll, name, class_name)
            )
            con.commit()
        messagebox.showinfo("Success", "Student added successfully.")
        roll_entry.delete(0, tk.END)
        name_entry.delete(0, tk.END)
        class_entry.delete(0, tk.END)
        refresh_students()
    except sqlite3.IntegrityError:
        messagebox.showerror("Duplicate roll number", "This roll number already exists.")

def mark_attendance():
    selected = student_combo.get()
    selected_date = date_entry.get().strip()
    status = status_combo.get()
    if not selected:
        messagebox.showwarning("Select student", "Please select a student.")
        return
    if not selected_date:
        messagebox.showwarning("Date required", "Enter a date in YYYY-MM-DD format.")
        return
    try:
        date.fromisoformat(selected_date)
    except ValueError:
        messagebox.showerror("Invalid date", "Use date format YYYY-MM-DD, for example 2026-12-18.")
        return
    roll = selected.split(" - ", 1)[0]
    try:
        with connect_db() as con:
            con.execute("""
                INSERT INTO attendance (roll_no, attendance_date, status)
                VALUES (?, ?, ?)
                ON CONFLICT(roll_no, attendance_date)
                DO UPDATE SET status = excluded.status
            """, (roll, selected_date, status))
            con.commit()
        messagebox.showinfo("Saved", f"{status} attendance saved for {selected_date}.")
        show_records()
    except sqlite3.Error as e:
        messagebox.showerror("Database error", str(e))

def show_records():
    for item in record_tree.get_children():
        record_tree.delete(item)
    selected_date = filter_date_entry.get().strip()
    query = """
        SELECT a.attendance_date, s.roll_no, s.name, s.class_name, a.status
        FROM attendance a
        JOIN students s ON s.roll_no = a.roll_no
    """
    params = ()
    if selected_date:
        query += " WHERE a.attendance_date = ?"
        params = (selected_date,)
    query += " ORDER BY a.attendance_date DESC, s.roll_no"
    with connect_db() as con:
        rows = con.execute(query, params).fetchall()
    for row in rows:
        record_tree.insert("", tk.END, values=row)
    total = len(rows)
    present = sum(1 for r in rows if r[4] == "Present")
    absent = sum(1 for r in rows if r[4] == "Absent")
    summary_label.config(text=f"Records: {total}    Present: {present}    Absent: {absent}")

def export_csv():
    selected_date = filter_date_entry.get().strip()
    query = """
        SELECT a.attendance_date, s.roll_no, s.name, s.class_name, a.status
        FROM attendance a
        JOIN students s ON s.roll_no = a.roll_no
    """
    params = ()
    if selected_date:
        query += " WHERE a.attendance_date = ?"
        params = (selected_date,)
    query += " ORDER BY a.attendance_date DESC, s.roll_no"
    with connect_db() as con:
        rows = con.execute(query, params).fetchall()
    if not rows:
        messagebox.showinfo("No records", "There are no attendance records to export.")
        return
    path = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV files", "*.csv")],
        initialfile="attendance_report.csv"
    )
    if not path:
        return
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["Date", "Roll Number", "Student Name", "Class", "Status"])
        writer.writerows(rows)
    messagebox.showinfo("Export complete", f"Attendance report saved to:\n{path}")

def clear_filter():
    filter_date_entry.delete(0, tk.END)
    show_records()

setup_database()

app = tk.Tk()
app.title("Smart Attendance System for Students")
app.geometry("1000x720")
app.minsize(850, 620)
app.configure(bg="#eef3f8")

title = tk.Label(app, text="SMART ATTENDANCE SYSTEM",
                 font=("Arial", 22, "bold"), bg="#eef3f8", fg="#173b63")
title.pack(pady=(15, 3))
subtitle = tk.Label(app, text="Student Attendance Management",
                    font=("Arial", 11), bg="#eef3f8", fg="#53677d")
subtitle.pack(pady=(0, 12))

notebook = ttk.Notebook(app)
notebook.pack(fill="both", expand=True, padx=18, pady=10)

student_tab = ttk.Frame(notebook, padding=15)
attendance_tab = ttk.Frame(notebook, padding=15)
records_tab = ttk.Frame(notebook, padding=15)
notebook.add(student_tab, text="Students")
notebook.add(attendance_tab, text="Mark Attendance")
notebook.add(records_tab, text="Attendance Records")

# Students tab
ttk.Label(student_tab, text="Add New Student", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 10))
form = ttk.Frame(student_tab)
form.pack(fill="x", pady=5)
ttk.Label(form, text="Roll Number").grid(row=0, column=0, sticky="w", padx=5, pady=5)
roll_entry = ttk.Entry(form, width=25)
roll_entry.grid(row=1, column=0, padx=5, pady=5)
ttk.Label(form, text="Student Name").grid(row=0, column=1, sticky="w", padx=5, pady=5)
name_entry = ttk.Entry(form, width=30)
name_entry.grid(row=1, column=1, padx=5, pady=5)
ttk.Label(form, text="Class / Semester").grid(row=0, column=2, sticky="w", padx=5, pady=5)
class_entry = ttk.Entry(form, width=25)
class_entry.grid(row=1, column=2, padx=5, pady=5)
ttk.Button(form, text="Add Student", command=add_student).grid(row=1, column=3, padx=10, pady=5)

student_tree = ttk.Treeview(student_tab, columns=("roll", "name", "class"), show="headings", height=15)
for col, label, width in [("roll", "Roll Number", 180), ("name", "Student Name", 350), ("class", "Class / Semester", 220)]:
    student_tree.heading(col, text=label)
    student_tree.column(col, width=width)
student_tree.pack(fill="both", expand=True, pady=12)

# Attendance tab
ttk.Label(attendance_tab, text="Record Student Attendance", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 15))
ttk.Label(attendance_tab, text="Select Student").pack(anchor="w")
student_combo = ttk.Combobox(attendance_tab, state="readonly", width=48)
student_combo.pack(anchor="w", pady=(4, 15))
ttk.Label(attendance_tab, text="Date (YYYY-MM-DD)").pack(anchor="w")
date_entry = ttk.Entry(attendance_tab, width=25)
date_entry.insert(0, date.today().isoformat())
date_entry.pack(anchor="w", pady=(4, 15))
ttk.Label(attendance_tab, text="Attendance Status").pack(anchor="w")
status_combo = ttk.Combobox(attendance_tab, values=["Present", "Absent"], state="readonly", width=22)
status_combo.set("Present")
status_combo.pack(anchor="w", pady=(4, 18))
ttk.Button(attendance_tab, text="Save Attendance", command=mark_attendance).pack(anchor="w")
ttk.Label(attendance_tab, text="Tip: If you save attendance for the same student and date again, the existing status will be updated.",
          wraplength=750).pack(anchor="w", pady=18)

# Records tab
ttk.Label(records_tab, text="View Attendance Records", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 10))
filter_frame = ttk.Frame(records_tab)
filter_frame.pack(fill="x", pady=5)
ttk.Label(filter_frame, text="Filter by date (YYYY-MM-DD), or leave blank:").pack(side="left", padx=(0, 8))
filter_date_entry = ttk.Entry(filter_frame, width=18)
filter_date_entry.pack(side="left", padx=5)
ttk.Button(filter_frame, text="Search", command=show_records).pack(side="left", padx=5)
ttk.Button(filter_frame, text="Clear Filter", command=clear_filter).pack(side="left", padx=5)
ttk.Button(filter_frame, text="Export CSV", command=export_csv).pack(side="right", padx=5)

record_tree = ttk.Treeview(records_tab, columns=("date", "roll", "name", "class", "status"), show="headings", height=16)
for col, label, width in [
    ("date", "Date", 130), ("roll", "Roll Number", 130),
    ("name", "Student Name", 230), ("class", "Class", 150), ("status", "Status", 120)
]:
    record_tree.heading(col, text=label)
    record_tree.column(col, width=width)
record_tree.pack(fill="both", expand=True, pady=12)
summary_label = ttk.Label(records_tab, text="Records: 0    Present: 0    Absent: 0", font=("Arial", 10, "bold"))
summary_label.pack(anchor="w")

refresh_students()
show_records()
app.mainloop()
