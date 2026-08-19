from flask import Flask, request, redirect, url_for, session, render_template_string
import pandas as pd
import os
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


# ============================================================
# FLASK CONFIGURATION
# ============================================================

app = Flask(__name__)

app.secret_key = "academic-performance-secret-key"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_DIR = os.path.join(BASE_DIR, "..", "data")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
CHART_DIR = os.path.join(BASE_DIR, "static", "charts")

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(CHART_DIR, exist_ok=True)

DATA_FILE = os.path.join(UPLOAD_DIR, "current_data.csv")


# ============================================================
# DEMO LOGIN ACCOUNTS
# ============================================================

USERS = {
    "teacher": {
        "password": "teacher123",
        "role": "teacher"
    },

    "hod": {
        "password": "hod123",
        "role": "hod"
    },

    "principal": {
        "password": "principal123",
        "role": "principal"
    },

    "student": {
        "password": "student123",
        "role": "student"
    }
}


# ============================================================
# BASIC HTML DESIGN
# ============================================================

STYLE = """
<style>

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f4f7fb;
    color: #222;
}

.header {
    background: linear-gradient(135deg, #0866d5, #1645a3);
    color: white;
    padding: 25px 40px;
}

.header h1 {
    margin: 0;
    font-size: 28px;
}

.header p {
    margin: 7px 0 0;
    opacity: 0.9;
}

.container {
    width: 92%;
    max-width: 1200px;
    margin: 30px auto;
}

.card {
    background: white;
    padding: 25px;
    border-radius: 12px;
    margin-bottom: 25px;
    box-shadow: 0 3px 12px rgba(0,0,0,0.08);
}

.card h2 {
    margin-top: 0;
}

input[type="text"],
input[type="password"],
input[type="file"],
select {
    padding: 12px;
    border: 1px solid #ccc;
    border-radius: 7px;
    width: 100%;
    margin: 7px 0 15px;
}

button {
    background: #0866d5;
    color: white;
    border: none;
    padding: 12px 20px;
    border-radius: 7px;
    cursor: pointer;
    font-weight: bold;
}

button:hover {
    background: #064ea5;
}

.btn-green {
    background: #198754;
}

.btn-red {
    background: #dc3545;
}

.stats {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 18px;
    margin-bottom: 25px;
}

.stat {
    background: white;
    padding: 22px;
    border-radius: 12px;
    box-shadow: 0 3px 12px rgba(0,0,0,0.08);
}

.stat h3 {
    margin: 0;
    color: #666;
    font-size: 15px;
}

.stat p {
    margin: 10px 0 0;
    font-size: 27px;
    font-weight: bold;
    color: #0866d5;
}

.charts {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
}

.chart {
    width: 100%;
    border-radius: 10px;
}

table {
    width: 100%;
    border-collapse: collapse;
}

th, td {
    padding: 12px;
    border-bottom: 1px solid #ddd;
    text-align: left;
}

th {
    background: #eef4ff;
}

.alert {
    padding: 15px;
    border-radius: 8px;
    margin-bottom: 20px;
    background: #ffe5e5;
    color: #a00000;
}

.success {
    background: #e4f8eb;
    color: #146c35;
}

.nav {
    margin-top: 15px;
}

.nav a {
    color: white;
    margin-right: 20px;
    text-decoration: none;
}

.login-box {
    width: 400px;
    max-width: 90%;
    margin: 80px auto;
}

.center {
    text-align: center;
}

.student-result {
    background: #f1f7ff;
    border-left: 5px solid #0866d5;
    padding: 20px;
    border-radius: 8px;
}

.footer {
    text-align: center;
    padding: 30px;
    color: #777;
}

@media(max-width: 800px) {
    .stats {
        grid-template-columns: 1fr 1fr;
    }

    .charts {
        grid-template-columns: 1fr;
    }
}

</style>
"""


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def load_data():
    """
    Load the currently uploaded student data.
    """

    if not os.path.exists(DATA_FILE):
        return None

    try:
        df = pd.read_csv(DATA_FILE)
        return df
    except Exception:
        return None


def find_student_id_column(df):
    """
    Find the Student ID column even if the CSV uses
    slightly different naming.
    """

    possible = [
        "Student ID",
        "Student_ID",
        "StudentID",
        "student_id",
        "studentid",
        "ID",
        "Id"
    ]

    for column in df.columns:
        if str(column).strip() in possible:
            return column

    # fallback: look for columns containing student + id
    for column in df.columns:
        name = str(column).lower().replace(" ", "").replace("_", "")

        if "student" in name and "id" in name:
            return column

    return None


