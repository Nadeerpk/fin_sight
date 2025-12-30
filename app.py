from flask import Flask, render_template, send_from_directory
from flask_cors import CORS
from flask_login import LoginManager
from models import db, User, Category
from routes.receipts import receipts_blueprint
from routes.expenses import expenses_blueprint
from routes.auth import auth_blueprint
from routes.dashboard import dashboard_blueprint
from routes.budgets import budgets_blueprint
from routes.analytics import analytics_blueprint
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///fin_sight.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

CORS(app)
db.init_app(app)

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Register blueprints
app.register_blueprint(auth_blueprint, url_prefix='/api/auth')
app.register_blueprint(expenses_blueprint, url_prefix='/api/expenses')
app.register_blueprint(receipts_blueprint, url_prefix='/api/receipts')
app.register_blueprint(dashboard_blueprint, url_prefix='/api/dashboard')
app.register_blueprint(budgets_blueprint, url_prefix='/api/budgets')
app.register_blueprint(analytics_blueprint, url_prefix='/api/analytics')

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded receipt images"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

def init_db():
    """Initialize database and create default categories"""
    with app.app_context():
        db.create_all()
        
        # Create default categories if they don't exist
        default_categories = [
            {'name': 'Food', 'icon': '🍔'},
            {'name': 'Transport', 'icon': '🚗'},
            {'name': 'Entertainment', 'icon': '🎬'},
            {'name': 'Bills', 'icon': '💳'},
            {'name': 'Shopping', 'icon': '🛍️'},
            {'name': 'Healthcare', 'icon': '🏥'},
            {'name': 'Education', 'icon': '📚'},
            {'name': 'Other', 'icon': '📦'}
        ]
        
        for cat_data in default_categories:
            if not Category.query.filter_by(name=cat_data['name']).first():
                category = Category(name=cat_data['name'], icon=cat_data['icon'])
                db.session.add(category)
        
        db.session.commit()

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
