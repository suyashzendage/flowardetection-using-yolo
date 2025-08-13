from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
import os
import tensorflow as tf
from tensorflow.keras.preprocessing import image
import numpy as np
import base64
from PIL import Image
from io import BytesIO

app = Flask(__name__)
app.secret_key = os.urandom(24)  # Using a more secure random secret key
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# Load the pre-trained model
model = tf.keras.models.load_model('flower_classifier.h5')
classes = ['daisy', 'dandelion', 'rose', 'sunflower', 'tulip']

# --- Flower Details ---
flower_info = {
    'daisy': {
        'description': "Daisies are simple yet sophisticated flowers often associated with innocence and purity.",
        'scientific_name': "Bellis perennis",
        'facts': "They close at night and open in the morning."
    },
    'dandelion': {
        'description': "Dandelions are bright yellow flowers known for their fluffy seed heads.",
        'scientific_name': "Taraxacum officinale",
        'facts': "They are edible and have medicinal properties."
    },
    'rose': {
        'description': "Roses are classic symbols of love and beauty, with many varieties and colors.",
        'scientific_name': "Rosa",
        'facts': "There are over 300 species of roses."
    },
    'sunflower': {
        'description': "Sunflowers turn their heads to follow the sun, a behavior known as heliotropism.",
        'scientific_name': "Helianthus annuus",
        'facts': "They can grow up to 12 feet tall!"
    },
    'tulip': {
        'description': "Tulips are bulbous spring-blooming flowers known for their vivid colors.",
        'scientific_name': "Tulipa",
        'facts': "They were once more valuable than gold during 'Tulip Mania'."
    }
}

# --- Database Setup ---
def init_db():
    conn = sqlite3.connect('users.db')
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

# --- Image Processing ---
def prepare_image(img_path, target_size=(150, 150)):
    img = image.load_img(img_path, target_size=target_size)
    img_array = image.img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0)
    img_array = img_array / 255.0  # Normalization
    return img_array

def predict_flower(img_path):
    img_array = prepare_image(img_path)
    prediction = model.predict(img_array)
    predicted_class = classes[np.argmax(prediction)]
    confidence = np.max(prediction)
    return predicted_class, confidence

# --- Routes ---
@app.route('/home')
def home():
    if 'username' in session:
        return render_template('predict.html', username=session['username'])
    return redirect(url_for('index'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect('users.db')
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password))
        user = cur.fetchone()
        conn.close()
        if user:
            session['username'] = username
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid credentials. Try again.', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return render_template('register.html')

        try:
            conn = sqlite3.connect('users.db')
            cur = conn.cursor()
            cur.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()
            conn.close()
            flash('Registration successful. Please login!', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username already exists.', 'danger')
    return render_template('register.html')

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        username = request.form['username']
        new_password = request.form['new_password']

        conn = sqlite3.connect('users.db')
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = cur.fetchone()

        if user:
            cur.execute("UPDATE users SET password = ? WHERE username = ?", (new_password, username))
            conn.commit()
            flash('Password updated successfully. Please login.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Username not found.', 'danger')
        conn.close()
    return render_template('forgot_password.html')

# Index page
@app.route('/index')
def index():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('index.html', username=session['username'])



@app.route('/predict', methods=['POST'])
def predict():
    if 'username' not in session:
        return redirect(url_for('login'))

    # Check for webcam image (base64 format)
    webcam_data = request.form.get('webcam_image')
    if webcam_data:
        header, encoded = webcam_data.split(",", 1)
        image_data = base64.b64decode(encoded)
        img = Image.open(BytesIO(image_data)).convert("RGB")
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'webcam_capture.png')
        img.save(filepath)
        predicted_class, confidence = predict_flower(filepath)
        details = flower_info.get(predicted_class, {})
        return render_template('predict.html',
                               image_path=filepath,
                               predicted_class=predicted_class,
                               confidence=confidence,
                               flower_details=details,
                               username=session['username'])

    # Normal file upload
    if 'file' not in request.files:
        flash('No file part!', 'danger')
        return redirect(url_for('home'))

    file = request.files['file']
    if file.filename == '':
        flash('No selected file!', 'danger')
        return redirect(url_for('home'))

    if file:
        filename = file.filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        predicted_class, confidence = predict_flower(filepath)
        details = flower_info.get(predicted_class, {})
        return render_template('predict.html',
                               image_path=filepath,
                               predicted_class=predicted_class,
                               confidence=confidence,
                               flower_details=details,
                               username=session['username'])

    return redirect(url_for('home'))

@app.route('/logout')
def logout():
    session.pop('username', None)
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))

# --- Main ---
if __name__ == '__main__':
    if not os.path.exists('users.db'):
        init_db()
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
    app.run(debug=True)