def find_column(df, names):
    """
    Find optional columns such as Department, Class, etc.
    """

    for column in df.columns:

        clean = str(column).lower().replace(" ", "").replace("_", "")

        for name in names:

            target = name.lower().replace(" ", "").replace("_", "")

            if clean == target:
                return column

    return None


def get_subject_columns(df):
    """
    Automatically detect subject columns.

    Example:

    Student ID | Math | Reading | Writing

    Subjects:
    Math
    Reading
    Writing
    """

    excluded = {
        "student id",
        "student_id",
        "studentid",
        "id",
        "name",
        "student name",
        "department",
        "dept",
        "class",
        "section",
        "semester",
        "year",
        "attendance",
        "attendance_percent",
        "attendance_percentage"
    }

    subjects = []

    for column in df.columns:

        clean = str(column).strip().lower()

        if clean in excluded:
            continue

        # Only use columns that contain numeric marks
        numeric_values = pd.to_numeric(df[column], errors="coerce")

        if numeric_values.notna().sum() > 0:

            subjects.append(column)

    return subjects


def prepare_data(df):

    df = df.copy()

    student_id_column = find_student_id_column(df)

    if student_id_column is None:
        raise ValueError(
            "Student ID column was not found. "
            "Use a column such as 'Student ID'."
        )

    subjects = get_subject_columns(df)

    if not subjects:
        raise ValueError("No subject/marks columns were found.")

    for subject in subjects:
        df[subject] = pd.to_numeric(
            df[subject],
            errors="coerce"
        )

    df["Overall Average"] = df[subjects].mean(
        axis=1,
        skipna=True
    )

    df["Result"] = df["Overall Average"].apply(
        lambda x: "Pass" if x >= 50 else "Fail"
    )

    return df, student_id_column, subjects


def create_charts(df, subjects):

    # Delete old charts
    for filename in os.listdir(CHART_DIR):

        path = os.path.join(CHART_DIR, filename)

        if os.path.isfile(path):
            try:
                os.remove(path)
            except:
                pass

    # ========================================================
    # BAR CHART
    # ========================================================

    averages = []

    for subject in subjects:

        average = pd.to_numeric(
            df[subject],
            errors="coerce"
        ).mean()

        averages.append(average)

    plt.figure(figsize=(8, 5))

    plt.bar(
        [str(x) for x in subjects],
        averages
    )

    plt.title("Subject-wise Average Performance")
    plt.xlabel("Subjects")
    plt.ylabel("Average Marks")

    plt.xticks(rotation=30)

    plt.tight_layout()

    bar_path = os.path.join(
        CHART_DIR,
        "subject_average.png"
    )

    plt.savefig(bar_path)

    plt.close()

    # ========================================================
    # PIE CHART
    # ========================================================

    pass_count = (df["Result"] == "Pass").sum()
    fail_count = (df["Result"] == "Fail").sum()

    plt.figure(figsize=(6, 6))

    values = [pass_count, fail_count]
    labels = ["Pass", "Fail"]

    if sum(values) > 0:

        plt.pie(
            values,
            labels=labels,
            autopct="%1.1f%%"
        )

    plt.title("Performance Distribution")

    plt.tight_layout()

    pie_path = os.path.join(
        CHART_DIR,
        "performance_distribution.png"
    )

    plt.savefig(pie_path)

    plt.close()

    return (
        "/static/charts/subject_average.png",
        "/static/charts/performance_distribution.png"
    )


def get_statistics(df, subjects):

    total_students = len(df)

    class_average = df["Overall Average"].mean()

    pass_percentage = (
        (df["Result"] == "Pass").sum()
        / total_students
        * 100
        if total_students > 0
        else 0
    )

    if total_students > 0:

        top_index = df["Overall Average"].idxmax()

        top_student = df.loc[top_index]

        top_id = str(
            top_student.iloc[
                df.columns.get_loc(
                    find_student_id_column(df)
                )
            ]
        )

        top_average = float(
            top_student["Overall Average"]
        )

    else:

        top_id = "-"
        top_average = 0

    return {
        "total": total_students,
        "average": class_average,
        "pass_percentage": pass_percentage,
        "top_id": top_id,
        "top_average": top_average
    }


# ============================================================
# PAGE HEADER
# ============================================================

