from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from model import db, User, Doctor, Patient, Department, Appointment, Treatment, DoctorAvailability
from config import Config
from datetime import datetime, timedelta, date, time
from functools import wraps
from sqlalchemy import or_, and_

app = Flask(__name__)
app.config.from_object(Config)

# Initialize database
db.init_app(app)


def login_required(f):
    """Decorator to require login for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(role):
    """Decorator to require specific role for routes"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please login to access this page.', 'warning')
                return redirect(url_for('login'))
            if session.get('role') != role:
                flash('You do not have permission to access this page.', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

#initialize the database

def init_db():
    """Initialize database and create admin user"""
    with app.app_context():
        db.create_all()
        
        # Create admin if doesn't exist.
        admin = User.query.filter_by(email='admin@hospital.com').first()
        if not admin:
            admin = User(email='admin@hospital.com', role='admin')
            admin.set_password('admin123')  # Change this password.
            db.session.add(admin)
            db.session.commit()
            print("✅ Admin user created successfully!")
            print("   Email: admin@hospital.com")
            print("   Password: admin123")
        
        # Create sample departments if don't exist.
        departments = ['Cardiology', 'Neurology', 'Orthopedics', 'Pediatrics', 'Dermatology', 
                      'Gynecology', 'Ophthalmology', 'ENT', 'Psychiatry', 'General Medicine']
        for dept_name in departments:
            if not Department.query.filter_by(name=dept_name).first():
                dept = Department(name=dept_name, description=f'{dept_name} Department')
                db.session.add(dept)
        db.session.commit()
        print("✅ Database initialized successfully!")

#Routes
@app.route('/')
def index():
    """Home page"""
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login route for all users"""
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password) and user.is_active:
            session['user_id'] = user.id
            session['role'] = user.role
            session['email'] = user.email
            
            flash(f'Welcome back!', 'success')
            
            # Redirect based on role
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user.role == 'doctor':
                return redirect(url_for('doctor_dashboard'))
            elif user.role == 'patient':
                return redirect(url_for('patient_dashboard'))
        else:
            flash('Invalid email or password', 'danger')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Patient registration"""
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone')
        age = request.form.get('age')
        gender = request.form.get('gender')
        blood_group = request.form.get('blood_group')
        address = request.form.get('address')
        
        # Check if user already exists
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'danger')
            return redirect(url_for('register'))
        
        # Create user
        user = User(email=email, role='patient')
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        
        # Create patient profile
        patient = Patient(
            user_id=user.id,
            name=name,
            phone=phone,
            age=age,
            gender=gender,
            blood_group=blood_group,
            address=address
        )
        db.session.add(patient)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    """Logout route"""
    session.clear()
    flash('You have been logged out successfully', 'info')
    return redirect(url_for('index'))

# Admin Routes

@app.route('/admin/dashboard')
@role_required('admin')
def admin_dashboard():
    """Admin dashboard with statistics"""
    total_doctors = Doctor.query.count()
    total_patients = Patient.query.count()
    total_appointments = Appointment.query.count()
    today_appointments = Appointment.query.filter_by(appointment_date=date.today()).count()
    
    recent_appointments = Appointment.query.order_by(Appointment.created_at.desc()).limit(5).all()
    
    return render_template('admin/dashboard.html',
                         total_doctors=total_doctors,
                         total_patients=total_patients,
                         total_appointments=total_appointments,
                         today_appointments=today_appointments,
                         recent_appointments=recent_appointments)

@app.route('/admin/doctors')
@role_required('admin')
def admin_doctors():
    """View all doctors"""
    doctors = Doctor.query.all()
    return render_template('admin/manage_doctors.html', doctors=doctors)

@app.route('/admin/add_doctor', methods=['GET', 'POST'])
@role_required('admin')
def add_doctor():
    """Add new doctor"""
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        name = request.form.get('name')
        specialization = request.form.get('specialization')
        department_id = request.form.get('department_id')
        phone = request.form.get('phone')
        qualification = request.form.get('qualification')
        experience = request.form.get('experience_years')
        fee = request.form.get('consultation_fee')
        
        # Check if email exists
        if User.query.filter_by(email=email).first():
            flash('Email already exists', 'danger')
            return redirect(url_for('add_doctor'))
        
        # Create user
        user = User(email=email, role='doctor')
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        
        # Create doctor
        doctor = Doctor(
            user_id=user.id,
            name=name,
            specialization=specialization,
            department_id=department_id if department_id else None,
            phone=phone,
            qualification=qualification,
            experience_years=experience,
            consultation_fee=fee
        )
        db.session.add(doctor)
        db.session.commit()
        
        flash('Doctor added successfully!', 'success')
        return redirect(url_for('admin_doctors'))
    
    departments = Department.query.all()
    return render_template('admin/add_doctor.html', departments=departments)

