from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import db, CropPost, CropRequest, Disease  # Import the new model
import os
from PIL import Image
import torch
from utils import processor, model, crop_model, get_solution_for_disease  # Import from utils.py
from math import radians, sin, cos, sqrt, atan2

farmer_bp = Blueprint('farmer', __name__)

@farmer_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'farmer':
        flash('Access denied.', 'danger')
        return redirect(url_for('auth.login'))

    crops = CropPost.query.filter_by(farmer_id=current_user.id).all()
    return render_template('farmer_dashboard.html', crops=crops)

@farmer_bp.route('/post_crop', methods=['GET', 'POST'])
@login_required
def post_crop():
    if current_user.role != 'farmer':
        flash('Access denied.', 'danger')
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        crop = CropPost(
            farmer_id=current_user.id,
            crop_name=request.form['crop_name'],
            quantity=request.form['quantity'],
            price=request.form['price'],
            description=request.form['description']
        )
        db.session.add(crop)
        db.session.commit()
        flash('Crop posted successfully.', 'success')
        return redirect(url_for('farmer.dashboard'))

    return render_template('post_crop.html')

@farmer_bp.route('/requests')
@login_required
def view_requests():
    if current_user.role != 'farmer':
        flash('Access denied.', 'danger')
        return redirect(url_for('auth.login'))

    requests = CropRequest.query.join(CropPost).filter(CropPost.farmer_id == current_user.id).all()
    #print(requests[0].distributor.username)
    return render_template('farmer_requests.html', requests=requests)

@farmer_bp.route("/disease_detect", methods=["GET", "POST"])
def disease_detect():
    if request.method == "POST":
        if "file" not in request.files:
            return redirect(request.url)
        
        file = request.files["file"]
        if file.filename == "":
            return redirect(request.url)
        
        if file:
            filename = file.filename
            filepath = os.path.join("uploads", filename)
            file.save(filepath)
            
            image = Image.open(filepath)
            inputs = processor(images=image, return_tensors="pt")
            
            with torch.no_grad():
                logits = model(**inputs).logits
            
            probs = torch.nn.functional.softmax(logits, dim=-1)
            predicted_class_idx = torch.argmax(probs, dim=-1).item()
            predicted_class = model.config.id2label[predicted_class_idx]
            confidence = probs[0][predicted_class_idx].item()
            
            # Get geolocation from the form
            latitude = float(request.form.get("latitude", 0))
            longitude = float(request.form.get("longitude", 0))
            
            # Save the disease to the database
            disease = Disease(
                farmer_id=current_user.id,
                disease_name=predicted_class,
                latitude=latitude,
                longitude=longitude
            )
            db.session.add(disease)
            db.session.commit()
            
            solution = get_solution_for_disease(predicted_class)
            image_url = filename.replace("\\", "/")
            
            return render_template("disease_detect.html", prediction=predicted_class, confidence=confidence, image_url=image_url, solution=solution)
    
    return render_template("disease_detect.html", prediction=None)

@farmer_bp.route("/crop", methods=["POST", "GET"])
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
            
            return render_template("crop.html", recommendations=recommendations, form_data=request.form)
        except ValueError as e:
            error = f"Invalid input: {str(e)}"
            return render_template("crop.html", error=error)
        except Exception as e:
            error = f"Error processing request: {str(e)}"
            return render_template("crop.html", error=error)
    
    return render_template("crop.html", recommendations=None)

@farmer_bp.route("/delete_crop", methods=["POST"])
def delete_crop():
    crop_id = request.form.get("crop_id")
    if not crop_id:
        flash("Invalid crop ID.", "error")
        return redirect(url_for("farmer.dashboard"))

    # Find the crop post by ID
    crop = CropPost.query.get(crop_id)  # Use the correct model name here
    if not crop:
        flash("Crop not found.", "error")
        return redirect(url_for("farmer.dashboard"))

    # Delete associated requests
    CropRequest.query.filter_by(crop_post_id=crop_id).delete()

    # Delete the crop post
    db.session.delete(crop)
    db.session.commit()

    flash("Crop post and associated requests deleted successfully.", "success")
    return redirect(url_for("farmer.dashboard"))

@farmer_bp.route("/check_disease_outbreak", methods=["POST", "GET"])
@login_required
def check_disease_outbreak():
    if request.method == "POST":
        latitude = float(request.form.get("latitude", 0))
        longitude = float(request.form.get("longitude", 0))
        
        # Fetch diseases within 100km radius
        diseases = Disease.query.all()
        nearby_diseases = []
        for disease in diseases:
            distance = calculate_distance(latitude, longitude, disease.latitude, disease.longitude)
            if distance <= 100:
                nearby_diseases.append({
                    "disease_name": disease.disease_name,
                    "latitude": disease.latitude,
                    "longitude": disease.longitude,
                    "distance": round(distance, 2),
                    "timestamp": disease.timestamp
                })
        
        return render_template("check_disease_outbreak.html", diseases=nearby_diseases)
    
    return render_template("check_disease_outbreak.html", diseases=None)

def calculate_distance(lat1, lon1, lat2, lon2):
    # Haversine formula to calculate distance in kilometers
    R = 6371  # Radius of the Earth in km
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c