def page_header(title, subtitle="Academic Performance Analytics System"):

    return f"""
    <div class="header">

        <h1>{title}</h1>

        <p>{subtitle}</p>

        <div class="nav">
            <a href="/">Home</a>
            <a href="/teacher">Teacher</a>
            <a href="/hod">HOD</a>
            <a href="/principal">Principal</a>
            <a href="/student">Student</a>
            <a href="/logout">Logout</a>
        </div>

    </div>
    """


# ============================================================
# LOGIN PAGE
# ============================================================

@app.route("/", methods=["GET", "POST"])
def login():

    error = ""

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if username in USERS:

            if USERS[username]["password"] == password:

                session["username"] = username
                session["role"] = USERS[username]["role"]

                role = USERS[username]["role"]

                if role == "teacher":
                    return redirect(url_for("teacher"))

                elif role == "hod":
                    return redirect(url_for("hod"))

                elif role == "principal":
                    return redirect(url_for("principal"))

                else:
                    return redirect(url_for("student"))

        error = "Invalid username or password."

    return render_template_string(
        STYLE
        + """
        <div class="login-box">

            <div class="card">

                <div class="center">

                    <h1>Academic Performance Analytics</h1>

                    <p>Login to continue</p>

                </div>

                {% if error %}
                    <div class="alert">
                        {{ error }}
                    </div>
                {% endif %}

                <form method="POST">

                    <label>Username</label>

                    <input
                        type="text"
                        name="username"
                        placeholder="Enter username"
                        required
                    >

                    <label>Password</label>

                    <input
                        type="password"
                        name="password"
                        placeholder="Enter password"
                        required
                    >

                    <button type="submit">
                        Login
                    </button>

                </form>

                <hr>

                <p><b>Demo accounts</b></p>

                <p>Teacher: teacher / teacher123</p>
                <p>HOD: hod / hod123</p>
                <p>Principal: principal / principal123</p>
                <p>Student: student / student123</p>

            </div>

        </div>

        <div class="footer">
            Academic Performance Analytics System
        </div>
        """,
        error=error
    )


# ============================================================
# TEACHER DASHBOARD
# ============================================================

