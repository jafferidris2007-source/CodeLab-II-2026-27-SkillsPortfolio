"""Heat Sheet - Student Marks Manager (Part 3: final version). Run with Python 3.
Reads studentMarks.txt and keeps a JSON copy of it in the same folder."""
import csv
import json
from io import StringIO
from tempfile import NamedTemporaryFile
import tkinter as tk
from dataclasses import asdict, dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

#The marks file is in the same folder as this script, so it works wherever the program is launched from.
# Reference: Python Software Foundation (n.d.). 
# pathlib — Object-oriented filesystem paths. https://docs.python.org/3/library/pathlib.html
MARKS = Path(__file__).resolve().with_name("studentMarks.txt")
HERE = MARKS.parent#The script's folder. The icon and sound are loaded from here too.

#The colours used in the app: paper, dark text, ocean blue and a light foam green.
PAPER, INK, OCEAN, FOAM = "#fffaf0", "#12383e", "#145d64", "#d7ebe5"
GOLD, CORAL = "#ffdc91", "#983f30"#Two extra colours from the logo and the error text, used for buttons.

#This loads the click sound with pygame (pip install pygame).
# Reference: Pygame (n.d.). pygame.mixer — Sound effects and audio playback. https://www.pygame.org/docs/ref/mixer.html
#If pygame isn't installed or the file is missing the program still runs, it just has no sound.
try:
    import pygame
    pygame.mixer.init()
    CLICK = next(pygame.mixer.Sound(str(p)) for p in (HERE / "Student-Manager-click.wav", HERE / "Student-Manager-click.mp3") if p.exists())
except Exception as error:
    CLICK = None
    print("Click sound unavailable:", error)


#This makes a window fade in smoothly (about 0.16 seconds). If the computer can't do transparency it just skips it.
# Reference: Python Software Foundation (n.d.). Tkinter — Universal widget methods (after). https://docs.python.org/3/library/tkinter.html
def fade_in(win, step=0):
    try:
        win.attributes("-alpha", min(1, step / 8))
    except tk.TclError:
        return
    if step < 8:
        win.after(20, fade_in, win, step + 1)


#This class stores everything about one student.
@dataclass
class Student:
    number: int#The 4 digit student number.
    name: str
    marks: tuple#The three coursework marks, each out of 20.
    exam: int#The exam mark out of 100.

    #The three coursework marks added together (out of 60).
    @property
    def coursework(self):
        return sum(self.marks)

    #Coursework + exam is out of 160 in total, so this turns it into a percentage.
    @property
    def percent(self):
        return (self.coursework + self.exam) * 100 / 160

    #It checks the limits from 70 downwards and picks the first one the student reaches (A, B, C, D or F).
    @property
    def grade(self):
        return next(g for limit, g in zip((70, 60, 50, 40, 0), "ABCDF") if self.percent >= limit)


#It reads a marks file (.txt or .json) and turns every record into a Student.
# Reference: Python Software Foundation (n.d.). pathlib — Reading and writing files. https://docs.python.org/3/library/pathlib.html
# Reference: Python Software Foundation (n.d.). csv — CSV file reading and writing. https://docs.python.org/3/library/csv.html
# Reference: Python Software Foundation (n.d.). json — JSON encoder and decoder. https://docs.python.org/3/library/json.html
#If anything in the file is wrong it raises a ValueError with a message the user can understand.
def read_class(path):
    text = path.read_text(encoding="utf-8-sig")#utf-8-sig gets rid of the hidden marker some editors put at the start.
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        if not isinstance(data, list):
            raise ValueError("Expected a JSON list of student records.")
        rows = [(s["number"], s["name"], *s["marks"], s["exam"]) for s in data]
        count = len(rows)
    else:
        lines = iter(text.strip().splitlines())
        count = int(next(lines, ""))#The first line of the txt file is how many students there should be.
        rows = csv.reader(lines, skipinitialspace=True)
    students = []
    seen = set()#Remembers the student numbers already used so duplicates get caught.
    for line, row in enumerate(rows, 2):#Starts at 2 because line 1 is the student count.
        try:
            number, name, *marks = row
            if any(type(v) not in (str, int) for v in [number, *marks]) or not isinstance(name, str):
                raise ValueError
            number = int(number)
            a, b, c, exam = map(int, marks)
            #The number must be 4 digits and not used before, the name can't be empty,
            #the coursework marks must be 0-20 and the exam must be 0-100.
            if not (1000 <= number <= 9999 and number not in seen and name.strip()
                    and min(a,b,c) >= 0 and max(a,b,c) <= 20 and 0 <= exam <= 100):
                raise ValueError
        except ValueError:
            raise ValueError(f"Check the student number, name and four marks on line {line}.") from None
        seen.add(number)
        students.append(Student(number, name.strip(), (a, b, c), exam))
    if count != len(students):
        raise ValueError("The first line must match the number of student records.")
    return students


