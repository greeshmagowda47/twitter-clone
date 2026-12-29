import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, abort
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-secret-key")
DATABASE = os.environ.get("DATABASE_PATH", "database.db")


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
    conn.execute("""
        CREATE TABLE IF NOT EXISTS follows (
            follower_id INTEGER NOT NULL,
            followed_id INTEGER NOT NULL,
            PRIMARY KEY (follower_id, followed_id),
            FOREIGN KEY (follower_id) REFERENCES users (id),
            FOREIGN KEY (followed_id) REFERENCES users (id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS likes (
            user_id INTEGER NOT NULL,
            tweet_id INTEGER NOT NULL,
            PRIMARY KEY (user_id, tweet_id),
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (tweet_id) REFERENCES tweets (id)
        )
    """)
    conn.commit()
    conn.close()


init_db()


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

    me = session.get("user_id", 0)
    tab = request.args.get("tab", "following")
    if "user_id" in session and tab != "all":
        feed = "following"
        tweets = conn.execute("""
            SELECT tweets.id, tweets.text, tweets.created_at, users.username,
                   (SELECT COUNT(*) FROM likes
                    WHERE likes.tweet_id = tweets.id) AS like_count,
                   EXISTS (SELECT 1 FROM likes
                           WHERE likes.tweet_id = tweets.id
                             AND likes.user_id = ?) AS liked
            FROM tweets JOIN users ON tweets.user_id = users.id
            WHERE tweets.user_id = ?
               OR tweets.user_id IN (
                    SELECT followed_id FROM follows WHERE follower_id = ?
               )
            ORDER BY tweets.id DESC
        """, (me, me, me)).fetchall()
    else:
        feed = "all"
        tweets = conn.execute("""
            SELECT tweets.id, tweets.text, tweets.created_at, users.username,
                   (SELECT COUNT(*) FROM likes
                    WHERE likes.tweet_id = tweets.id) AS like_count,
                   EXISTS (SELECT 1 FROM likes
                           WHERE likes.tweet_id = tweets.id
                             AND likes.user_id = ?) AS liked
            FROM tweets JOIN users ON tweets.user_id = users.id
            ORDER BY tweets.id DESC
        """, (me,)).fetchall()
    conn.close()
    return render_template("index.html", tweets=tweets, feed=feed)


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
    me = session.get("user_id", 0)
    tweets = conn.execute("""
        SELECT tweets.id, tweets.text, tweets.created_at, users.username,
               (SELECT COUNT(*) FROM likes
                WHERE likes.tweet_id = tweets.id) AS like_count,
               EXISTS (SELECT 1 FROM likes
                       WHERE likes.tweet_id = tweets.id
                         AND likes.user_id = ?) AS liked
        FROM tweets JOIN users ON tweets.user_id = users.id
        WHERE users.id = ?
        ORDER BY tweets.id DESC
    """, (me, user["id"])).fetchall()
    followers = conn.execute(
        "SELECT COUNT(*) FROM follows WHERE followed_id = ?", (user["id"],)
    ).fetchone()[0]
    following = conn.execute(
        "SELECT COUNT(*) FROM follows WHERE follower_id = ?", (user["id"],)
    ).fetchone()[0]
    is_following = False
    if "user_id" in session:
        row = conn.execute(
            "SELECT 1 FROM follows WHERE follower_id = ? AND followed_id = ?",
            (session["user_id"], user["id"]),
        ).fetchone()
        is_following = row is not None
    conn.close()
    return render_template(
        "profile.html",
        profile_user=user,
        tweets=tweets,
        followers=followers,
        following=following,
        is_following=is_following,
    )


@app.route("/follow/<username>", methods=["POST"])
def follow(username):
    if "user_id" not in session:
        return redirect(url_for("login"))
    conn = get_db()
    user = conn.execute(
        "SELECT id FROM users WHERE username = ?", (username,)
    ).fetchone()
    if user is None:
        conn.close()
        abort(404)
    if user["id"] != session["user_id"]:
        conn.execute(
            "INSERT OR IGNORE INTO follows (follower_id, followed_id) VALUES (?, ?)",
            (session["user_id"], user["id"]),
        )
        conn.commit()
    conn.close()
    return redirect(url_for("profile", username=username))


@app.route("/unfollow/<username>", methods=["POST"])
def unfollow(username):
    if "user_id" not in session:
        return redirect(url_for("login"))
    conn = get_db()
    user = conn.execute(
        "SELECT id FROM users WHERE username = ?", (username,)
    ).fetchone()
    if user is None:
        conn.close()
        abort(404)
    conn.execute(
        "DELETE FROM follows WHERE follower_id = ? AND followed_id = ?",
        (session["user_id"], user["id"]),
    )
    conn.commit()
    conn.close()
    return redirect(url_for("profile", username=username))


@app.route("/like/<int:tweet_id>", methods=["POST"])
def like(tweet_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    conn = get_db()
    tweet = conn.execute(
        "SELECT id FROM tweets WHERE id = ?", (tweet_id,)
    ).fetchone()
    if tweet is None:
        conn.close()
        abort(404)
    existing = conn.execute(
        "SELECT 1 FROM likes WHERE user_id = ? AND tweet_id = ?",
        (session["user_id"], tweet_id),
    ).fetchone()
    if existing:
        conn.execute(
            "DELETE FROM likes WHERE user_id = ? AND tweet_id = ?",
            (session["user_id"], tweet_id),
        )
    else:
        conn.execute(
            "INSERT INTO likes (user_id, tweet_id) VALUES (?, ?)",
            (session["user_id"], tweet_id),
        )
    conn.commit()
    conn.close()
    return redirect(request.referrer or url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)