@app.route('/admin/edit_doctor/<int:id>', methods=['GET', 'POST'])
@role_required('admin')
def edit_doctor(id):
    """Edit doctor details"""
    doctor = Doctor.query.get_or_404(id)
    
    if request.method == 'POST':
        doctor.name = request.form.get('name')
        doctor.specialization = request.form.get('specialization')
        doctor.department_id = request.form.get('department_id')
        doctor.phone = request.form.get('phone')
        doctor.qualification = request.form.get('qualification')
        doctor.experience_years = request.form.get('experience_years')
        doctor.consultation_fee = request.form.get('consultation_fee')
        
        db.session.commit()
        flash('Doctor updated successfully!', 'success')
        return redirect(url_for('admin_doctors'))
    
    departments = Department.query.all()
    return render_template('admin/edit_doctor.html', doctor=doctor, departments=departments)

@app.route('/admin/delete_doctor/<int:id>')
@role_required('admin')
def delete_doctor(id):
    """Deactivate doctor"""
    doctor = Doctor.query.get_or_404(id)
    user = User.query.get(doctor.user_id)
    user.is_active = False
    db.session.commit()
    flash('Doctor deactivated successfully!', 'success')
    return redirect(url_for('admin_doctors'))

@app.route('/admin/patients')
@role_required('admin')
def admin_patients():
    """View all patients"""
    patients = Patient.query.all()
    return render_template('admin/manage_patients.html', patients=patients)

@app.route('/admin/appointments')
@role_required('admin')
def admin_appointments():
    """View all appointments"""
    appointments = Appointment.query.order_by(Appointment.appointment_date.desc()).all()
    return render_template('admin/view_appointments.html', appointments=appointments)

@app.route('/admin/search', methods=['GET', 'POST'])
@role_required('admin')
def admin_search():
    """Search functionality"""
    if request.method == 'POST':
        search_type = request.form.get('search_type')
        query = request.form.get('query')
        
        results = {'doctors': [], 'patients': []}
        
        if search_type == 'doctor' or search_type == 'all':
            results['doctors'] = Doctor.query.filter(
                or_(
                    Doctor.name.ilike(f'%{query}%'),
                    Doctor.specialization.ilike(f'%{query}%')
                )
            ).all()
        
        if search_type == 'patient' or search_type == 'all':
            results['patients'] = Patient.query.filter(
                or_(
                    Patient.name.ilike(f'%{query}%'),
                    Patient.phone.ilike(f'%{query}%')
                )
            ).all()
        
        return render_template('admin/search_results.html', results=results, query=query)
    
    return render_template('admin/search.html')

#Doctor Routes

@app.route('/doctor/dashboard')
@role_required('doctor')
def doctor_dashboard():
    """Doctor dashboard"""
    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()
    
    today = date.today()
    today_appointments = Appointment.query.filter_by(
        doctor_id=doctor.id,
        appointment_date=today
    ).all()
    
    upcoming_appointments = Appointment.query.filter(
        Appointment.doctor_id == doctor.id,
        Appointment.appointment_date >= today,
        Appointment.status == 'Booked'
    ).order_by(Appointment.appointment_date).limit(10).all()
    
    total_patients = Patient.query.join(Appointment).filter(
        Appointment.doctor_id == doctor.id
    ).distinct().count()
    
    return render_template('doctor/dashboard.html',
                         doctor=doctor,
                         today_appointments=today_appointments,
                         upcoming_appointments=upcoming_appointments,
                         total_patients=total_patients)

@app.route('/doctor/appointments')
@role_required('doctor')
def doctor_appointments():
    """View all doctor appointments"""
    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()
    appointments = Appointment.query.filter_by(doctor_id=doctor.id).order_by(
        Appointment.appointment_date.desc()
    ).all()
    return render_template('doctor/appointments.html', appointments=appointments)

