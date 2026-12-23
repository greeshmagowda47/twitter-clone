import sqlite3
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)
DATABASE = "database.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tweets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


@app.route("/", methods=["GET", "POST"])
def home():
    conn = get_db()
    if request.method == "POST":
        text = request.form["tweet"].strip()
        if text and len(text) <= 280:
            conn.execute("INSERT INTO tweets (text) VALUES (?)", (text,))
            conn.commit()
        conn.close()
        return redirect(url_for("home"))
    tweets = conn.execute("SELECT * FROM tweets ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("index.html", tweets=tweets)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)