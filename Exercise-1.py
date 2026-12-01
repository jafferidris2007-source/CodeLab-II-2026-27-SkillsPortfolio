
import os, sys
import tkinter as tk
import random
from PIL import Image, ImageTk, ImageFont, ImageDraw #Pillow (pip install pillow) lets the background pictures resize smoothly.
import pygame #music and sound effects.

os.chdir(os.path.dirname(os.path.abspath(__file__))) #makes the pictures, sounds and fonts load from this script's folder.
# Reference: Python Software Foundation (n.d.). os.path — Common pathname manipulations.
# https://docs.python.org/3/library/os.path.html

# All the Variables used to keep track of the quiz.
difficulty = "" #This variable will store the player's chosen difficulty.
num1 = 0 
num2 = 0 #These two variables will store the two numbers used in each maths question.
operation = "" #This variable will store either "+" or "-".
correct_answer = 0 #This variable will store the correct answer.
attempts = 0 #This variable will keep track of how many times the player has attempted the current question.
score = 0 #This variable will store the player's total points throughout the game.
question_number = 0 #This variable will track which question the player is currently in.
question_finished = False
page = 1 #This variable stores which of the six pages is showing.

#Colours and font.
INK, RED, SEA, GREEN, SAND = "#183c46", "#ab3f2e", "#096879", "#1b7f4b", "#ecd199"
DESIGN_W, DESIGN_H = 1920, 1080 #The size the background pictures were drawn at. Every box below uses this size.

BACKGROUNDS = {1: "Math-Quiz_first-page.png", 2: "Math-Quiz_second-page.png", 3: "Math-Quiz_third-page.png",
               4: "Math-Quiz_fourth-page.png", 5: "Math-Quiz_fifth-page.png", 6: "Math-Quiz_fifth-page.png"}

#Creates the main application window.
# Reference: Python Software Foundation (n.d.). tkinter — Python interface to Tcl/Tk.
# https://docs.python.org/3/library/tkinter.html
root = tk.Tk()#Creates the window.
root.title("Math Challenge")#Used to display Math challenge at the top of the window.
root.geometry("960x540")#Creates the window with how many pixels.
root.minsize(480, 270)
root.configure(bg=SAND)

#Window icon. thumbnail() shrinks the picture to a suitable icon size; icon_photo must stay stored so it isn't deleted.
# Reference: Pillow (n.d.). Image Module — Opening, Converting and Resizing Images.
# https://pillow.readthedocs.io/en/stable/reference/Image.html
# Reference: Pillow (n.d.). ImageTk Module — Creating Tkinter PhotoImage Objects.
# https://pillow.readthedocs.io/en/stable/reference/ImageTk.html
try:
    icon = Image.open("Easyboard-removebg-preview.png").convert("RGBA")
    icon.thumbnail((64, 64))
    icon_photo = ImageTk.PhotoImage(icon)
    root.iconphoto(True, icon_photo)
except Exception as error:
    print("Could not load the window icon:", error)

#Loads a font file so Tkinter can use it. Windows registers it for this program only.
# Reference: Pillow (n.d.). ImageFont Module — Loading TrueType Fonts.
# https://pillow.readthedocs.io/en/stable/reference/ImageFont.html
def loadFont(path):
    path = os.path.abspath(path)
    try:
        family = ImageFont.truetype(path, 12).getname()[0] #Reads the real font name from the file.
        if sys.platform.startswith("win"):
            import ctypes
            ctypes.windll.gdi32.AddFontResourceExW(path, 0x10, 0)
        else:
            import importlib
            Font = importlib.import_module("tkextrafont").Font
            Font(file=path, family=family)
        return family
    except Exception as error:
        print("Could not load", path, ":", error)
        return "Arial"

FONT = loadFont("Matcha_World.ttf") #Used for all the text (chunky and rounded, so it suits the beach pictures and the numbers are easy to read).
BUTTON_FONT = loadFont("Starborn.ttf") #Used for all the buttons.