@app.route("/teacher", methods=["GET", "POST"])
def teacher():

    message = ""
    error = ""

    df = load_data()

    if request.method == "POST":

        uploaded_file = request.files.get("file")

        if uploaded_file is None or uploaded_file.filename == "":
            error = "Please select a CSV or Excel file."

        else:

            filename = uploaded_file.filename.lower()

            try:

                # ------------------------------------------------
                # READ FILE
                # ------------------------------------------------

                if filename.endswith(".csv"):

                    df = pd.read_csv(uploaded_file)

                elif filename.endswith(".xlsx") or filename.endswith(".xls"):

                    df = pd.read_excel(uploaded_file)

                else:

                    raise ValueError(
                        "Only CSV and Excel files are supported."
                    )

                # ------------------------------------------------
                # PREPARE DATA
                # ------------------------------------------------

                df, student_id_column, subjects = prepare_data(df)

                # ------------------------------------------------
                # SAVE DATA
                # ------------------------------------------------

                df.to_csv(
                    DATA_FILE,
                    index=False
                )

                # ------------------------------------------------
                # CREATE CHARTS
                # ------------------------------------------------

                create_charts(
                    df,
                    subjects
                )

                message = (
                    f"Successfully uploaded and analysed "
                    f"{len(df)} students."
                )

            except Exception as e:

                error = (
                    "Error while analysing file: "
                    + str(e)
                )

    # ========================================================
    # NO DATA YET
    # ========================================================

    if df is None:

        return render_template_string(
            STYLE
            + page_header("Teacher Dashboard")
            + """
            <div class="container">

                {% if error %}
                <div class="alert">
                    {{ error }}
                </div>
                {% endif %}

                {% if message %}
                <div class="alert success">
                    {{ message }}
                </div>
                {% endif %}

                <div class="card">

                    <h2>Upload Class Performance Data</h2>

                    <p>
                        Upload the complete class marks file
                        in CSV or Excel format.
                    </p>

                    <form
                        method="POST"
                        enctype="multipart/form-data"
                    >

                        <input
                            type="file"
                            name="file"
                            accept=".csv,.xlsx,.xls"
                            required
                        >

                        <button type="submit">
                            Upload & Analyse
                        </button>

                    </form>

                </div>

                <div class="card">

                    <h2>Search Individual Student</h2>

                    <form action="/student-search" method="GET">

                        <input
                            type="text"
                            name="student_id"
                            placeholder="Enter Student ID"
                            required
                        >

                        <button type="submit">
                            Search Student
                        </button>

                    </form>

                </div>

            </div>

            <div class="footer">
                Academic Performance Analytics System
            </div>
            """,
            error=error,
            message=message
        )

    # ========================================================
    # PREPARE DATA FOR DISPLAY
    # ========================================================

    try:

        df, student_id_column, subjects = prepare_data(df)

        charts = create_charts(
            df,
            subjects
        )

        stats = get_statistics(
            df,
            subjects
        )

    except Exception as e:

        return render_template_string(
            STYLE
            + page_header("Teacher Dashboard")
            + """
            <div class="container">

                <div class="alert">
                    {{ error }}
                </div>

            </div>
            """,
            error=str(e)
        )

    # Subject table
    subject_rows = ""

    for subject in subjects:

        avg = df[subject].mean()

        subject_rows += f"""
        <tr>
            <td>{subject}</td>
            <td>{avg:.2f}</td>
        </tr>
        """

    return render_template_string(
        STYLE
        + page_header("Teacher Dashboard")
        + """
        <div class="container">

            {% if error %}
            <div class="alert">
                {{ error }}
            </div>
            {% endif %}

            {% if message %}
            <div class="alert success">
                {{ message }}
            </div>
            {% endif %}

            <div class="card">

                <h2>Upload Class Performance Data</h2>

                <form
                    method="POST"
                    enctype="multipart/form-data"
                >

                    <input
                        type="file"
                        name="file"
                        accept=".csv,.xlsx,.xls"
                        required
                    >

                    <button type="submit">
                        Upload & Analyse
                    </button>

                </form>

            </div>


            <div class="stats">

                <div class="stat">
                    <h3>Total Students</h3>
                    <p>{{ stats.total }}</p>
                </div>

                <div class="stat">
                    <h3>Class Average</h3>
                    <p>{{ "%.2f"|format(stats.average) }}</p>
                </div>

                <div class="stat">
                    <h3>Pass Percentage</h3>
                    <p>{{ "%.2f"|format(stats.pass_percentage) }}%</p>
                </div>

                <div class="stat">
                    <h3>Top Performer</h3>
                    <p>{{ stats.top_id }}</p>
                    <small>
                        Average:
                        {{ "%.2f"|format(stats.top_average) }}
                    </small>
                </div>

            </div>


            <div class="charts">

                <div class="card">

                    <h2>Subject-wise Average</h2>

                    <img
                        src="{{ bar_chart }}"
                        class="chart"
                    >

                </div>

                <div class="card">

                    <h2>Performance Distribution</h2>

                    <img
                        src="{{ pie_chart }}"
                        class="chart"
                    >

                </div>

            </div>


            <div class="card">

                <h2>Subject Performance</h2>

                <table>

                    <tr>
                        <th>Subject</th>
                        <th>Class Average</th>
                    </tr>

                    {{ subject_rows|safe }}

                </table>

            </div>


            <div class="card">

                <h2>Search Individual Student</h2>

                <form action="/student-search" method="GET">

                    <input
                        type="text"
                        name="student_id"
                        placeholder="Enter Student ID"
                        required
                    >

                    <button type="submit">
                        Search Student
                    </button>

                </form>

            </div>


            <div class="card">

                <h2>Current Data Preview</h2>

                {{ table|safe }}

            </div>

        </div>

        <div class="footer">
            Academic Performance Analytics System
        </div>
        """,
        error=error,
        message=message,
        stats=stats,
        bar_chart=charts[0],
        pie_chart=charts[1],
        subject_rows=subject_rows,
        table=df.head(10).to_html(
            index=False,
            classes="table"
        )
    )


# ============================================================
# STUDENT SEARCH
# ============================================================

