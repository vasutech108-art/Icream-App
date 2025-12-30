from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename
import os
import base64
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# In-memory storage (simulating database with session)
ADMIN_CREDENTIALS = {'username': 'admin', 'password': 'admin123'}
USER_CREDENTIALS = {'username': 'user', 'password': 'user123'}

# Initialize session data structure
def init_session_data():
    if 'ice_creams' not in session:
        session['ice_creams'] = []
    if 'bookings' not in session:
        session['bookings'] = []
    if 'next_ice_cream_id' not in session:
        session['next_ice_cream_id'] = 1
    if 'next_booking_id' not in session:
        session['next_booking_id'] = 1

@app.route('/')
def index():
    return render_template('index.html')

# Admin Routes
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == ADMIN_CREDENTIALS['username'] and password == ADMIN_CREDENTIALS['password']:
            session['admin_logged_in'] = True
            session['admin_username'] = username
            init_session_data()
            flash('Login successful!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials!', 'error')
    
    return render_template('admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        flash('Please login first!', 'error')
        return redirect(url_for('admin_login'))
    
    init_session_data()
    ice_creams = session.get('ice_creams', [])
    bookings = session.get('bookings', [])
    return render_template('admin_dashboard.html', ice_creams=ice_creams, bookings=bookings)

@app.route('/admin/add_ice_cream', methods=['GET', 'POST'])
def add_ice_cream():
    if not session.get('admin_logged_in'):
        flash('Please login first!', 'error')
        return redirect(url_for('admin_login'))
    
    if request.method == 'POST':
        init_session_data()
        
        name = request.form.get('name')
        price = request.form.get('price')
        description = request.form.get('description')
        file = request.files.get('image')
        
        if file and file.filename:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            image_url = f'/static/uploads/{filename}'
        else:
            image_url = '/static/default_ice_cream.png'
        
        ice_cream = {
            'id': session['next_ice_cream_id'],
            'name': name,
            'price': float(price),
            'description': description,
            'image_url': image_url
        }
        
        ice_creams = session.get('ice_creams', [])
        ice_creams.append(ice_cream)
        session['ice_creams'] = ice_creams
        session['next_ice_cream_id'] += 1
        session.modified = True
        
        flash('Ice cream added successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    
    return render_template('add_ice_cream.html')

@app.route('/admin/delete_ice_cream/<int:ice_cream_id>')
def delete_ice_cream(ice_cream_id):
    if not session.get('admin_logged_in'):
        flash('Please login first!', 'error')
        return redirect(url_for('admin_login'))
    
    ice_creams = session.get('ice_creams', [])
    session['ice_creams'] = [ic for ic in ice_creams if ic['id'] != ice_cream_id]
    session.modified = True
    
    flash('Ice cream deleted successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    session.pop('admin_username', None)
    flash('Logged out successfully!', 'success')
    return redirect(url_for('index'))

# User Routes
@app.route('/user/login', methods=['GET', 'POST'])
def user_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == USER_CREDENTIALS['username'] and password == USER_CREDENTIALS['password']:
            session['user_logged_in'] = True
            session['user_username'] = username
            init_session_data()
            flash('Login successful!', 'success')
            return redirect(url_for('user_dashboard'))
        else:
            flash('Invalid credentials!', 'error')
    
    return render_template('user_login.html')

@app.route('/user/dashboard')
def user_dashboard():
    if not session.get('user_logged_in'):
        flash('Please login first!', 'error')
        return redirect(url_for('user_login'))
    
    init_session_data()
    ice_creams = session.get('ice_creams', [])
    return render_template('user_dashboard.html', ice_creams=ice_creams)

@app.route('/user/book/<int:ice_cream_id>', methods=['POST'])
def book_ice_cream(ice_cream_id):
    if not session.get('user_logged_in'):
        flash('Please login first!', 'error')
        return redirect(url_for('user_login'))
    
    init_session_data()
    
    quantity = int(request.form.get('quantity', 1))
    ice_creams = session.get('ice_creams', [])
    ice_cream = next((ic for ic in ice_creams if ic['id'] == ice_cream_id), None)
    
    if ice_cream:
        booking = {
            'id': session['next_booking_id'],
            'user': session['user_username'],
            'ice_cream_name': ice_cream['name'],
            'ice_cream_id': ice_cream['id'],
            'quantity': quantity,
            'price': ice_cream['price'],
            'total': ice_cream['price'] * quantity,
            'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'status': 'Pending'
        }
        
        bookings = session.get('bookings', [])
        bookings.append(booking)
        session['bookings'] = bookings
        session['next_booking_id'] += 1
        session.modified = True
        
        flash(f'Successfully booked {quantity} {ice_cream["name"]}!', 'success')
    else:
        flash('Ice cream not found!', 'error')
    
    return redirect(url_for('user_dashboard'))

@app.route('/user/my_bookings')
def my_bookings():
    if not session.get('user_logged_in'):
        flash('Please login first!', 'error')
        return redirect(url_for('user_login'))
    
    init_session_data()
    username = session.get('user_username')
    all_bookings = session.get('bookings', [])
    user_bookings = [b for b in all_bookings if b['user'] == username]
    
    return render_template('my_bookings.html', bookings=user_bookings)

@app.route('/user/logout')
def user_logout():
    session.pop('user_logged_in', None)
    session.pop('user_username', None)
    flash('Logged out successfully!', 'success')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)