#Sounds. Music loops forever with play(-1); the two sound effects are played when needed.
# Reference: Pygame (n.d.). pygame.mixer — Sound Effects and Audio Playback.
# https://www.pygame.org/docs/ref/mixer.html
# Reference: Pygame (n.d.). pygame.mixer.music — Music Playback and Looping.
# https://www.pygame.org/docs/ref/music.html
pygame.mixer.init()
pygame.mixer.music.load("Fortnite_Coral_Chorus.mp3")
pygame.mixer.music.play(-1)
pop_sound = pygame.mixer.Sound("bubble-pop.mp3")
hover_sound = pygame.mixer.Sound("button-hover-sound.mp3")

#One canvas fills the window. The background picture and the progress bar are drawn on it.
screen = tk.Canvas(root, bg=SAND, highlightthickness=0)
screen.pack(fill="both", expand=True)
bg_item = screen.create_image(0, 0, anchor="nw")

widgets = [] #Every label,entry and button is stored here so it can be repositioned when the window is resized.
loaded = {}
shown = None #The background picture currently on screen (used for the page-change fade).
fade_job = None #The running page-change fade (None when there isn't one).
bar_shown = bar_target = 0 #the progress bar's current (animated) fill.
glide_job = None
ENTRY_BOX = (800, 515, 1120, 610)

#Registers a widget with the pages it appears on, its box in picture coordinates and its text size.
def addWidget(widget, pages, box, size, bold=True):
    widgets.append((widget, pages, box, size, bold))
    return widget

#Creates a button that blends into the picture.
#On hover the button's text changes to hover_color and returns to its normal colour when the mouse leaves.
def makeButton(text, command, color="white", hover_color="#FAF7C2"):
    button = tk.Button(screen, text=text, command=lambda: (pop_sound.play(), command()), compound="center", fg=color,
                       activeforeground=hover_color, bd=0, highlightthickness=0, relief="flat", cursor="hand2")
    button.normal_color = color #Remembered so layout() can reset the colour if a page change happens while hovering.
    button.bind("<Enter>", lambda event: (hover_sound.play(), button.config(fg=hover_color))) #Sound plays once each time the mouse moves onto the button.
    button.bind("<Leave>", lambda event: button.config(fg=color))
    return button


#All the TKinter Label's, that are uesd to display text inside a window.
#The titles are already in the background pictures, so there is no title label any more.

#To display "Question 3 of 10". It sits on the teal pill drawn in decorate().
progress_label = addWidget(tk.Label(screen, compound="center", bd=0, fg="white"), (5, 6), (470, 150, 930, 235), 40)

#To display the instructions and feedback.
question_label = addWidget(tk.Label(screen, text="", compound="center", bd=0, fg=SEA), (5, 6),
                           {5: (490, 625, 1430, 720), 6: (490, 350, 1430, 440)}, {5: 36, 6: 60}, False)

#To Display the current maths question. On page 6 it shows the final score.
problem_label = addWidget(tk.Label(screen, text="", compound="center", bd=0, fg=INK), (5, 6),
                          {5: (490, 350, 1430, 500), 6: (490, 450, 1430, 630)}, {5: 100, 6: 76})

#To display the player's current score. It sits on the coral pill drawn in decorate().
score_label = addWidget(tk.Label(screen, text="Score: 0", compound="center", bd=0, fg="white"), (5, 6), (990, 150, 1450, 235), 40)

#It creates an input box so the player's can answer.
answer_entry = addWidget(tk.Entry(screen, justify="center", bg="white", fg=INK, relief="flat",
                                  highlightthickness=3, highlightcolor=SEA, highlightbackground="#eaa96b"),
                         (5,), ENTRY_BOX, 56, False)

#Volume control (top-right of every page): one slider that sets the music AND the button sounds.
volume_panel = tk.Frame(screen, bg="#fff3cb", highlightthickness=4, highlightbackground="#eaa96b")
volume_panel.pack_propagate(False)
volume_label = tk.Label(volume_panel, text="", bg="#fff3cb", fg=INK)
volume_label.pack(fill="x", pady=(4, 0))

