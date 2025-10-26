from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import db, CropPost, CropRequest

distributor_bp = Blueprint('distributor', __name__)

@distributor_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'distributor':
        flash('Access denied.', 'danger')
        return redirect(url_for('auth.login'))

    crops = CropPost.query.all()
    return render_template('distributor_dashboard.html', crops=crops)

@distributor_bp.route('/request/<int:post_id>', methods=['GET', 'POST'])
@login_required
def send_request(post_id):
    if current_user.role != 'distributor':
        flash('Access denied.', 'danger')
        return redirect(url_for('auth.login'))

    post = CropPost.query.get_or_404(post_id)

    if request.method == 'POST':
        request_msg = CropRequest(
            distributor_id=current_user.id,
            crop_post_id=post.id,
            message=request.form['message']
        )
        db.session.add(request_msg)
        db.session.commit()
        flash('Request sent.', 'success')
        return redirect(url_for('distributor.dashboard'))

    return render_template('send_request.html', post=post)