#It saves text to a file safely. It writes to a temporary file first and then swaps it in,
# Reference: Python Software Foundation (n.d.). tempfile — Generate temporary files and directories. https://docs.python.org/3/library/tempfile.html
#so the real file can't end up half written if something goes wrong.
def write_text(path, content):
    data = content.encode("utf-8")
    if path.exists() and path.read_bytes() == data:
        return#Nothing has changed, so there is no need to save again.
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
    try:
        name.write_bytes(data)
        name.replace(path)
    finally:
        name.unlink(missing_ok=True)


#It keeps the JSON copy of the marks up to date (it sits next to the txt file).
# Reference: Python Software Foundation (n.d.). dataclasses — asdict(). https://docs.python.org/3/library/dataclasses.html
# Reference: Python Software Foundation (n.d.). json — json.dumps(). https://docs.python.org/3/library/json.html
def sync_json(students):
    write_text(MARKS.with_suffix(".json"), json.dumps([asdict(s) for s in students],
               ensure_ascii=False, indent=2) + "\n")


#This class builds the window and handles everything the user can do.
class MarkStudio:
    def __init__(self, root):
        self.root = root
        root.title("Heat Sheet · Student marks")
        root.geometry("860x620")
        root.minsize(640, 430)
        root.configure(bg=PAPER)

        #This sets the window icon (top-left of the title bar). True makes the pop-up windows use it too.
        try:
            self.icon = tk.PhotoImage(file=str(HERE / "Student_Manager.png"))#Stored on self so Python doesn't delete it.
            root.iconphoto(True, self.icon)
        except tk.TclError as error:
            print("Could not load Student_Manager.png:", error)

        #Every time a mouse button is pressed anywhere in the app, click() runs and plays the sound if it was a button.
        root.bind_all("<ButtonPress-1>", self.click)

        #All the colours and fonts are set up here, before the widgets are made.
        style = ttk.Style(root)
        style.theme_use("clam")

        #This makes a flat button style that gets lighter when the mouse is over it or it is pressed.
        def button_style(name, bg, fg, hover):
            style.configure(name, background=bg, foreground=fg, font=("Segoe UI", 10, "bold"), padding=(14, 7),
                            borderwidth=0, relief="flat", focuscolor=bg)
            style.map(name, background=[("disabled", "#d3ddd8"), ("pressed", hover), ("active", hover)],
                      foreground=[("disabled", "#8a9a95")])
        button_style("Heat.TButton", OCEAN, PAPER, "#1d7a82")#Main buttons.
        button_style("Gold.TButton", GOLD, INK, "#ffeab8")#Open file button (sits on the dark header).
        button_style("Soft.TButton", FOAM, INK, "#bfdcd3")#Reload and Cancel buttons.
        button_style("Danger.TButton", CORAL, PAPER, "#b5503f")#Delete button.

        #The Class / Highest / Lowest buttons. The selected one turns blue so you can see which view you're on.
        style.configure("Seg.Toolbutton", background=FOAM, foreground=INK, font=("Segoe UI", 10, "bold"),
                        padding=(18, 6), borderwidth=0, relief="flat", focuscolor=FOAM)
        style.map("Seg.Toolbutton", background=[("selected", OCEAN), ("active", "#bfdcd3")],
                  foreground=[("selected", PAPER)])

        #The table now has taller rows and blue headings so it's easier to read.
        style.configure("Heat.Treeview", font=("Segoe UI", 11), rowheight=34,
                        background=PAPER, fieldbackground=PAPER, foreground=INK, borderwidth=0)
        style.configure("Heat.Treeview.Heading", background=OCEAN, foreground=PAPER, relief="flat",
                        font=("Segoe UI", 10, "bold"), padding=(8, 8))
        style.map("Heat.Treeview.Heading", background=[("active", "#1d7a82")])
        style.map("Heat.Treeview", background=[("selected", OCEAN)], foreground=[("selected", PAPER)])
        style.configure("Vertical.TScrollbar", troughcolor=PAPER, background=FOAM, bordercolor=PAPER, arrowcolor=OCEAN)
        style.configure("TCombobox", padding=5, fieldbackground="white")

        #The blue bar at the top with the little wave logo, the title and the file buttons.
        mast = tk.Frame(root, bg=OCEAN, padx=24, pady=14)
        mast.pack(fill="x")
        wave = tk.Canvas(mast, width=44, height=36, bg=OCEAN, highlightthickness=0)
        wave.pack(side="left", padx=(0, 10))
        for y in (9, 17, 25):#Draws three wavy lines.
            wave.create_line(1,y+3, 10,y+3, 20,y-7, 28,y+4, 42,y+3,
                             smooth=True, fill="#ffdc91", width=2)
        titles = tk.Frame(mast, bg=OCEAN)#Holds the title with a small subtitle under it.
        titles.pack(side="left")
        tk.Label(titles, text="Heat Sheet", font=("Georgia", 25, "italic"),
                 bg=OCEAN, fg=PAPER).pack(anchor="w")
        tk.Label(titles, text="STUDENT MARKS MANAGER", font=("Segoe UI", 8, "bold"),
                 bg=OCEAN, fg=GOLD).pack(anchor="w")
        ttk.Button(mast, text="Open file…", style="Gold.TButton", cursor="hand2", command=self.open_file).pack(side="right")
        ttk.Button(mast, text="Reload", style="Soft.TButton", cursor="hand2",
                   command=lambda: self.open_file(self.source)).pack(side="right", padx=8)
        tk.Frame(root, bg=GOLD, height=3).pack(fill="x")#A thin gold line under the header.

        #The row under the header: Class / Highest / Lowest buttons and the drop-down to pick one student.
        bar = tk.Frame(root, bg=PAPER, padx=20, pady=14)
        bar.pack(fill="x")
        self.mode = tk.StringVar(value="Class")#Stores which view is selected.
        for mode in ("Class", "Highest", "Lowest"):
            ttk.Radiobutton(bar, text=mode, variable=self.mode, value=mode, style="Seg.Toolbutton",
                            cursor="hand2", command=self.render).pack(side="left", padx=(0, 2))
        self.picker = ttk.Combobox(bar, state="readonly", width=24, font=("Segoe UI", 10))
        self.picker.pack(side="right")
        self.picker.bind("<<ComboboxSelected>>", self.individual)

        #The table that shows the students. Clicking a heading sorts by that column.