def setVolume(value):
    volume = float(value) / 100
    volume_label.config(text="Volume: " + str(int(float(value))) + "%")
    pygame.mixer.music.set_volume(volume) #Changes the music instantly.
    pop_sound.set_volume(volume) #and both button sounds.
    hover_sound.set_volume(volume)

volume_scale = tk.Scale(volume_panel, from_=0, to=100, orient="horizontal", showvalue=False, command=setVolume,
                        bd=0, highlightthickness=0, relief="flat", sliderrelief="flat", troughcolor="#37aaa9",
                        bg="#ef5350", activebackground="#ff7b6e", cursor="hand2")
volume_scale.pack(fill="x", padx=12, pady=(2, 8))
volume_scale.bind("<ButtonRelease-1>", lambda event: pop_sound.play()) #Lets the player hear the new sound-effect level.
volume_scale.set(60)


#All the Tkinter Functions

#Shows feedback in the feedback label; green for good news, red for bad news.
def feedback(text, color=RED):
    question_label.config(text=text, fg=color)

#Paints the beach-style panels onto the page 5/6 picture (before it is resized), so the labels and
#buttons that are cut out of this picture blend in perfectly at every window size.
# Reference: Pillow (n.d.). ImageDraw Module — Drawing Shapes and Text on Images.
# https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html
def decorate(image, number):
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((490, 348, 1450, 748), 60, fill="#d9a85f") #Shadow of the question card.
    d.rounded_rectangle((480, 335, 1440, 735), 60, fill="#fffaf0", outline="#eaa96b", width=6) #The question card.
    for x1, x2, color in ((470, 930, SEA), (990, 1450, "#e05a47")): #The "Question" pill and the "Score" pill.
        d.rounded_rectangle((x1 + 6, 156, x2 + 6, 241), 42, fill="#d9a85f")
        d.rounded_rectangle((x1, 150, x2, 235), 42, fill=color, outline="white", width=5)
    if number == 5: #The Quit button's pill (page 5 only, so page 6 doesn't show an empty pill).
        d.rounded_rectangle((476, 791, 696, 871), 40, fill="#d9a85f")
        d.rounded_rectangle((470, 785, 690, 865), 40, fill=SEA, outline="white", width=5)
    return image

#Gets a page's background picture at its original size (page 5 and 6 get their panels added once).
def getSource(number):
    if number not in loaded: #Stored per page, because page 5 and 6 now have slightly different decorations.
        image = Image.open(BACKGROUNDS[number]).convert("RGB").resize((DESIGN_W, DESIGN_H))
        loaded[number] = decorate(image, number) if number in (5, 6) else image
    return loaded[number]

#Draws the progress bar at its current animated fill.
def drawBar():
    screen.delete("bar")
    if page not in (5, 6) or fade_job:
        return
    x1, x2, y, thick = 500, 1420, 290, 30
    X, Y = lambda v: left + v * scale, top + y * scale
    screen.create_line(X(x1), Y, X(x2), Y, width=thick * scale, capstyle="round", fill="#e3bd7c", tags="bar")
    if bar_shown > 0.01:
        end = x1 + (x2 - x1) * bar_shown / 10
        screen.create_line(X(x1), Y, X(end), Y, width=thick * scale, capstyle="round", fill="#37aaa9", tags="bar")
        r = thick * 0.75 * scale
        screen.create_oval(X(end) - r, Y - r, X(end) + r, Y + r, fill="#ef5350", outline="white", width=3, tags="bar")

#Makes the progress bar glide smoothly towards its target instead of jumping.
def glide():
    global bar_shown, glide_job
    if glide_job:
        root.after_cancel(glide_job)
        glide_job = None
    drawBar()
    if abs(bar_target - bar_shown) > 0.01:
        bar_shown += (bar_target - bar_shown) * 0.2
        glide_job = root.after(16, glide)
    else:
        bar_shown = bar_target

