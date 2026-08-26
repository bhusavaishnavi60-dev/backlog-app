import os
from werkzeug.utils import secure_filename
from flask import send_from_directory
from flask import Flask,request,render_template,redirect,session
import sqlite3
from datetime import datetime
from chatbotllm import ask_llm
from flask import flash


app = Flask(__name__)
app.secret_key="secret123"
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


def get_db():
    conn=sqlite3.connect("database.db")
    conn.row_factory=sqlite3.Row
    return conn

# ---------- CREATE TABLES ----------

def create_tables():
    db=get_db()

    db.execute("CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,mobile TEXT UNIQUE,password TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS marks(id INTEGER PRIMARY KEY AUTOINCREMENT,student_id INTEGER,subject TEXT,marks INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS guidance(id INTEGER PRIMARY KEY AUTOINCREMENT,student_id INTEGER,message TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY AUTOINCREMENT,student_id INTEGER,message TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS poll(id INTEGER PRIMARY KEY AUTOINCREMENT,answer TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS student_logins(id INTEGER PRIMARY KEY AUTOINCREMENT,student_id INTEGER,login_time TEXT)")
    db.execute('''CREATE TABLE IF NOT EXISTS issues(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            issue_type TEXT,
            description TEXT,
            file_name TEXT,
            status TEXT DEFAULT 'Pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )''')

    db.commit()

create_tables()

# ---------- LOCAL CHATBOT ----------

def local_chatbot(question):

    q=question.lower()

    if "backlog" in q:
        return "To clear backlog: study previous papers and attend teacher guidance."

    elif "study plan" in q:
        return "Study 2 hours daily, revise notes, and practice problems."

    elif "exam" in q:
        return "Start early preparation and practice previous question papers."

    elif "marks" in q:
        return "Focus on weak subjects and revise important topics."
    
    elif "guidance" in q:
        return "Attend teacher guidance sessions and ask for help when needed."
    
    elif "attendance" in q:
        return "Maintain regular attendance to avoid backlog and stay updated."
    
    elif "resources" in q:
        return "Use textbooks, online tutorials, and study groups for better understanding."
    
    elif "time management" in q:
        return "Create a study schedule, prioritize tasks, and avoid procrastination."
    
    elif "motivation" in q:
        return "Set clear goals, reward yourself for achievements, and stay positive."
    
    elif "stress" in q:
        return "Take breaks, practice relaxation techniques, and maintain a healthy lifestyle."
    
    elif "peer support" in q:
        return "Join study groups, discuss with classmates, and share resources for better learning."
    
    elif "career guidance" in q:
        return "Explore different career options, seek advice from teachers, and focus on skill development."
    
    else:
        return "Ask about backlog, study plan, exams or marks."

# ---------- HOME ----------

@app.route("/")
def home():
    return render_template("login.html")

# ---------- REGISTER ----------

@app.route("/register",methods=["GET","POST"])
def register():

    if request.method=="POST":

        name=request.form["name"]
        mobile=request.form["mobile"]
        password=request.form["password"]

        db=get_db()

    try:
        db.execute("INSERT INTO students(name,mobile,password) VALUES(?,?,?)",(name,mobile,password))
        db.commit()

        return redirect("/")
    except:
        "Mobile number already registered. Please use a different number."

    return render_template("register.html")

# ---------- STUDENT LOGIN ----------

@app.route("/login",methods=["POST"])
def login():

    mobile=request.form["mobile"]
    password=request.form["password"]

    db=get_db()

    student=db.execute("SELECT * FROM students WHERE mobile=? AND password=?",(mobile,password)).fetchone()

    if student:

        session["student_id"]=student["id"]
        session["student_name"]=student["name"]

        db.execute("INSERT INTO student_logins(student_id,login_time) VALUES(?,?)",(student["id"],datetime.now()))
        db.commit()

        return redirect("/student_dashboard")

    return "Invalid Mobile or Password"

# ---------- STUDENT DASHBOARD ----------

@app.route("/student_dashboard")
def student_dashboard():

    db=get_db()

    sid=session["student_id"]

    marks=db.execute("SELECT * FROM marks WHERE student_id=?",(sid,)).fetchall()

    guidance=db.execute("SELECT * FROM guidance WHERE student_id=?",(sid,)).fetchall()

    backlog=0
    total=0
    count=0

    for m in marks:

        total+=m["marks"]
        count+=1

        if m["marks"]<40:
            backlog+=1

    if count>0:
        cgpa=round((total/count)/10,2)
    else:
        cgpa=0

    if backlog>0:
        cgpa_display="Not available" 
    else:
        cgpa_display=cgpa 

    answer=session.pop("chat_answer",None) 


    return render_template("student_dashboard.html",name=session["student_name"],marks=marks,guidance=guidance,backlog=backlog,cgpa=cgpa_display,answer=answer)

# ---------- CHATBOT ----------

@app.route("/chatbot", methods=["POST"])
def chatbot():

    question = request.form["question"]
    print("Question:", question)

    answer = ""

    try:
        answer = ask_llm(question)
    except Exception as e:
        print("LLM Error:", e)
        answer = local_chatbot(question)

    print("CHATBOT ANSWER:", answer)

    session["chat_answer"] = answer

    return redirect("/student_dashboard")
# ---------- FEEDBACK ----------

@app.route("/feedback",methods=["POST"])
def feedback():

    msg=request.form["feedback"]
    sid=session["student_id"]

    db=get_db()

    db.execute("INSERT INTO feedback(student_id,message) VALUES(?,?)",(sid,msg))
    db.commit()

    return redirect("/student_dashboard")

