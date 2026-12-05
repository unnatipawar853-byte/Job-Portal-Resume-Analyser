from flask import Flask, render_template, request, redirect, session
import sqlite3
import re
from pypdf import PdfReader
from docx import Document

app = Flask(__name__)
app.secret_key = "jobportal_secret_key"


# ================= DATABASE =================

def create_database():

    conn = sqlite3.connect("jobportal.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            resume_name TEXT,
            score INTEGER,
            skills TEXT,
            job_match TEXT,
            match_percentage INTEGER,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            job_name TEXT,
            name TEXT,
            email TEXT,
            phone TEXT
        )
    """)

    conn.commit()
    conn.close()


# ================= HOME =================

@app.route("/")
def home():
    return render_template("index.html")


# ================= REGISTER =================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        confirm_password = request.form.get("confirm_password")

        if password != confirm_password:
            return "Passwords do not match!"

        conn = sqlite3.connect("jobportal.db")
        cursor = conn.cursor()

        try:

            cursor.execute("""
                INSERT INTO users (name, email, password)
                VALUES (?, ?, ?)
            """, (name, email, password))

            conn.commit()
            conn.close()

            return redirect("/login")

        except sqlite3.IntegrityError:

            conn.close()
            return "Email already registered!"


    return render_template("register.html")


# ================= LOGIN =================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("jobportal.db")
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, name, email
            FROM users
            WHERE email = ? AND password = ?
        """, (email, password))

        user = cursor.fetchone()

        conn.close()

        if user:

            session["user_id"] = user[0]
            session["user_name"] = user[1]
            session["user_email"] = user[2]

            return redirect("/dashboard")

        return "Invalid email or password!"

    return render_template("login.html")


# ================= DASHBOARD =================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("jobportal.db")
    cursor = conn.cursor()

    # Latest Resume Analysis
    cursor.execute("""
        SELECT score, skills, job_match, match_percentage
        FROM analyses
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 1
    """, (session["user_id"],))

    analysis = cursor.fetchone()


    # Applications Count
    cursor.execute("""
        SELECT COUNT(*)
        FROM applications
        WHERE user_id = ?
    """, (session["user_id"],))

    applications_count = cursor.fetchone()[0]


    conn.close()

    if analysis:

        score = analysis[0]
        skills = analysis[1].split(",") if analysis[1] else []
        job_match = analysis[2]
        match_percentage = analysis[3]

    else:

        score = 0
        skills = []
        job_match = "No Resume Analyzed"
        match_percentage = 0

    return render_template(
        "dashboard.html",
        name=session["user_name"],
        score=score,
        skills_count=len(skills),
        job_match=job_match,
        match_percentage=match_percentage,
        applications_count=applications_count
    )


# ================= PROFILE =================