# Reference: Python Software Foundation (n.d.). tkinter.ttk — Treeview widget. https://docs.python.org/3/library/tkinter.ttk.html
        sheet = tk.Frame(root, bg=PAPER)
        sheet.pack(fill="both", expand=True, padx=20)
        headings = ("Student", "Number", "Course /60", "Exam /100", "Overall", "Grade")
        self.table = ttk.Treeview(sheet, columns=headings, show="headings", selectmode="browse", style="Heat.Treeview")
        self.sort_column, self.descending = None, False#Which column is sorted and whether it's backwards.
        for col, width in zip(headings, (180, 74, 84, 84, 74, 56)):
            anchor = "w" if col == "Student" else "center"
            self.table.heading(col, text=col, anchor=anchor, command=lambda key=col: self.sort(key))
            self.table.column(col, width=width, minwidth=width//2, anchor=anchor,
                              stretch=col == "Student")#Only the name column stretches, so the table fills the window neatly.
        scroll = ttk.Scrollbar(sheet, command=self.table.yview)
        scroll.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(fill="both", expand=True)
        self.table.tag_configure("stripe", background="#eef3e9")#Every other row is a slightly different colour.
        self.table.bind("<<TreeviewSelect>>", self.details)

        #The strip under the table that shows the selected student's marks in full.
        self.detail = tk.Label(root, bg=FOAM, fg=INK, anchor="w", justify="left", padx=18, pady=10, font=("Segoe UI", 11))
        self.detail.pack(fill="x", padx=20, pady=(10, 0))
        #If the window is narrow the text wraps onto a second line instead of being cut off.
        self.detail.bind("<Configure>", lambda e: self.detail.config(wraplength=e.width - 36))

        #The Add / Update / Delete buttons. They start disabled until a file is loaded or a student is selected.
        actions = tk.Frame(root, bg=PAPER)
        actions.pack(fill="x", padx=20, pady=(10, 0))
        self.buttons = []
        for title, action, look in (("Add student", self.edit, "Heat.TButton"),
                                    ("Update selected", lambda: self.edit(self.selected()), "Heat.TButton"),
                                    ("Delete selected", self.delete, "Danger.TButton")):#Delete is red so it stands out.
            button = ttk.Button(actions, text=title, command=action, state="disabled", style=look, cursor="hand2")
            button.pack(side="left", padx=(0, 8))
            self.buttons.append(button)

        #The line at the bottom with the file name, number of students and the class average.
        self.summary = tk.Label(root, bg=PAPER, fg=OCEAN, anchor="w", padx=20, pady=12, font=("Segoe UI", 10, "bold"))
        self.summary.pack(fill="x")
        self.source = MARKS#The file that is currently open.
        self.students = []
        self.open_file(MARKS if MARKS.exists() else MARKS.with_suffix(".json"))
        fade_in(root)#The window fades in when the program starts.

    #It plays the click sound when a button is pressed (but not when the button is disabled).
    #play() carries on in the background, so it never slows the program down.
    def click(self, event):
        w = event.widget
        if CLICK and w.winfo_class() in ("TButton", "TRadiobutton") and not w.instate(["disabled"]):
            CLICK.play()

    #It loads a marks file. If no path is given it opens a file chooser so the user can pick one.
