from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from sqlalchemy import func

db = SQLAlchemy()

class User(db.Model, UserMixin):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False, unique=True)
    password = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(50), nullable=False)

class CropPost(db.Model):
    __tablename__ = 'crop_post'
    id = db.Column(db.Integer, primary_key=True)
    crop_name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    farmer = db.relationship('User', backref='crops')

class CropRequest(db.Model):
    __tablename__ = 'crop_request'
    id = db.Column(db.Integer, primary_key=True)
    crop_post_id = db.Column(db.Integer, db.ForeignKey('crop_post.id'), nullable=False)
    distributor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    message= db.Column(db.Text, nullable=True)
    distributor = db.relationship('User', backref='requests')
    crop_post = db.relationship('CropPost', backref='requests')

class Disease(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    disease_name = db.Column(db.String(100), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=func.now())