@app.route("/profile")
def profile():

    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("jobportal.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT name, email
        FROM users
        WHERE id = ?
    """, (session["user_id"],))

    user = cursor.fetchone()

    conn.close()

    if user:

        return render_template(
            "profile.html",
            name=user[0],
            email=user[1]
        )

    return redirect("/login")


# ================= JOBS =================

@app.route("/jobs")
def jobs():
    return render_template("jobs.html")


# ================= JOB DETAILS =================

@app.route("/job/<job_name>")
def job_details(job_name):

    jobs_data = {

        "Python Developer": {
            "company": "Tech Solutions",
            "location": "Pune, Maharashtra",
            "salary": "₹3 - ₹6 LPA",
            "skills": "Python, Flask, SQL, Git",
            "description":
                "Develop and maintain Python based web applications."
        },

        "Web Developer": {
            "company": "Digital Works",
            "location": "Mumbai, Maharashtra",
            "salary": "₹3 - ₹7 LPA",
            "skills": "HTML, CSS, JavaScript, React",
            "description":
                "Create responsive and user-friendly websites."
        },

        "Data Analyst": {
            "company": "DataTech",
            "location": "Pune, Maharashtra",
            "salary": "₹4 - ₹8 LPA",
            "skills": "Python, SQL, Excel, Power BI",
            "description":
                "Analyze data and create useful business reports."
        },

        "Java Developer": {
            "company": "Software Hub",
            "location": "Nashik, Maharashtra",
            "salary": "₹3 - ₹6 LPA",
            "skills": "Java, MySQL, SQL, Git",
            "description":
                "Build and maintain Java based software applications."
        },

        "PHP Developer": {
            "company": "WebTech",
            "location": "Mumbai, Maharashtra",
            "salary": "₹2.5 - ₹5 LPA",
            "skills": "PHP, HTML, CSS, MySQL",
            "description":
                "Develop dynamic websites and web applications."
        },

        "Machine Learning Intern": {
            "company": "AI Labs",
            "location": "Pune, Maharashtra",
            "salary": "₹15k - ₹30k / month",
            "skills": "Python, Machine Learning, Data Analysis",
            "description":
                "Work on machine learning projects and data analysis tasks."
        }
    }

    if job_name not in jobs_data:
        return "Job not found!"

    return render_template(
        "job_details.html",
        job_name=job_name,
        job=jobs_data[job_name]
    )


# ================= APPLY JOB =================

@app.route("/apply/<job_name>", methods=["GET", "POST"])
def apply(job_name):

    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]

        conn = sqlite3.connect("jobportal.db")
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO applications
            (user_id, job_name, name, email, phone)
            VALUES (?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            job_name,
            name,
            email,
            phone
        ))

        conn.commit()
        conn.close()

        return render_template(
            "application_success.html",
            job_name=job_name
        )

    return render_template(
        "apply.html",
        job_name=job_name,
        name=session.get("user_name", ""),
        email=session.get("user_email", "")
    )


# ================= MY APPLICATIONS =================

@app.route("/applications")
def applications():

    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("jobportal.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT job_name, name, email, phone, id
        FROM applications
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],))

    application_list = cursor.fetchall()

    conn.close()

    return render_template(
        "applications.html",
        applications=application_list
    )


# ================= RESUME TEXT EXTRACTION =================

def extract_text(file):

    filename = file.filename.lower()

    if filename.endswith(".pdf"):

        reader = PdfReader(file)
        text = ""

        for page in reader.pages:

            page_text = page.extract_text()

            if page_text:
                text += page_text + "\n"

        return text


    elif filename.endswith(".docx"):

        document = Document(file)
        text = ""

        for paragraph in document.paragraphs:
            text += paragraph.text + "\n"

        return text


    elif filename.endswith(".txt"):

        return file.read().decode(
            "utf-8",
            errors="ignore"
        )

    return ""


# ================= SKILL DETECTION =================

def contains_skill(text, skill):

    text = text.lower()
    skill = skill.lower()

    if skill == "c":

        return bool(
            re.search(
                r"\b(c programming|c language|c developer)\b",
                text
            )
        )

    if skill == "c++":
        return "c++" in text

    if skill == "node.js":

        return bool(
            re.search(
                r"\bnode\.js\b",
                text
            )
        )

    return bool(
        re.search(
            r"(?<![a-z0-9])"
            + re.escape(skill)
            + r"(?![a-z0-9])",
            text
        )
    )


# ================= RESUME ANALYZER =================

@app.route("/analyzer", methods=["GET", "POST"])
def analyzer():

    if request.method == "POST":

        resume = request.files.get("resume")

        if not resume or not resume.filename:
            return "Please select a resume."

        filename = resume.filename.lower()

        if not (
            filename.endswith(".pdf")
            or filename.endswith(".docx")
            or filename.endswith(".txt")
        ):
            return "Only PDF, DOCX and TXT files are supported."

        try:

            text = extract_text(resume)

            if not text.strip():
                return "Resume text could not be read."

            text_lower = text.lower()


            # ================= SKILLS =================

            all_skills = [
                "python",
                "java",
                "c++",
                "c",
                "html",
                "css",
                "javascript",
                "sql",
                "mysql",
                "flask",
                "django",
                "react",
                "php",
                "excel",
                "mongodb",
                "git",
                "github",
                "machine learning",
                "data analysis",
                "communication",
                "power bi",
                "bootstrap",
                "node.js"
            ]

            found_skills = []

            for skill in all_skills:

                if contains_skill(text_lower, skill):
                    found_skills.append(skill)


            # ================= JOB PROFILES =================

            job_profiles = {

                "Python Developer": [
                    "python",
                    "flask",
                    "django",
                    "sql",
                    "git"
                ],

                "Web Developer": [
                    "html",
                    "css",
                    "javascript",
                    "bootstrap",
                    "react"
                ],

                "Data Analyst": [
                    "python",
                    "sql",
                    "excel",
                    "data analysis",
                    "power bi"
                ],

                "Java Developer": [
                    "java",
                    "sql",
                    "mysql",
                    "git"
                ],

                "PHP Developer": [
                    "php",
                    "html",
                    "css",
                    "mysql"
                ],

                "Machine Learning Intern": [
                    "python",
                    "machine learning",
                    "data analysis"
                ]
            }


            # ================= JOB MATCHING =================

            job_results = []

            for job, required_skills in job_profiles.items():

                matched = []

                for skill in required_skills:

                    if contains_skill(text_lower, skill):
                        matched.append(skill)

                percentage = int(
                    (
                        len(matched)
                        / len(required_skills)
                    ) * 100
                )

                job_results.append(
                    (
                        job,
                        matched,
                        percentage
                    )
                )

            job_results.sort(
                key=lambda x: x[2],
                reverse=True
            )

            best_job = job_results[0]


            # ================= SCORE =================

            # Skills - 40 Marks
            skill_score = min(
                len(found_skills) * 4,
                40
            )

            # Education - 15 Marks
            education_keywords = [
                "education",
                "bsc",
                "bca",
                "b.tech",
                "btech",
                "b.e",
                "degree",
                "bachelor",
                "master",
                "mca",
                "m.sc",
                "msc"
            ]

            education_score = 15 if any(
                word in text_lower
                for word in education_keywords
            ) else 0

            # Projects - 20 Marks
            project_keywords = [
                "project",
                "projects",
                "developed",
                "developing",
                "created",
                "built",
                "implemented"
            ]

            project_tech_keywords = [
                "python",
                "flask",
                "django",
                "html",
                "css",
                "javascript",
                "sql",
                "mysql",
                "java",
                "react",
                "mongodb",
                "php"
            ]

            project_score = 0

            if any(word in text_lower for word in project_keywords):
                project_score += 10

            if any(word in text_lower for word in project_tech_keywords):
                project_score += 10

            project_score = min(project_score, 20)

            # Experience - 15 Marks
            experience_keywords = [
                "experience",
                "work experience",
                "internship",
                "intern",
                "fresher",
                "worked",
                "responsibilities",
                "job"
            ]

            experience_score = 0

            if any(word in text_lower for word in experience_keywords):
                experience_score += 10

            if "internship" in text_lower or "intern" in text_lower:
                experience_score += 5

            experience_score = min(experience_score, 15)

            # Resume Quality / Extra Sections - 10 Marks
            quality_keywords = [
                "summary",
                "objective",
                "certification",
                "certifications",
                "achievement",
                "achievements",
                "skills",
                "languages",
                "hobbies",
                "declaration",
                "strengths"
            ]

            quality_count = sum(
                1 for word in quality_keywords
                if word in text_lower
            )

            quality_score = min(quality_count * 2, 10)

            # Final score out of 100
            total_score = min(
                skill_score
                + education_score
                + project_score
                + experience_score
                + quality_score,
                100
            )


            # ================= MISSING SKILLS =================

            missing_skills = []

            for skill in job_profiles[best_job[0]]:

                if not contains_skill(text_lower, skill):
                    missing_skills.append(skill)


            # ================= SAVE ANALYSIS =================

            if "user_id" in session:

                conn = sqlite3.connect("jobportal.db")
                cursor = conn.cursor()

                cursor.execute("""
                    INSERT INTO analyses
                    (
                        user_id,
                        resume_name,
                        score,
                        skills,
                        job_match,
                        match_percentage
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    session["user_id"],
                    resume.filename,
                    total_score,
                    ",".join(found_skills),
                    best_job[0],
                    best_job[2]
                ))

                conn.commit()
                conn.close()


            # ================= RESULT HTML =================

            skill_html = ""

            for skill in found_skills:

                skill_html += f"""
                <span class="skill">
                    {skill}
                </span>
                """


            missing_html = ""

            for skill in missing_skills:

                missing_html += f"""
                <span class="missing">
                    {skill}
                </span>
                """


            jobs_html = ""

            for job, matched, percentage in job_results:

                matched_text = ", ".join(matched)

                jobs_html += f"""
                <div class="job-card">

                    <h3>{job}</h3>

                    <div class="match">
                        {percentage}% Match
                    </div>

                    <p>
                        <b>Matched Skills:</b>
                        {matched_text if matched_text else "None"}
                    </p>

                    <a
                        href="/job/{job}"
                        class="job-btn"
                    >
                        View Job
                    </a>

                </div>
                """


            return f"""
<!DOCTYPE html>

<html>

<head>

<title>Resume Analysis Result</title>

<style>

body {{
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f7f4ff;
}}

nav {{
    height: 70px;
    background: #211044;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 8%;
}}

.logo {{
    color: white;
    font-size: 28px;
    font-weight: bold;
}}

nav a {{
    color: white;
    text-decoration: none;
    margin-left: 22px;
}}

.container {{
    max-width: 950px;
    margin: 40px auto;
    padding: 20px;
}}

.box {{
    background: white;
    padding: 35px;
    border-radius: 20px;
    box-shadow: 0 8px 25px rgba(70,35,130,0.15);
}}

h1 {{
    text-align: center;
    color: #211044;
}}

h2 {{
    color: #211044;
    margin-top: 35px;
}}

.score {{
    text-align: center;
    font-size: 60px;
    font-weight: bold;
    color: #7041d9;
    margin: 25px;
}}

.skill,
.missing {{
    display: inline-block;
    padding: 9px 15px;
    margin: 5px;
    border-radius: 20px;
    font-weight: bold;
}}

.skill {{
    background: #eee5ff;
    color: #7041d9;
}}

.missing {{
    background: #f1f1f1;
    color: #555;
}}

.progress {{
    background: #eee;
    height: 12px;
    border-radius: 10px;
    margin: 8px 0 20px;
}}

.bar {{
    background: #7041d9;
    height: 12px;
    border-radius: 10px;
}}

.job-card {{
    background: #faf8ff;
    border: 1px solid #eee5ff;
    padding: 20px;
    margin: 12px 0;
    border-radius: 12px;
}}

.job-card h3 {{
    color: #7041d9;
}}

.match {{
    display: inline-block;
    background: #7041d9;
    color: white;
    padding: 7px 12px;
    border-radius: 20px;
    font-weight: bold;
}}

.job-btn {{
    display: inline-block;
    margin-top: 10px;
    background: #211044;
    color: white;
    text-decoration: none;
    padding: 9px 16px;
    border-radius: 7px;
}}

.btn {{
    display: inline-block;
    margin-top: 25px;
    margin-right: 10px;
    padding: 13px 25px;
    background: #7041d9;
    color: white;
    text-decoration: none;
    border-radius: 9px;
    font-weight: bold;
}}

.center {{
    text-align: center;
}}

</style>

</head>

<body>

<nav>

<div class="logo">
JobPortal
</div>

<div>

<a href="/">Home</a>
<a href="/dashboard">Dashboard</a>
<a href="/profile">Profile</a>
<a href="/jobs">Jobs</a>
<a href="/applications">Applications</a>

</div>

</nav>

<div class="container">

<div class="box">

<h1>
📄 Resume Analysis Result
</h1>

<div class="score">
{total_score}/100
</div>

<h2>
🛠️ Detected Skills
</h2>

<div>
{skill_html if skill_html else "No skills detected"}
</div>

<h2>
📊 Score Breakdown
</h2>

<p>
Skills — {skill_score}/40
</p>

<div class="progress">
<div
class="bar"
style="width:{skill_score * 2.5}%">
</div>
</div>

<p>
Education — {education_score}/15
</p>

<div class="progress">
<div
class="bar"
style="width:{education_score * (100 / 15)}%">
</div>
</div>

<p>
Projects — {project_score}/20
</p>

<div class="progress">
<div
class="bar"
style="width:{project_score * 5}%">
</div>
</div>

<p>
Experience — {experience_score}/15
</p>

<div class="progress">
<div
class="bar"
style="width:{experience_score * (100 / 15)}%">
</div>
</div>

<p>
Resume Quality — {quality_score}/10
</p>

<div class="progress">
<div
class="bar"
style="width:{quality_score * 10}%">
</div>
</div>

<h2>
🎯 Best Job Match
</h2>

<div class="job-card">

<h3>
{best_job[0]}
</h3>

<div class="match">
{best_job[2]}% Match
</div>

<p>
<b>Matched Skills:</b>
{
", ".join(best_job[1])
if best_job[1]
else "None"
}
</p>

<a
href="/job/{best_job[0]}"
class="job-btn"
>
View Job Details
</a>

</div>

<h2>
💼 All Job Matches
</h2>

{jobs_html}

<h2>
📚 Skills You Can Add
</h2>

<div>

{
missing_html
if missing_html
else "No missing skills"
}

</div>

<div class="center">

<a
href="/analyzer"
class="btn"
>
Analyze Another Resume
</a>

<a
href="/dashboard"
class="btn"
>
Dashboard
</a>

<a
href="/applications"
class="btn"
>
My Applications
</a>

</div>

</div>

</div>

</body>

</html>
"""


        except Exception as e:

            return f"Error analyzing resume: {e}"


    return render_template("analyzer.html")


# ================= LOGOUT =================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")


# ================= START APP =================

if __name__ == "__main__":

    create_database()

    app.run(debug=True)