#Updates the progress bar. It only counts questions that are FINISHED if its correct, or when both attempts are used.
def updateProgress():
    global bar_shown, bar_target
    if page not in (5, 6):
        bar_shown = bar_target = 0 #The bar starts empty again for the next game.
        screen.delete("bar")
        return
    bar_target = max(0, question_number - (0 if question_finished else 1))
    progress_label.config(text="Quiz complete!" if page == 6 else "Question " + str(question_number) + " of 10")
    glide()

#A quick left-right shake of the answer box when the answer is wrong.
def shake(step=0):
    x = round(left + ENTRY_BOX[0] * scale)
    if step < 8:
        answer_entry.place_configure(x=x + round((-1) ** step * 14 * scale * (1 - step / 8)))
        root.after(35, shake, step + 1)
    else:
        answer_entry.place_configure(x=x)

#Resizes the background and repositions every widget for the current page and window size.
# Reference: Python Software Foundation (n.d.). Tkinter — Events and Widget Geometry Management.
# https://docs.python.org/3/library/tkinter.html
def layout():
    global scale, left, top, bg_photo, shown, fade_job
    w, h = screen.winfo_width(), screen.winfo_height()
    if w < 100 or h < 100:
        return
    if fade_job: #A resize during a page fade simply finishes the fade.
        root.after_cancel(fade_job)
        fade_job = None
    scale = min(w / DESIGN_W, h / DESIGN_H)
    left, top = (w - DESIGN_W * scale) / 2, (h - DESIGN_H * scale) / 2
    source = getSource(page)
    shown = source.resize((round(DESIGN_W * scale), round(DESIGN_H * scale)), Image.LANCZOS)
    bg_photo = ImageTk.PhotoImage(shown)
    screen.itemconfig(bg_item, image=bg_photo)
    screen.coords(bg_item, left, top)
    for widget, pages, box, size, bold in widgets:
        if page not in pages:
            widget.place_forget()
            continue
        x1, y1, x2, y2 = box[page] if isinstance(box, dict) else box
        size = size[page] if isinstance(size, dict) else size
        bw, bh = round((x2 - x1) * scale), round((y2 - y1) * scale)
        widget.config(font=(BUTTON_FONT if isinstance(widget, tk.Button) else FONT, -max(8, round(size * scale)), "normal"))
        if isinstance(widget, tk.Button):
            widget.config(fg=widget.normal_color)
        if not isinstance(widget, tk.Entry):
            face = source.crop((x1, y1, x2, y2)).resize((bw, bh), Image.LANCZOS)
            widget.image = ImageTk.PhotoImage(face)
            widget.config(image=widget.image, wraplength=bw - 10)
        widget.place(x=round(left + x1 * scale), y=round(top + y1 * scale), width=bw, height=bh)
    #The volume panel stays in the top-right corner and scales with the window.
    volume_panel.place(x=round(left + 1540 * scale), y=round(top + 20 * scale), width=round(360 * scale), height=round(110 * scale))
    volume_label.config(font=(FONT, -max(8, round(34 * scale))))
    volume_scale.config(width=max(8, round(28 * scale)), sliderlength=max(14, round(44 * scale)))
    updateProgress()
    if page == 5:
        answer_entry.focus_set()

resize_job = None
def onResize(event):
    global resize_job
    if resize_job:
        root.after_cancel(resize_job)
    resize_job = root.after(40, layout)

#Cross-fades from the page on screen to the new page. The widgets are hidden during the fade
#and appear when it finishes.
def fadeTo(number):
    global page, fade_job, bg_photo
    if fade_job:
        root.after_cancel(fade_job)
    old = shown
    page = number
    new = getSource(number).resize(old.size, Image.LANCZOS)
    screen.delete("bar")
    for widget, *rest in widgets:
        widget.place_forget()

    def step(i=1):
        global fade_job, bg_photo
        if i > 12:
            fade_job = None
            layout()
            return
        t = i / 12
        bg_photo = ImageTk.PhotoImage(Image.blend(old, new, t * t * (3 - 2 * t))) #Smooth start and end.
        screen.itemconfig(bg_item, image=bg_photo)
        fade_job = root.after(20, step, i + 1)
    step()

