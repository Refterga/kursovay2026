from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import json
import os
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- Database Models ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    target_weight = db.Column(db.Float, nullable=True)
    weekly_workout_goal = db.Column(db.Integer, nullable=True)
    # Relationship to WorkoutSession
    sessions = db.relationship('WorkoutSession', backref='author', lazy=True, cascade="all, delete-orphan")
    # Relationship to HealthLog
    health_logs = db.relationship('HealthLog', backref='author', lazy=True, cascade="all, delete-orphan")

class HealthLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    weight = db.Column(db.Float, nullable=True) # kg
    height = db.Column(db.Float, nullable=True) # cm
    systolic_bp = db.Column(db.Integer, nullable=True) # Upper pressure
    diastolic_bp = db.Column(db.Integer, nullable=True) # Lower pressure
    heart_rate = db.Column(db.Integer, nullable=True) # bpm
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

class WorkoutSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False) # e.g. "Leg Day"
    date = db.Column(db.DateTime, default=datetime.utcnow)
    duration_minutes = db.Column(db.Integer, nullable=True)
    workout_type = db.Column(db.String(50), nullable=True) # Strength, Cardio, CrossFit, etc.
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    # Relationship to exercises
    exercises = db.relationship('ExerciseLog', backref='session', lazy=True, cascade="all, delete-orphan")

class ExerciseLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    exercise_name = db.Column(db.String(100), nullable=False)
    weight = db.Column(db.Float, nullable=False)
    sets = db.Column(db.Integer, nullable=False)
    reps = db.Column(db.Integer, nullable=False)
    session_id = db.Column(db.Integer, db.ForeignKey('workout_session.id'), nullable=False)

# --- Routes ---

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/workouts')
def workouts():
    return render_template('workouts.html')

