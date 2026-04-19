from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "secret123"

def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    conn = get_db()

    conn.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user TEXT,
        amount INTEGER,
        category TEXT,
        date TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS income (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user TEXT,
        amount INTEGER
    )
    """)

    conn.commit()
    conn.close()

create_tables()

# ---------------- AUTH ---------------- #

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        conn = get_db()
        try:
            conn.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()
        except:
            return "Username already exists"
        finally:
            conn.close()

        return redirect("/login")

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user"] = username
            return redirect("/")
        return "Invalid login"

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")

# ---------------- MAIN ---------------- #

@app.route("/")
def index():
    if "user" not in session:
        return redirect("/login")

    user = session["user"]
    conn = get_db()

    expenses = conn.execute(
        "SELECT * FROM expenses WHERE user=?",
        (user,)
    ).fetchall()

    total = conn.execute(
        "SELECT SUM(amount) FROM expenses WHERE user=?",
        (user,)
    ).fetchone()[0] or 0

    income = conn.execute(
        "SELECT SUM(amount) FROM income WHERE user=?",
        (user,)
    ).fetchone()[0] or 0

    # AI Analysis
    analysis = []

    if total > income:
        analysis.append("You are spending more than your income.")

    if income - total < 1000:
        analysis.append("Your remaining balance is low.")

    category_data = conn.execute(
        "SELECT category, SUM(amount) as total FROM expenses WHERE user=? GROUP BY category",
        (user,)
    ).fetchall()

    for c in category_data:
        if income > 0 and c["total"] > (income * 0.4):
            analysis.append(f"High spending on {c['category']}")

    if not analysis:
        analysis.append("Your spending is under control.")

    conn.close()

    return render_template(
        "index.html",
        expenses=expenses,
        total=total,
        income=income,
        analysis=analysis
    )

# ---------------- ADD EXPENSE ---------------- #

@app.route("/add", methods=["GET", "POST"])
def add():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        user = session["user"]
        amount = request.form["amount"]
        category = request.form["category"]
        date = request.form["date"]

        conn = get_db()
        conn.execute(
            "INSERT INTO expenses (user, amount, category, date) VALUES (?, ?, ?, ?)",
            (user, amount, category, date)
        )
        conn.commit()
        conn.close()

        return redirect("/")

    return render_template("add.html")

# ---------------- INCOME ---------------- #

@app.route("/income", methods=["GET", "POST"])
def income():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        user = session["user"]
        amount = request.form["amount"]

        conn = get_db()
        conn.execute(
            "INSERT INTO income (user, amount) VALUES (?, ?)",
            (user, amount)
        )
        conn.commit()
        conn.close()

        return redirect("/")

    return render_template("income.html")

# ---------------- DELETE ---------------- #

@app.route("/delete/<int:id>")
def delete(id):
    if "user" not in session:
        return redirect("/login")

    conn = get_db()
    conn.execute("DELETE FROM expenses WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)