@app.route("/student-search")
def student_search():

    student_id = request.args.get(
        "student_id",
        ""
    ).strip()

    df = load_data()

    if df is None:

        return render_template_string(
            STYLE
            + page_header("Student Search")
            + """
            <div class="container">

                <div class="alert">
                    No class data has been uploaded yet.
                </div>

            </div>
            """
        )

    try:

        df, student_id_column, subjects = prepare_data(df)

    except Exception as e:

        return render_template_string(
            STYLE
            + page_header("Student Search")
            + """
            <div class="container">

                <div class="alert">
                    {{ error }}
                </div>

            </div>
            """,
            error=str(e)
        )

    # Convert IDs to strings
    df["_search_id"] = (
        df[student_id_column]
        .astype(str)
        .str.strip()
    )

    student = df[
        df["_search_id"].str.lower()
        == student_id.lower()
    ]

    if student.empty:

        return render_template_string(
            STYLE
            + page_header("Student Search")
            + """
            <div class="container">

                <div class="alert">
                    Student ID <b>{{ student_id }}</b>
                    was not found.
                </div>

                <div class="card">

                    <a href="/teacher">
                        <button>
                            Back to Teacher Dashboard
                        </button>
                    </a>

                </div>

            </div>
            """,
            student_id=student_id
        )

    student = student.iloc[0]

    rows = ""

    for subject in subjects:

        mark = student[subject]

        if pd.isna(mark):
            mark = "-"

        else:
            mark = f"{float(mark):.2f}"

        rows += f"""
        <tr>
            <td>{subject}</td>
            <td>{mark}</td>
        </tr>
        """

    extra_rows = ""

    for column in df.columns:

        if column in subjects:
            continue

        if column in [
            "_search_id",
            "Overall Average",
            "Result"
        ]:
            continue

        value = student[column]

        extra_rows += f"""
        <tr>
            <td>{column}</td>
            <td>{value}</td>
        </tr>
        """

    return render_template_string(
        STYLE
        + page_header("Individual Student Performance")
        + """
        <div class="container">

            <div class="student-result">

                <h2>
                    Student ID:
                    {{ student_id }}
                </h2>

                <h3>
                    Overall Average:
                    {{ "%.2f"|format(student["Overall Average"]) }}
                </h3>

                <h3>
                    Result:
                    {{ student["Result"] }}
                </h3>

            </div>


            <div class="card">

                <h2>Subject-wise Marks</h2>

                <table>

                    <tr>
                        <th>Subject</th>
                        <th>Marks</th>
                    </tr>

                    {{ rows|safe }}

                </table>

            </div>


            {% if extra_rows %}

            <div class="card">

                <h2>Additional Details</h2>

                <table>

                    {{ extra_rows|safe }}

                </table>

            </div>

            {% endif %}


            <div class="card">

                <a href="/teacher">
                    <button>
                        Back to Teacher Dashboard
                    </button>
                </a>

            </div>

        </div>
        """,
        student_id=student_id,
        student=student,
        rows=rows,
        extra_rows=extra_rows
    )


# ============================================================
# HOD DASHBOARD
# ============================================================

@app.route("/hod")
def hod():

    df = load_data()

    if df is None:

        return render_template_string(
            STYLE
            + page_header("HOD Dashboard")
            + """
            <div class="container">

                <div class="alert">
                    No class data has been uploaded yet.
                    Teacher must upload data first.
                </div>

            </div>
            """
        )

    try:

        df, student_id_column, subjects = prepare_data(df)

    except Exception as e:

        return render_template_string(
            STYLE
            + page_header("HOD Dashboard")
            + """
            <div class="container">

                <div class="alert">
                    {{ error }}
                </div>

            </div>
            """,
            error=str(e)
        )

    stats = get_statistics(
        df,
        subjects
    )

    # Optional department column
    department_column = find_column(
        df,
        ["Department", "Dept"]
    )

    class_column = find_column(
        df,
        ["Class", "Section"]
    )

    # Department summary
    department_table = ""

    if department_column:

        grouped = df.groupby(
            department_column
        )["Overall Average"].mean()

        for department, average in grouped.items():

            department_table += f"""
            <tr>
                <td>{department}</td>
                <td>{average:.2f}</td>
            </tr>
            """

    else:

        department_table = """
        <tr>
            <td colspan="2">
                Department column was not found in the uploaded CSV.
            </td>
        </tr>
        """

    # Class summary
    class_table = ""

    if class_column:

        grouped = df.groupby(
            class_column
        )["Overall Average"].mean()

        for class_name, average in grouped.items():

            class_table += f"""
            <tr>
                <td>{class_name}</td>
                <td>{average:.2f}</td>
            </tr>
            """

    else:

        class_table = """
        <tr>
            <td colspan="2">
                Class/Section column was not found.
            </td>
        </tr>
        """

    return render_template_string(
        STYLE
        + page_header("HOD Dashboard")
        + """
        <div class="container">

            <div class="stats">

                <div class="stat">
                    <h3>Total Students</h3>
                    <p>{{ stats.total }}</p>
                </div>

                <div class="stat">
                    <h3>Department Average</h3>
                    <p>{{ "%.2f"|format(stats.average) }}</p>
                </div>

                <div class="stat">
                    <h3>Pass Percentage</h3>
                    <p>{{ "%.2f"|format(stats.pass_percentage) }}%</p>
                </div>

                <div class="stat">
                    <h3>Top Performer</h3>
                    <p>{{ stats.top_id }}</p>
                </div>

            </div>


            <div class="card">

                <h2>Department Performance</h2>

                <table>

                    <tr>
                        <th>Department</th>
                        <th>Average</th>
                    </tr>

                    {{ department_table|safe }}

                </table>

            </div>


            <div class="card">

                <h2>Class Performance</h2>

                <table>

                    <tr>
                        <th>Class / Section</th>
                        <th>Average</th>
                    </tr>

                    {{ class_table|safe }}

                </table>

            </div>


            <div class="card">

                <h2>Student Details</h2>

                {{ table|safe }}

            </div>

        </div>
        """,
        stats=stats,
        department_table=department_table,
        class_table=class_table,
        table=df.to_html(
            index=False
        )
    )