# ---------- POLL ----------

@app.route("/poll",methods=["POST"])
def poll():

    ans=request.form["poll"]

    db=get_db()

    db.execute("INSERT INTO poll(answer) VALUES(?)",(ans,))
    db.commit()

    return redirect("/student_dashboard")

# ✅ function first
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png','jpg','jpeg','pdf'}

@app.route("/submit_issue", methods=["POST"])
def submit_issue():

    student_id = session["student_id"]
    description = request.form["description"]
    issues_selected = request.form.getlist("issue")

    file = request.files.get("file")
    file_name = ""

    if file and file.filename != "" and allowed_file(file.filename):

        filename = secure_filename(file.filename)  # 🔐 safe name
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

        file.save(file_path)
        file_name = filename

    db = get_db()

    for issue in issues_selected:
        db.execute(
            "INSERT INTO issues (student_id, issue_type, description, file_name) VALUES (?, ?, ?, ?)",
            (student_id, issue, description, file_name)
        )

    db.commit()

    flash("Issue submitted successfully!")

    return redirect("/student_dashboard")
# ---------- TEACHER LOGIN ----------

@app.route("/teacher_login")
def teacher_login():
    return render_template("teacher_login.html")

@app.route("/teacher_login_action",methods=["POST"])
def teacher_login_action():

    username=request.form["username"]
    password=request.form["password"]

    if username=="teacher" and password=="123":
        session["teacher"]=True
        return redirect("/teacher_dashboard")

    return "Invalid Teacher Login"

# ---------- TEACHER DASHBOARD ----------

@app.route("/teacher_dashboard")
def teacher_dashboard():

    db=get_db()

    students=db.execute("SELECT * FROM students").fetchall()
    

    student_data=[]
    for s in students:
        marks=db.execute("SELECT * FROM marks WHERE student_id=?",(s["id"],)).fetchall()
        backlog=0
        for m in marks:
            if m["marks"]<40:
                backlog+=1
        feedback=db.execute("SELECT message FROM feedback WHERE student_id=?",(s["id"],)).fetchall()
        student_data.append({
            "id": s["id"],
            "name": s["name"],
            "mobile": s["mobile"],
            "marks": marks,
            "backlog": backlog,
            "feedback": feedback
        })

    return render_template("teacher_dashboard.html",students=student_data)

# ---------- ADD MARKS ----------

@app.route("/add_marks",methods=["POST"])
def add_marks():

    sid=request.form["student_id"]
    subject=request.form["subject"]
    marks=request.form["marks"]

    db=get_db()

    existing=db.execute("SELECT * FROM marks WHERE student_id=? AND subject=?",(sid,subject)).fetchone()
    if existing:
        db.execute("UPDATE marks SET marks=? WHERE student_id=? AND subject=?",(marks,sid,subject))
    else:
        db.execute("INSERT INTO marks(student_id,subject,marks) VALUES(?,?,?)",(sid,subject,marks))

    db.commit()

    return redirect("/teacher_dashboard")

@app.route("/bulk_guidance", methods=["POST"])
def bulk_guidance():

    msg = request.form["message"]
    type_ = request.form["type"]

    db = get_db()

    # 🔥 Select students based on option
    if type_ == "all":
        students = db.execute("SELECT id FROM students").fetchall()

    elif type_ == "backlog":
        students = db.execute("""
            SELECT DISTINCT students.id 
            FROM students
            JOIN marks ON students.id = marks.student_id
            WHERE marks < 40
        """).fetchall()

    # 🔥 Insert guidance for each student
    for s in students:
        db.execute(
            "INSERT INTO guidance(student_id, message) VALUES (?, ?)",
            (s["id"], msg)
        )

    db.commit()

    return redirect("/teacher_dashboard")

# ---------- SEND GUIDANCE ----------

@app.route("/send_guidance",methods=["POST"])
def send_guidance():

    sid=request.form["student_id"]
    msg=request.form["message"]

    db=get_db()

    db.execute("INSERT INTO guidance(student_id,message) VALUES(?,?)",(sid,msg))
    db.commit()

    return redirect("/teacher_dashboard")

# ---------- ADMIN LOGIN ----------

@app.route("/admin_login")
def admin_login():
    return render_template("admin_login.html")

@app.route("/admin_login_action",methods=["POST"])
def admin_login_action():

    username=request.form["username"]
    password=request.form["password"]

    if username=="admin" and password=="admin123":
        session["admin"]=True
        return redirect("/admin")

    return "Invalid admin Login"


# ---------- ADMIN DASHBOARD ----------

@app.route("/admin")
def admin():

    db=get_db()

    students=db.execute("SELECT * FROM students").fetchall()

    feedback=db.execute("SELECT * FROM feedback").fetchall()

    poll=db.execute("SELECT * FROM poll").fetchall()

    issues = db.execute('''
        SELECT issues.*, students.name 
        FROM issues 
        JOIN students ON issues.student_id = students.id
        ORDER BY created_at DESC
    ''').fetchall()


    total_students=len(students)

    logged=db.execute("SELECT COUNT(DISTINCT student_id) FROM student_logins").fetchone()[0]

    return render_template("admin_dashboard.html",students=students,total_students=total_students,logged_students=logged,feedback=feedback,poll=poll,issues=issues)

# ---------- FILE VIEW ROUTE ----------
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


# ---------- LOGOUT ----------

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/") 

if __name__=="__main__":
    app.run(debug=True)