#Switches to page 1-6 with a fade, except for the very first page.
def showPage(number):
    global page
    if shown is not None and number != page:
        fadeTo(number)
    else:
        page = number
        layout()
    if page == 5:
        answer_entry.focus_set()

#It displays the difficulty selection menu (page 2).
def displayMenu():
    showPage(2)

#Functions for selecting the easy difficulty for the math question.
def choose_easy():
    global difficulty #It allows the function to change the variable created outside it.
    difficulty = "Easy" #It stores the difficulty selected by the player, which is easy in this case.
    showPage(3) #Goes to the rules page.

#Functions for selecting the moderate difficulty for the math question.
def choose_medium():
    global difficulty
    difficulty = "Moderate"
    showPage(3)

#Functions for selecting the advanced difficulty for the math question.
def choose_hard():
    global difficulty
    difficulty = "Advanced"
    showPage(3)

#Page 3 -> page 4 (ready screen) -> page 5 (the quiz) after 2.5 seconds.
def paddleOut():
    showPage(4)
    root.after(2500, startQuiz)

def startQuiz():
    showPage(5)
    displayProblem()

#It generates random numbers depending on the selected difficulty.
# Reference: Python Software Foundation (n.d.). random — Generate pseudo-random numbers.
# https://docs.python.org/3/library/random.html
def randomInt():
    if difficulty == "Easy":
        return random.randint(1, 9) #It generates a random number between 1 and 9, same for the other two.
    elif difficulty == "Moderate":
        return random.randint(10, 99)#Oh and return sends that number back to wherever the function was called.
    elif difficulty == "Advanced":
        return random.randint(1000, 9999)

#It generates and display a new maths question.
def displayProblem():
    global num1, num2, attempts, question_number, question_finished

    num1 = randomInt() #It generates the first number.
    num2 = randomInt() #It generates the second number.

    #It reset the attempts and clear's the previous answer
    attempts = 0
    answer_entry.delete(0, tk.END)

    #Makes the player move to the next question
    question_number += 1

    #It allow the player to answer the new question
    question_finished = False

    #It choose's an operation and calculate the correct answer as well
    decideOperation()
    calculateAnswer()

    #It show's the main question on the window
    problem_label.config(text=f"{num1} {operation} {num2} = ?")
    feedback("Type your answer below!", SEA)
    answer_entry.focus_set()
    updateProgress()

#It randomly choose addition or subtraction
def decideOperation():
    global operation

    operation = random.choice(["+","-"]) #IT stores the randomly selected symbol.

    return operation #It sends the symbol back.

#It calculates the correct answer to the question
def calculateAnswer():
    global correct_answer

    #It tells us that if the operation is +, Python adds the two numbers, and then stores it correct answer.
    if operation == "+":
        correct_answer = num1 + num2

    #It tells us that if the operation is -, Python subtracts the two numbers, and then stores it correct answer.
    elif operation == "-":
        correct_answer = num1 - num2

    return correct_answer

#It checks whether the player's answer is correct or not
def isCorrect():
    global attempts, score, question_finished

    #It prevents repeated submissions so the player cannot earn extra points.
    if attempts >= 2:
        return

    if question_finished:
        return

    #It gets the answer entered by the player's
    user_answer = answer_entry.get()

    #It check's if the answer box is not empty
    if user_answer == "":
        feedback("Please enter an answer!")
        return #stops the function if no answer was entered.

    #It make's sure the answer is a valid number.
    try:
        user_answer = int(user_answer)
    except ValueError:
        feedback("Please enter a valid number!")
        return

    #It compare's the players answer with the correct answer, to see if it correct
    if user_answer == correct_answer:
        question_finished = True
        updateProgress() #The bar only moves once the question is finished.

        #It award's the player 10 points for the first attempt, if the answer is correct
        if attempts == 0:
            score += 10
            feedback("Correct! well done! You earned 10 points!", GREEN)
            score_label.config(text ="Score: " + str(score))
            root.after(1000, nextQuestion)

        #IT award's the player 5 points for the second attempt..
        else:
            score += 5
            feedback("Correct! You earned 5 points!", GREEN)
            score_label.config(text="Score: " + str(score))
            root.after(1000, nextQuestion)

    else:
        #It increase's the number of attempts after a wrong answer
        attempts += 1
        shake() #Shakes the answer box.

        if attempts < 2:
            feedback("Incorrect! Try again. One attempt left!")
            answer_entry.select_range(0, tk.END)

        else:
            #Finish the question when both attempts are used.
            question_finished = True
            updateProgress()
            feedback("No more attempts! The answer was " + str(correct_answer))
            root.after(1000, nextQuestion)