@app.route('/doctor/complete_appointment/<int:id>', methods=['POST'])
@role_required('doctor')
def complete_appointment(id):
    """Mark appointment as completed"""
    appointment = Appointment.query.get_or_404(id)
    appointment.status = 'Completed'
    db.session.commit()
    flash('Appointment marked as completed', 'success')
    return redirect(url_for('add_treatment', appointment_id=id))

@app.route('/doctor/cancel_appointment/<int:id>')
@role_required('doctor')
def cancel_appointment_doctor(id):
    """Cancel appointment"""
    appointment = Appointment.query.get_or_404(id)
    appointment.status = 'Cancelled'
    db.session.commit()
    flash('Appointment cancelled', 'info')
    return redirect(url_for('doctor_appointments'))

@app.route('/doctor/add_treatment/<int:appointment_id>', methods=['GET', 'POST'])
@role_required('doctor')
def add_treatment(appointment_id):
    """Add treatment details"""
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if request.method == 'POST':
        diagnosis = request.form.get('diagnosis')
        prescription = request.form.get('prescription')
        notes = request.form.get('notes')
        follow_up = request.form.get('follow_up_date')
        
        treatment = Treatment(
            appointment_id=appointment_id,
            diagnosis=diagnosis,
            prescription=prescription,
            notes=notes,
            follow_up_date=datetime.strptime(follow_up, '%Y-%m-%d').date() if follow_up else None
        )
        db.session.add(treatment)
        appointment.status = 'Completed'
        db.session.commit()
        
        flash('Treatment details added successfully!', 'success')
        return redirect(url_for('doctor_appointments'))
    
    return render_template('doctor/add_treatment.html', appointment=appointment)

@app.route('/doctor/patient_history/<int:patient_id>')
@role_required('doctor')
def patient_history(patient_id):
    """View patient history"""
    patient = Patient.query.get_or_404(patient_id)
    appointments = Appointment.query.filter_by(
        patient_id=patient_id,
        status='Completed'
    ).order_by(Appointment.appointment_date.desc()).all()
    
    return render_template('doctor/patient_history.html', patient=patient, appointments=appointments)

@app.route('/doctor/availability', methods=['GET', 'POST'])
@role_required('doctor')
def doctor_availability():
    """Set doctor availability"""
    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()
    
    if request.method == 'POST':
        date_str = request.form.get('date')
        start_time_str = request.form.get('start_time')
        end_time_str = request.form.get('end_time')
        
        availability_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        start = datetime.strptime(start_time_str, '%H:%M').time()
        end = datetime.strptime(end_time_str, '%H:%M').time()
        
        # Check if already exists
        existing = DoctorAvailability.query.filter_by(
            doctor_id=doctor.id,
            date=availability_date,
            start_time=start
        ).first()
        
        if not existing:
            availability = DoctorAvailability(
                doctor_id=doctor.id,
                date=availability_date,
                start_time=start,
                end_time=end
            )
            db.session.add(availability)
            db.session.commit()
            flash('Availability added successfully!', 'success')
        else:
            flash('Availability slot already exists', 'warning')
        
        return redirect(url_for('doctor_availability'))
    
    # Get next 7 days availability
    today = date.today()
    availabilities = DoctorAvailability.query.filter(
        DoctorAvailability.doctor_id == doctor.id,
        DoctorAvailability.date >= today,
        DoctorAvailability.date <= today + timedelta(days=7)
    ).order_by(DoctorAvailability.date).all()
    
    return render_template('doctor/availability.html', availabilities=availabilities)

# ==================== PATIENT ROUTES ====================

@app.route('/patient/dashboard')
@role_required('patient')
def patient_dashboard():
    """Patient dashboard"""
    patient = Patient.query.filter_by(user_id=session['user_id']).first()
    
    departments = Department.query.all()
    
    today = date.today()
    upcoming_appointments = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.appointment_date >= today,
        Appointment.status == 'Booked'
    ).order_by(Appointment.appointment_date).all()
    
    return render_template('patient/dashboard.html',
                         patient=patient,
                         departments=departments,
                         upcoming_appointments=upcoming_appointments)

