from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import pickle
import pandas as pd
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import folium
from folium.plugins import MarkerCluster

from api_utils import process_input, get_places
from recommendation_utils import generate_recommendations

app = Flask(__name__)
app.secret_key = "change_this_secret_key"

model = pickle.load(open("model.pkl", "rb"))

def init_db():
    conn = sqlite3.connect("land.db")
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            input_text TEXT,
            location TEXT,
            area_sqft INTEGER,
            bedrooms INTEGER,
            land_type TEXT,
            price REAL,
            time TEXT
        )
    """)

    conn.commit()
    conn.close()

init_db()

def is_logged_in():
    return "user_id" in session

def save_history(text, features, price):
    conn = sqlite3.connect("land.db")
    c = conn.cursor()

    c.execute("""
        INSERT INTO history
        (user_id, input_text, location, area_sqft, bedrooms, land_type, price, time)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        session["user_id"],
        text,
        features["location"],
        features["area_sqft"],
        features["bedrooms"],
        features["land_type"],
        price,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()

def generate_map(lat, lon):
    m = folium.Map(
        location=[lat, lon],
        zoom_start=14,
        control_scale=True,
        tiles="OpenStreetMap"
    )

    folium.Marker(
        [lat, lon],
        popup="Predicted Property Location",
        tooltip="Property Location",
        icon=folium.Icon(color="green", icon="home")
    ).add_to(m)

    schools = get_places(lat, lon, "school")
    hospitals = get_places(lat, lon, "hospital")

    school_cluster = MarkerCluster(name="Nearby Schools").add_to(m)
    hospital_cluster = MarkerCluster(name="Nearby Hospitals").add_to(m)

    for school in schools[:30]:
        folium.Marker(
            school,
            tooltip="School",
            icon=folium.Icon(color="blue", icon="info-sign")
        ).add_to(school_cluster)

    for hospital in hospitals[:30]:
        folium.Marker(
            hospital,
            tooltip="Hospital",
            icon=folium.Icon(color="red", icon="plus-sign")
        ).add_to(hospital_cluster)

    folium.LayerControl().add_to(m)

    return m._repr_html_()

@app.route("/register", methods=["GET", "POST"])
def register():
    error = None

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        hashed_password = generate_password_hash(password)

        try:
            conn = sqlite3.connect("land.db")
            c = conn.cursor()
            c.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, hashed_password)
            )
            conn.commit()
            conn.close()

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            error = "Username already exists"

    return render_template("register.html", error=error)

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        conn = sqlite3.connect("land.db")
        c = conn.cursor()
        c.execute("SELECT id, password FROM users WHERE username = ?", (username,))
        user = c.fetchone()
        conn.close()

        if user and check_password_hash(user[1], password):
            session["user_id"] = user[0]
            session["username"] = username
            return redirect(url_for("home"))

        error = "Invalid username or password"

    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/", methods=["GET", "POST"])
def home():
    if not is_logged_in():
        return redirect(url_for("login"))

    prediction = None
    features = None
    map_html = None
    recommendations = []

    if request.method == "POST":
        text = request.form.get("text", "")

        features = process_input(text)

        df = pd.DataFrame([{
            "location": features["location"],
            "area_sqft": features["area_sqft"],
            "bedrooms": features["bedrooms"],
            "land_type": features["land_type"],
            "distance_school": features["distance_school"],
            "distance_hospital": features["distance_hospital"]
        }])

        prediction = round(float(model.predict(df)[0]), 2)

        save_history(text, features, prediction)

        map_html = generate_map(features["lat"], features["lon"])

        recommendations = generate_recommendations(model, features)

    return render_template(
        "index.html",
        prediction=prediction,
        features=features,
        map_html=map_html,
        recommendations=recommendations,
        username=session.get("username")
    )

@app.route("/dashboard")
def dashboard():
    if not is_logged_in():
        return redirect(url_for("login"))

    conn = sqlite3.connect("land.db")
    c = conn.cursor()

    c.execute("""
        SELECT input_text, location, area_sqft, bedrooms, land_type, price, time
        FROM history
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],))

    data = c.fetchall()
    conn.close()

    prices = [row[5] for row in data]
    total_queries = len(data)
    avg_price = round(sum(prices) / len(prices), 2) if prices else 0
    max_price = max(prices) if prices else 0

    return render_template(
        "dashboard.html",
        data=data,
        total_queries=total_queries,
        avg_price=avg_price,
        max_price=max_price,
        username=session.get("username")
    )

if __name__ == "__main__":
    import os

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)