# ============================================================
# PRINCIPAL DASHBOARD
# ============================================================

@app.route("/principal")
def principal():

    df = load_data()

    if df is None:

        return render_template_string(
            STYLE
            + page_header("Principal Dashboard")
            + """
            <div class="container">

                <div class="alert">
                    No performance data available yet.
                </div>

            </div>
            """
        )

    try:

        df, student_id_column, subjects = prepare_data(df)

    except Exception as e:

        return render_template_string(
            STYLE
            + page_header("Principal Dashboard")
            + """
            <div class="container">

                <div class="alert">
                    {{ error }}
                </div>

            </div>
            """,
            error=str(e)
        )

    stats = get_statistics(
        df,
        subjects
    )

    department_column = find_column(
        df,
        ["Department", "Dept"]
    )

    department_table = ""

    if department_column:

        grouped = df.groupby(
            department_column
        )["Overall Average"].agg(
            ["mean", "count"]
        )

        for department, row in grouped.iterrows():

            department_table += f"""
            <tr>
                <td>{department}</td>
                <td>{int(row["count"])}</td>
                <td>{row["mean"]:.2f}</td>
            </tr>
            """

    else:

        department_table = """
        <tr>
            <td colspan="3">
                Add a Department column to your CSV
                for department-level reporting.
            </td>
        </tr>
        """

    return render_template_string(
        STYLE
        + page_header("Principal Dashboard")
        + """
        <div class="container">

            <div class="stats">

                <div class="stat">
                    <h3>Total Students</h3>
                    <p>{{ stats.total }}</p>
                </div>

                <div class="stat">
                    <h3>Overall Average</h3>
                    <p>{{ "%.2f"|format(stats.average) }}</p>
                </div>

                <div class="stat">
                    <h3>Pass Percentage</h3>
                    <p>{{ "%.2f"|format(stats.pass_percentage) }}%</p>
                </div>

                <div class="stat">
                    <h3>Top Performer</h3>
                    <p>{{ stats.top_id }}</p>
                </div>

            </div>


            <div class="card">

                <h2>College / Department Overview</h2>

                <table>

                    <tr>
                        <th>Department</th>
                        <th>Students</th>
                        <th>Average</th>
                    </tr>

                    {{ department_table|safe }}

                </table>

            </div>


            <div class="card">

                <h2>Overall Student Performance</h2>

                {{ table|safe }}

            </div>

        </div>
        """,
        stats=stats,
        department_table=department_table,
        table=df.to_html(
            index=False
        )
    )


# ============================================================
# STUDENT DASHBOARD
# ============================================================

@app.route("/student")
def student():

    return render_template_string(
        STYLE
        + page_header("Student Dashboard")
        + """
        <div class="container">

            <div class="card">

                <h2>View My Academic Performance</h2>

                <p>
                    Enter your Student ID to view
                    your academic performance.
                </p>

                <form action="/student-search" method="GET">

                    <input
                        type="text"
                        name="student_id"
                        placeholder="Enter Student ID"
                        required
                    >

                    <button type="submit">
                        View Performance
                    </button>

                </form>

            </div>

        </div>
        """
    )


# ============================================================
# LOGOUT
# ============================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# ============================================================
# RUN APPLICATION
# ============================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )