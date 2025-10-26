from flask import Flask, render_template, request, redirect, url_for, send_from_directory, jsonify
import os
import requests
from utils import processor, model, crop_model, get_solution_for_disease

from PIL import Image
import torch
from transformers import AutoImageProcessor, AutoModelForImageClassification
import google.generativeai as genai
import joblib

from flask_migrate import Migrate
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin
from models import db, User, CropPost, CropRequest
from auth import auth_bp
from farmer import farmer_bp
from distributor import distributor_bp

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SECRET_KEY'] = 'your_secret_key'

db.init_app(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'auth.login'
login_manager.init_app(app)

migrate=Migrate(app, db)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(farmer_bp, url_prefix='/farmer')
app.register_blueprint(distributor_bp, url_prefix='/distributor')

# Initialize Flask app

# Configure upload folder
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Ensure the upload folder exists
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

GEMINI_API_KEY = "AIzaSyCI8BA9N6oLHuqrZhHlmbX7fZEJ2AZNpeM"
genai.configure(api_key=GEMINI_API_KEY)
model_gemini = genai.GenerativeModel('gemini-2.0-flash-thinking-exp-01-21')

WEATHER_API_KEY = "94fdfe4d6516e42560d0882bc1d80056"


def get_weather_data(lat, lon):
    """Fetch weather data from OpenWeatherMap API"""
    url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={WEATHER_API_KEY}&units=metric"
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json()
        return {
            'temperature': data['main']['temp'],
            'humidity': data['main']['humidity'],
            'rainfall': data.get('rain', {}).get('1h', 0)  # mm in last hour
        }
    return None

@app.route('/get_weather', methods=['POST'])
def get_weather():
    """Endpoint for frontend to fetch weather data"""
    data = request.json
    weather = get_weather_data(data['lat'], data['lon'])
    return jsonify(weather)


@app.route("/crop", methods=["POST", "GET"])
def crop_recommendation():
    if request.method == "POST":
        try:
            soil_params = ['N', 'P', 'K', 'ph']
            for param in soil_params:
                value = request.form.get(param, '').strip()
                if not value:
                    raise ValueError(f"Missing required soil parameter: {param}")

            features = [
                float(request.form['N']),
                float(request.form['P']),
                float(request.form['K']),
                float(request.form['ph']),
                float(request.form['temperature']),
                float(request.form['rainfall']),
                float(request.form['humidity'])
            ]

            probabilities = crop_model.predict_proba([features])[0]

            crop_probs = list(zip(crop_model.classes_, probabilities))

            sorted_crops = sorted(crop_probs, key=lambda x: x[1], reverse=True)

            recommendations = sorted_crops[:5]

            return render_template("crop.html",
                                   recommendations=recommendations,
                                   form_data=request.form)

        except ValueError as e:
            error = f"Invalid input: {str(e)}"
            return render_template("crop.html", error=error)
        except Exception as e:
            error = f"Error processing request: {str(e)}"
            return render_template("crop.html", error=error)

    return render_template("crop.html", recommendations=None)


@app.route("/", methods=["GET"])
def index():
    return redirect(url_for("auth.login"))

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)




if __name__ == "__main__":
    with app.app_context():
        #gdb.drop_all()  # Drop all tables
        db.create_all()
    app.run(host='0.0.0.0', debug=False, port=5000)

from flask import Blueprint, render_template, request, redirect, url_for
from werkzeug.security import generate_password_hash

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    username = request.form['username']
    password = request.form['password']
    role = request.form['role']

    hashed_pw = generate_password_hash(password, method='sha256')
    user = User(username=username, password=hashed_pw, role=role)
    db.session.add(user)
    db.session.commit()

    return redirect(url_for('auth.login'))
