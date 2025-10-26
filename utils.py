import os
from PIL import Image
import torch
from transformers import AutoImageProcessor, AutoModelForImageClassification
import google.generativeai as genai
import joblib

# Load the model and processor
processor = AutoImageProcessor.from_pretrained("linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification")
model = AutoModelForImageClassification.from_pretrained("linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification")

# Load crop recommendation model
crop_model = joblib.load("D:/transfer/projects/farmlt/farmIt/crop.pkl")

# Configure Gemini API
GEMINI_API_KEY = "AIzaSyCI8BA9N6oLHuqrZhHlmbX7fZEJ2AZNpeM"
genai.configure(api_key=GEMINI_API_KEY)
model_gemini = genai.GenerativeModel('gemini-2.0-flash-thinking-exp-01-21')

def get_solution_for_disease(disease_name):
    prompt = f"You are an expert in plant pathology and agriculture. Provide a detailed, step-by-step solution for treating {disease_name} in plants. Format the response using HTML tags for better readability. Include the following sections:\
    1. **Overview of the Disease**: A brief description of the disease, its causes, and symptoms.\
    2. **Immediate Actions**: Steps to take immediately after identifying the disease.\
    3. **Chemical Treatments**: Recommended fungicides, pesticides, or other chemical treatments (if applicable), including dosage and application methods.\
    4. **Organic/Natural Remedies**: Safe and eco-friendly alternatives to chemical treatments.\
    5. **Cultural Practices**: Changes in farming or gardening practices to prevent the spread of the disease (e.g., crop rotation, pruning, spacing).\
    6. **Preventive Measures**: Long-term strategies to prevent the disease from recurring.\
    7. **Additional Tips**: Any other useful information, such as resistant plant varieties or companion planting suggestions.\
    8. **the reason** behind causing of the disease\
    Use the following HTML tags for formatting:\
    - Use `<h4>` for section headings.\
    - Use `<ul>` and `<li>` for lists.\
    - Use `<p>` for paragraphs.\
    - Use `<strong>` for emphasis.\
    and ensure that the response consists of only the html part\
    Ensure the solution is practical, scientifically accurate, and easy to understand for farmers and gardeners."
    response = model_gemini.generate_content(prompt)
    return response.text[8:-4]