@app.route('/tips')
def tips():
    return render_template('tips.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Неверный логин или пароль')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if password != confirm_password:
            flash('Пароли не совпадают')
            return redirect(url_for('register'))

        user = User.query.filter_by(username=username).first()
        if user:
            flash('Пользователь с таким именем уже существует')
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)
        new_user = User(username=username, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        login_user(new_user)
        return redirect(url_for('dashboard'))
    return render_template('register.html')

@app.route('/dashboard')
@login_required
def dashboard():
    # Fetch all sessions for user, ordered by date descending
    sessions = WorkoutSession.query.filter_by(user_id=current_user.id).order_by(WorkoutSession.date.desc()).all()
    
    # --- Prepare Data for Charts ---
    
    # 1. Progress Chart (Max weight per exercise over time)
    # We need to flatten the data: date -> exercise -> max weight
    progress_data = {} 
    
    # 2. Workout Type Distribution
    type_data = {}
    
    # 3. Duration Chart (Duration over time)
    duration_labels = []
    duration_values = []

    # Iterate sessions in chronological order for charts
    sessions_asc = WorkoutSession.query.filter_by(user_id=current_user.id).order_by(WorkoutSession.date.asc()).all()

    for s in sessions_asc:
        date_str = s.date.strftime('%d.%m')
        
        # Duration Data
        if s.duration_minutes:
            duration_labels.append(date_str)
            duration_values.append(s.duration_minutes)

        # Type Data
        w_type = s.workout_type or 'Other'
        type_data[w_type] = type_data.get(w_type, 0) + 1

        # Progress Data (Process exercises in this session)
        for ex in s.exercises:
            name = ex.exercise_name
            if name not in progress_data:
                progress_data[name] = {'labels': [], 'data': []}
            
            # If multiple sets of same exercise in one day, take max weight or last? Let's take max.
            # Check if we already have an entry for this date? 
            # Simplified: just append every occurrence. 
            progress_data[name]['labels'].append(date_str)
            progress_data[name]['data'].append(ex.weight)

    # 4. Health Data for Charts
    health_logs_asc = HealthLog.query.filter_by(user_id=current_user.id).order_by(HealthLog.date.asc()).all()
    health_data = {
        'labels': [],
        'weight': [],
        'heart_rate': []
    }
    for log in health_logs_asc:
        date_str = log.date.strftime('%d.%m')
        health_data['labels'].append(date_str)
        if log.weight:
            health_data['weight'].append(log.weight)
        else:
            health_data['weight'].append(None) # Handle gaps? Or skip.
            
        if log.heart_rate:
            health_data['heart_rate'].append(log.heart_rate)
        else:
            health_data['heart_rate'].append(None)

    # Fetch health history for list
    health_history = HealthLog.query.filter_by(user_id=current_user.id).order_by(HealthLog.date.desc()).all()

    # 5. Calendar Events
    calendar_events = []
    for s in sessions:
        calendar_events.append({
            'title': s.name,
            'start': s.date.strftime('%Y-%m-%d'),
            'description': s.workout_type,
            'color': '#ffd700', # Gold
            'textColor': '#000'
        })

    return render_template('dashboard.html', 
                           sessions=sessions, 
                           health_history=health_history,
                           name=current_user.username,
                           progress_data=json.dumps(progress_data),
                           type_data=json.dumps(type_data),
                           duration_labels=json.dumps(duration_labels),
                           duration_values=json.dumps(duration_values),
                           health_data=json.dumps(health_data),
                           calendar_events=json.dumps(calendar_events))

@app.route('/add_health_log', methods=['POST'])
@login_required
def add_health_log():
    data = request.get_json()
    
    weight = data.get('weight')
    height = data.get('height')
    systolic = data.get('systolic')
    diastolic = data.get('diastolic')
    heart_rate = data.get('heart_rate')

    # Simple validation for negative numbers
    try:
        if weight and float(weight) < 0: return jsonify({'status': 'error', 'message': 'Negative weight'}), 400
        if height and float(height) < 0: return jsonify({'status': 'error', 'message': 'Negative height'}), 400
        if systolic and int(systolic) < 0: return jsonify({'status': 'error', 'message': 'Negative pressure'}), 400
        if diastolic and int(diastolic) < 0: return jsonify({'status': 'error', 'message': 'Negative pressure'}), 400
        if heart_rate and int(heart_rate) < 0: return jsonify({'status': 'error', 'message': 'Negative heart rate'}), 400
    except ValueError:
        return jsonify({'status': 'error', 'message': 'Invalid number format'}), 400

    new_log = HealthLog(
        weight=float(weight) if weight else None,
        height=float(height) if height else None,
        systolic_bp=int(systolic) if systolic else None,
        diastolic_bp=int(diastolic) if diastolic else None,
        heart_rate=int(heart_rate) if heart_rate else None,
        author=current_user
    )
    
    db.session.add(new_log)
    db.session.commit()
    
    return jsonify({'status': 'success'})

@app.route('/add_workout_session', methods=['POST'])
@login_required
def add_workout_session():
    data = request.get_json()
    
    session_name = data.get('name')
    workout_type = data.get('type')
    duration = data.get('duration')
    exercises = data.get('exercises') # List of dicts

    if not session_name or not exercises:
        return jsonify({'status': 'error', 'message': 'Missing data'}), 400

    new_session = WorkoutSession(
        name=session_name,
        workout_type=workout_type,
        duration_minutes=int(duration) if duration else 0,
        author=current_user,
        date=datetime.utcnow() # Or passed from front
    )
    db.session.add(new_session)
    db.session.commit() # Commit to get ID

    for ex in exercises:
        new_log = ExerciseLog(
            exercise_name=ex['name'],
            weight=float(ex['weight']),
            sets=int(ex['sets']),
            reps=int(ex['reps']),
            session=new_session
        )
        db.session.add(new_log)
    
    db.session.commit()
    return jsonify({'status': 'success'})

@app.route('/delete_session/<int:session_id>', methods=['POST'])
@login_required
def delete_session(session_id):
    session = WorkoutSession.query.get_or_404(session_id)
    if session.user_id != current_user.id:
        return jsonify({'status': 'error', 'message': 'Unauthorized'}), 403
    
    db.session.delete(session)
    db.session.commit()
    return jsonify({'status': 'success'})

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        # Update goals
        try:
            t_weight = request.form.get('target_weight')
            w_goal = request.form.get('weekly_workout_goal')
            
            if t_weight:
                current_user.target_weight = float(t_weight)
            if w_goal:
                current_user.weekly_workout_goal = int(w_goal)
                
            # Password change logic (optional, basic)
            new_password = request.form.get('new_password')
            if new_password:
                current_user.password = generate_password_hash(new_password)
                flash('Пароль успешно изменен')
            
            db.session.commit()
            flash('Профиль обновлен')
        except ValueError:
            flash('Ошибка в данных')
            
    return render_template('profile.html', user=current_user)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Simple migration to add new columns if they don't exist
        from sqlalchemy import text
        try:
            with db.engine.connect() as conn:
                conn.execute(text("ALTER TABLE user ADD COLUMN target_weight FLOAT"))
                conn.execute(text("ALTER TABLE user ADD COLUMN weekly_workout_goal INTEGER"))
                print("Added new columns to User table.")
        except Exception as e:
            # Columns likely already exist
            pass
    app.run(debug=True)
