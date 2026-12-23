import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, abort
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "change-this-to-any-long-random-text"
DATABASE = "database.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tweets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    conn.commit()
    conn.close()


@app.route("/", methods=["GET", "POST"])
def home():
    conn = get_db()
    if request.method == "POST":
        if "user_id" not in session:
            conn.close()
            return redirect(url_for("login"))
        text = request.form["tweet"].strip()
        if text and len(text) <= 280:
            conn.execute(
                "INSERT INTO tweets (user_id, text) VALUES (?, ?)",
                (session["user_id"], text),
            )
            conn.commit()
        conn.close()
        return redirect(url_for("home"))
    tweets = conn.execute("""
        SELECT tweets.text, tweets.created_at, users.username
        FROM tweets JOIN users ON tweets.user_id = users.id
        ORDER BY tweets.id DESC
    """).fetchall()
    conn.close()
    return render_template("index.html", tweets=tweets)


@app.route("/signup", methods=["GET", "POST"])
def signup():
    error = None
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        if len(username) < 3 or len(password) < 6:
            error = "Username needs 3+ characters and password needs 6+."
        else:
            conn = get_db()
            try:
                conn.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, generate_password_hash(password)),
                )
                conn.commit()
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                error = "That username is already taken."
            finally:
                conn.close()
    return render_template("signup.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("home"))
        error = "Wrong username or password."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/user/<username>")
def profile(username):
    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    if user is None:
        conn.close()
        abort(404)
    tweets = conn.execute("""
        SELECT tweets.text, tweets.created_at, users.username
        FROM tweets JOIN users ON tweets.user_id = users.id
        WHERE users.id = ?
        ORDER BY tweets.id DESC
    """, (user["id"],)).fetchall()
    conn.close()
    return render_template("profile.html", profile_user=user, tweets=tweets)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)