@app.route('/patient/search_doctors', methods=['GET', 'POST'])
@role_required('patient')
def search_doctors():
    """Search doctors by specialization"""

    departments = Department.query.all()

    if request.method == 'POST':
        specialization = request.form.get('specialization')
        doctors = Doctor.query.join(Department).filter(Department.name == specialization).all()


        return render_template(
            'patient/search_doctors.html',
            doctors=doctors,
            specialization=specialization,
            departments=departments
        )

    return render_template('patient/search_doctors.html', departments=departments)

@app.route('/patient/book_appointment/<int:doctor_id>', methods=['GET', 'POST'])
@role_required('patient')
def book_appointment(doctor_id):
    """Book appointment with doctor"""
    doctor = Doctor.query.get_or_404(doctor_id)
    patient = Patient.query.filter_by(user_id=session['user_id']).first()
    
    if request.method == 'POST':
        appointment_date = request.form.get('appointment_date')
        appointment_time = request.form.get('appointment_time')
        reason = request.form.get('reason')
        
        apt_date = datetime.strptime(appointment_date, '%Y-%m-%d').date()
        apt_time = datetime.strptime(appointment_time, '%H:%M').time()
        
        # Check if slot is available
        existing = Appointment.query.filter_by(
            doctor_id=doctor_id,
            appointment_date=apt_date,
            appointment_time=apt_time
        ).filter(Appointment.status != 'Cancelled').first()
        
        if existing:
            flash('This time slot is already booked. Please choose another time.', 'danger')
            return redirect(url_for('book_appointment', doctor_id=doctor_id))
        
        appointment = Appointment(
            patient_id=patient.id,
            doctor_id=doctor_id,
            appointment_date=apt_date,
            appointment_time=apt_time,
            reason=reason
        )
        db.session.add(appointment)
        db.session.commit()
        
        flash('Appointment booked successfully!', 'success')
        return redirect(url_for('patient_appointments'))
    
    # Get next 7 days availability
    today = date.today()
    availabilities = DoctorAvailability.query.filter(
        DoctorAvailability.doctor_id == doctor_id,
        DoctorAvailability.date >= today,
        DoctorAvailability.date <= today + timedelta(days=7),
        DoctorAvailability.is_available == True
    ).order_by(DoctorAvailability.date).all()
    
    return render_template('patient/book_appointment.html', doctor=doctor, availabilities=availabilities)

@app.route('/patient/appointments')
@role_required('patient')
def patient_appointments():
    """View patient appointments"""
    patient = Patient.query.filter_by(user_id=session['user_id']).first()
    appointments = Appointment.query.filter_by(patient_id=patient.id).order_by(
        Appointment.appointment_date.desc()
    ).all()
    return render_template('patient/my_appointments.html', appointments=appointments)

@app.route('/patient/cancel_appointment/<int:id>')
@role_required('patient')
def cancel_appointment(id):
    """Cancel appointment"""
    appointment = Appointment.query.get_or_404(id)
    patient = Patient.query.filter_by(user_id=session['user_id']).first()
    
    if appointment.patient_id != patient.id:
        flash('Unauthorized action', 'danger')
        return redirect(url_for('patient_appointments'))
    
    appointment.status = 'Cancelled'
    db.session.commit()
    flash('Appointment cancelled successfully', 'info')
    return redirect(url_for('patient_appointments'))

@app.route('/patient/treatment_history')
@role_required('patient')
def treatment_history():
    """View treatment history"""
    patient = Patient.query.filter_by(user_id=session['user_id']).first()
    appointments = Appointment.query.filter_by(
        patient_id=patient.id,
        status='Completed'
    ).order_by(Appointment.appointment_date.desc()).all()
    
    return render_template('patient/treatment_history.html', appointments=appointments)

@app.route('/patient/profile', methods=['GET', 'POST'])
@role_required('patient')
def patient_profile():
    """Edit patient profile"""
    patient = Patient.query.filter_by(user_id=session['user_id']).first()
    
    if request.method == 'POST':
        patient.name = request.form.get('name')
        patient.phone = request.form.get('phone')
        patient.age = request.form.get('age')
        patient.gender = request.form.get('gender')
        patient.blood_group = request.form.get('blood_group')
        patient.address = request.form.get('address')
        patient.emergency_contact = request.form.get('emergency_contact')
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('patient_profile'))
    
    return render_template('patient/profile.html', patient=patient)

# ==================== MAIN ====================

if __name__ == '__main__':
    init_db()
    app.run(debug=True)