#It move's to the next question or finish the quiz.
def nextQuestion():
    if page != 5: #does nothing if the player pressed Quit during the 1-second pause.
        return
    if question_number < 10:
        displayProblem()

    else:
        displayResults()

#It give's the player a grade based on their final score.
def calculateGrade():
    if score >= 80:
        return "A"
    elif score >= 70:
        return "B"
    elif score >= 60:
        return "C"
    elif score >= 50:
        return "D"
    else:
        return "F"

#It displays the final score and grade (page 6).
def displayResults():
    grade = calculateGrade()#It calls your grade function and stores the result.

    feedback("Quiz completed!", SEA)
    problem_label.config(text="Final Score: " + str(score) + "/100")
    score_label.config(text="Grade: " + grade)#It displays the player's grade
    showPage(6)

#It resets all the quiz variables so the player can play again.
def playAgain():
    global difficulty, score, question_number, attempts, question_finished

    difficulty = ""
    score = 0
    question_number = 0
    attempts = 0
    question_finished = False

    #It resets the labels and answer box.
    problem_label.config(text="")
    score_label.config(text="Score: 0")
    answer_entry.delete(0, tk.END)
    displayMenu()#Back to the difficulty page (page 2).


#All the TKinter buttons. In Tkinter, we use tk.Button() to create a button.

#Page 1 - Start, over the red button shape.
start_button = addWidget(makeButton("Start", displayMenu), (1,), (728, 764, 1198, 885), 46)

#Page 2 - one button over each surfboard.
button_Easy = addWidget(makeButton("Easy", choose_easy, "#E8FFE8"), (2,), (440, 418, 845, 548), 40)
button_Medium = addWidget(makeButton("Moderate", choose_medium, "#ffffe1"), (2,), (432, 584, 852, 718), 40)
button_Hard = addWidget(makeButton("Advanced", choose_hard, "#fbeeee"), (2,), (428, 768, 858, 903), 40)

#Page 3 - Paddle Out, over the red button shape.
paddle_button = addWidget(makeButton("Paddle Out", paddleOut), (3,), (709, 832, 1180, 952), 46)

#Page 5 - the button used to submit an answer by the player
submit_button = addWidget(makeButton("Check Answer", isCorrect), (5,), (728, 765, 1198, 885), 46)

#Page 6 - the button that allows the player to replay the quiz.
replay_button = addWidget(makeButton("Play Again", playAgain), (6,), (728, 765, 1198, 885), 46)

#Page 5 - the Quit button. It resets the quiz and goes back to the difficulty page (playAgain does exactly that); it does NOT close the program.
quit_button = addWidget(makeButton("Quit", playAgain), (5,), (470, 785, 690, 865), 36)

#Pressing Enter also checks the answer (only on page 5).
root.bind("<Return>", lambda event: isCorrect() if page == 5 else None)
screen.bind("<Configure>", onResize)

showPage(1)

#root.mainloop() starts the window and keeps it running, thats why it's at the end of the whole code.
# Reference: Python Software Foundation (n.d.). Tkinter — Mainloop and Event Handling.
# https://docs.python.org/3/library/tkinter.html
root.mainloop()
