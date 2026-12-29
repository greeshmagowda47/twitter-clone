# Twitter Clone

A full stack Twitter-style web app built with **Python and Flask**, deployed on **AWS EC2**.

**Live demo:** http://3.106.229.117

> **Demo only:** please don't use a real password. The demo runs over HTTP (not HTTPS), so use a throwaway password that you don't use anywhere else. The demo may be offline at times.

## Features
- Sign up, log in, and log out (passwords are hashed, and sessions keep you logged in)
- Post tweets (up to 280 characters)
- Profile pages with tweet, follower, and following counts
- Follow and unfollow other users
- Home feed with **Following** and **Everyone** tabs
- Like and unlike tweets

## Tech stack
- **Backend:** Python, Flask
- **Database:** SQLite
- **Frontend:** HTML, CSS, Jinja templates
- **Deployment:** AWS EC2 (Ubuntu), gunicorn (as a systemd service), nginx

## Run it locally
```
git clone https://github.com/greeshmagowda47/twitter-clone.git
cd twitter-clone
python -m venv .venv
.venv\Scripts\activate        # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Then open http://127.0.0.1:5000

## What I learned
- Building a Flask app with routes, templates, and sessions
- Designing a SQL database with foreign keys (users, tweets, follows, likes)
- Securing an app with password hashing and parameterized queries
- Deploying a Python app on AWS EC2 with gunicorn and nginx, and locking down access with security groups

## Author
Greeshma Gowda K A, [GitHub](https://github.com/greeshmagowda47)