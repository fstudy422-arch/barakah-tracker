from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = "your_secret_key"


def get_db_connection():
    conn = sqlite3.connect("tasks.db")
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():
    conn = get_db_connection()

    # USERS TABLE
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            email TEXT
        )
    """)

    # TASKS TABLE
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            priority TEXT NOT NULL,
            due_date TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0,
            user_id INTEGER NOT NULL
        )
    """)

    # NOTES TABLE
    conn.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            user_id INTEGER NOT NULL
        )
    """)

    # HABITS TABLE
    conn.execute("""
        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0,
            user_id INTEGER NOT NULL
        )
    """)

    conn.commit()
    conn.close()


@app.route("/")
def home():
    if "user" not in session:
        return redirect("/login")

    username = session["user"]
    conn = get_db_connection()

    # GET USER
    user = conn.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    # IMPORTANT FIX
    if user is None:
        session.pop("user", None)
        conn.close()
        return redirect("/login")

    # GET TASKS
    tasks = conn.execute(
        "SELECT * FROM tasks WHERE user_id = ?",
        (user["id"],)
    ).fetchall()

    # GET NOTES
    notes = conn.execute(
        "SELECT * FROM notes WHERE user_id = ?",
        (user["id"],)
    ).fetchall()

    # GET HABITS
    habits = conn.execute(
        "SELECT * FROM habits WHERE user_id = ?",
        (user["id"],)
    ).fetchall()

    # STATS
    total_tasks = len(tasks)
    completed_tasks = 0

    for task in tasks:
        if task["done"] == 1:
            completed_tasks += 1

    pending_tasks = total_tasks - completed_tasks

    if total_tasks > 0:
        progress = int((completed_tasks / total_tasks) * 100)
    else:
        progress = 0

    conn.close()

    return render_template(
        "index.html",
        tasks=tasks,
        notes=notes,
        habits=habits,
        progress=progress,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        email=user["email"]
    )


@app.route("/save_email", methods=["POST"])
def save_email():
    if "user" not in session:
        return redirect("/login")

    email = request.form["email"]
    username = session["user"]

    conn = get_db_connection()

    conn.execute(
        "UPDATE users SET email = ? WHERE username = ?",
        (email, username)
    )

    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/add", methods=["POST"])
def add():
    if "user" not in session:
        return redirect("/login")

    task = request.form["task"]
    priority = request.form["priority"]
    due_date = request.form["due_date"]
    username = session["user"]

    conn = get_db_connection()

    user = conn.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    if user is None:
        session.pop("user", None)
        conn.close()
        return redirect("/login")

    conn.execute("""
        INSERT INTO tasks
        (name, priority, due_date, done, user_id)
        VALUES (?, ?, ?, ?, ?)
    """, (task, priority, due_date, 0, user["id"]))

    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/complete/<int:task_id>")
def complete(task_id):
    conn = get_db_connection()

    task = conn.execute(
        "SELECT done FROM tasks WHERE id = ?",
        (task_id,)
    ).fetchone()

    if task:
        new_status = 0 if task["done"] == 1 else 1

        conn.execute(
            "UPDATE tasks SET done = ? WHERE id = ?",
            (new_status, task_id)
        )

        conn.commit()

    conn.close()
    return redirect("/")


@app.route("/delete/<int:task_id>")
def delete(task_id):
    conn = get_db_connection()

    conn.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,)
    )

    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/add_note", methods=["POST"])
def add_note():
    if "user" not in session:
        return redirect("/login")

    content = request.form["content"]
    username = session["user"]

    conn = get_db_connection()

    user = conn.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    if user:
        conn.execute(
            "INSERT INTO notes (content, user_id) VALUES (?, ?)",
            (content, user["id"])
        )

        conn.commit()

    conn.close()
    return redirect("/")


@app.route("/delete_note/<int:note_id>")
def delete_note(note_id):
    conn = get_db_connection()

    conn.execute(
        "DELETE FROM notes WHERE id = ?",
        (note_id,)
    )

    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/add_habit", methods=["POST"])
def add_habit():
    if "user" not in session:
        return redirect("/login")

    habit = request.form["habit"]
    username = session["user"]

    conn = get_db_connection()

    user = conn.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    if user:
        conn.execute(
            "INSERT INTO habits (name, done, user_id) VALUES (?, ?, ?)",
            (habit, 0, user["id"])
        )

        conn.commit()

    conn.close()
    return redirect("/")


@app.route("/complete_habit/<int:habit_id>")
def complete_habit(habit_id):
    conn = get_db_connection()

    habit = conn.execute(
        "SELECT done FROM habits WHERE id = ?",
        (habit_id,)
    ).fetchone()

    if habit:
        new_status = 0 if habit["done"] == 1 else 1

        conn.execute(
            "UPDATE habits SET done = ? WHERE id = ?",
            (new_status, habit_id)
        )

        conn.commit()

    conn.close()
    return redirect("/")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        email = request.form["email"]

        conn = get_db_connection()

        try:
            conn.execute("""
                INSERT INTO users (username, password, email)
                VALUES (?, ?, ?)
            """, (username, password, email))

            conn.commit()

        except:
            conn.close()
            return "Username already exists"

        conn.close()
        return redirect("/login")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()

        user = conn.execute("""
            SELECT * FROM users
            WHERE username = ? AND password = ?
        """, (username, password)).fetchone()

        conn.close()

        if user:
            session["user"] = username
            return redirect("/")

        return "Invalid username or password"

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")


if __name__ == "__main__":
    create_tables()
    app.run(debug=True, port=5001)