# Reference: Python Software Foundation (n.d.). tkinter.filedialog — File selection dialogs. https://docs.python.org/3/library/dialog.html
    def open_file(self, path=None):
        path = path or filedialog.askopenfilename(filetypes=[("Marks files", "*.txt *.json"), ("All files", "*")])
        if path:
            try:
                path = Path(path)
                students = read_class(path)
                if path.resolve() == MARKS:
                    sync_json(students)#Opening the main txt file also refreshes the json copy.
                self.source = path
                self.load(students, path.name)
            except (ValueError, OSError, csv.Error, TypeError, KeyError) as err:
                messagebox.showerror("Could not open class", f"{err}\n\nNo changes were made.", parent=self.root)

    #It stores the loaded students, updates the summary line and the drop-down, then shows the table.
    def load(self, students, source):
        self.students = students
        n = len(self.students)
        avg = f"{sum(s.percent for s in self.students)/n:.1f}%" if n else "—"
        self.summary.config(text=f"{source}   /   {n} students   /   Class average {avg}")
        self.picker["values"] = [f"{s.name} · {s.number}" for s in self.students]
        self.mode.set("Class")
        self.render()

    #It runs when a student is picked from the drop-down.
    def individual(self, event):
        self.mode.set("Individual")
        self.render()

    #It sorts the table by the clicked column. Clicking the same column again reverses the order.
# Reference: Python Software Foundation (n.d.). 
# Built-in functions — sorted(). https://docs.python.org/3/library/functions.html#sorted
    def sort(self, column):
        self.descending = self.sort_column == column and not self.descending
        self.sort_column = column
        for key in self.table["columns"]:
            arrow = (" ▼" if self.descending else " ▲") if key == column else ""
            self.table.heading(key, text=key + arrow)
        self.render()

    #It returns the Student that is selected in the table (or None if nothing is selected).
    def selected(self):
        ids = self.table.selection()
        return next((s for s in self.students if ids and str(s.number) == ids[0]), None)

    #It saves the list of students to the txt file (and the json copy). It returns True if it worked.
    def save(self, students):
        try:
            current = MARKS if MARKS.exists() else MARKS.with_suffix(".json")
            #Stops us overwriting the file if it was changed by something else since we loaded it.
            if read_class(current) != self.students:
                raise ValueError("The class file has changed. Reload before editing.")
            text = StringIO()
            writer = csv.writer(text, lineterminator="\n")
            writer.writerow([len(students)])
            writer.writerows((s.number, s.name, *s.marks, s.exam) for s in students)
            write_text(MARKS, text.getvalue())
        except (ValueError, KeyError, TypeError, csv.Error, OSError) as err:
            messagebox.showerror("Could not save", str(err), parent=self.root)
            return False
        self.source = MARKS
        self.load(students, MARKS.name)
        try:
            sync_json(students)
        except OSError as err:
            messagebox.showwarning("TXT saved", f"Reload to refresh the JSON copy.\n{err}", parent=self.root)
        return True

    #It opens the pop-up window used to add a student, or update one if a student is passed in.
# Reference: Python Software Foundation (n.d.). 
# Tkinter — Toplevel windows and grab_set(). https://docs.python.org/3/library/tkinter.html
    def edit(self, student=None):
        dialog = tk.Toplevel(self.root, bg=PAPER)
        title = "Update student" if student else "Add student"
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()#Stops the user clicking the main window until this one is closed.
        dialog.resizable(False, False)
        #The pop-up gets a blue header like the main window, and the form goes in a padded frame underneath.
        tk.Label(dialog, text=title, font=("Georgia", 16, "italic"), bg=OCEAN, fg=PAPER, pady=10).pack(fill="x")
        body = tk.Frame(dialog, bg=PAPER, padx=24, pady=16)
        body.pack()
        values = (student.number, student.name, *student.marks, student.exam) if student else ("",)*6
        entries = []
        for row, (label, value) in enumerate(zip(("Number (1000–9999)", "Name", "Course 1 /20",
                                                  "Course 2 /20", "Course 3 /20", "Exam /100"), values)):
            tk.Label(body, text=label, bg=PAPER, fg=INK, font=("Segoe UI", 10, "bold")).grid(row=row, column=0, sticky="w", padx=(0, 14))
            entry = ttk.Entry(body, width=26, font=("Segoe UI", 11))
            entry.grid(row=row, column=1, pady=4)
            entry.insert(0, value)
            entries.append(entry)
        error = tk.Label(body, bg=PAPER, fg=CORAL, wraplength=340, font=("Segoe UI", 9, "bold"))
        error.grid(row=6, columnspan=2, pady=(6, 0))

        #It checks what the user typed and saves the student if everything is valid.
        def submit(event=None):
            code, name, *scores = [entry.get().strip() for entry in entries]
            try:
                number = int(code)
                a, b, c, exam = map(int, scores)
            except ValueError:
                error.config(text="The student number and all four marks must be whole numbers.")
                return
            #Each mistake now gets its own message so the user knows exactly what to fix (the rules are the same as before).
            problem = ("Please enter the student's name." if not name
                       else "The student number must be between 1000 and 9999." if not 1000 <= number <= 9999
                       else "Each course mark must be between 0 and 20." if min(a,b,c) < 0 or max(a,b,c) > 20
                       else "The exam mark must be between 0 and 100." if not 0 <= exam <= 100
                       else "This student number is already in use." if any(s.number == number and s is not student for s in self.students)
                       else None)
            if problem:
                error.config(text=problem)
                return
            record = Student(number, name, (a,b,c), exam)
            #When updating, the old record is swapped for the new one. When adding, it goes on the end.
            rows = [record if s is student else s for s in self.students] if student else [*self.students, record]
            if self.save(rows):
                self.table.selection_set(str(number))
                self.table.see(str(number))
                dialog.destroy()
        ttk.Button(body, text="Save", style="Heat.TButton", cursor="hand2", command=submit).grid(row=7, column=1, sticky="e", pady=(10, 0))
        ttk.Button(body, text="Cancel", style="Soft.TButton", cursor="hand2", command=dialog.destroy).grid(row=7, column=0, sticky="w", pady=(10, 0))
        dialog.bind("<Return>", submit)#Enter saves and Escape cancels.
        dialog.bind("<Escape>", lambda _: dialog.destroy())
        entries[0].focus_set()
        #This puts the pop-up in the middle of the main window.
        dialog.update_idletasks()
        dialog.geometry(f"+{self.root.winfo_x() + (self.root.winfo_width() - dialog.winfo_width()) // 2}"
                        f"+{self.root.winfo_y() + (self.root.winfo_height() - dialog.winfo_height()) // 2}")
        fade_in(dialog)

    #It asks for confirmation and then deletes the selected student.
    def delete(self):
        student = self.selected()
        if student and messagebox.askyesno("Delete record", f"Delete {student.name} (#{student.number})?\n\nThis removes the student from the class file and cannot be undone.",
                                           icon="warning", parent=self.root):
            self.save([s for s in self.students if s is not student])

    #It fills the table with the right students for the current view (Class, Highest, Lowest or one student).
    def render(self):
        self.table.delete(*self.table.get_children())
        rows = self.students
        mode = self.mode.get()
        if mode == "Individual":
            rows = [rows[self.picker.current()]]
        else:
            self.picker.set("Choose a student…")
            if rows and mode in ("Highest", "Lowest"):
                extreme = max if mode == "Highest" else min
                score = extreme(s.percent for s in rows)
                rows = [s for s in rows if s.percent == score]#More than one student can share the same score.
        if self.sort_column:
            #Matches each column heading to the Student property it should be sorted by.
            attr = dict(zip(self.table["columns"], ("name", "number", "coursework", "exam", "percent", "grade")))
            rows = sorted(rows, key=lambda s: s.name.casefold() if self.sort_column == "Student"
                          else getattr(s, attr[self.sort_column]), reverse=self.descending)
        for i, s in enumerate(rows):
            self.table.insert("", "end", iid=str(s.number), tags=("stripe",) if i % 2 else (),
                              values=(s.name, s.number, s.coursework, s.exam, f"{s.percent:.1f}%", s.grade))
        if rows:
            self.table.selection_set(str(rows[0].number))
        self.details()

    #It updates the detail strip and switches the Add/Update/Delete buttons on or off.
    def details(self, event=None):
        selected = self.table.selection()
        #Only the main marks file can be edited, not other files opened with "Open file".
        editable = self.source.resolve() in (MARKS, MARKS.with_suffix(".json"))
        for i, button in enumerate(self.buttons):
            #The first button (Add) only needs an editable file. The others also need a selected student.
            button.configure(state="normal" if editable and (not i or selected) else "disabled")
        if selected:
            s = next(s for s in self.students if str(s.number) == selected[0])
            marks = "  +  ".join(map(str, s.marks))
            text = f"{s.name}    ·    Coursework: {marks} = {s.coursework}/60    ·    Exam: {s.exam}/100"
        else:
            text = "No records in this class."
        self.detail.configure(text=text)


if __name__ == "__main__":
    window = tk.Tk()
    MarkStudio(window)
    window.mainloop()