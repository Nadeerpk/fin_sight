from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, Expense, Category
from datetime import datetime
from sqlalchemy import and_, func
from utils.ml_categorizer import predict_category, retrain_user_model

expenses_blueprint = Blueprint('expenses', __name__)


@expenses_blueprint.route('/', methods=['GET'])
@login_required
def get_expenses():
    """Get all expenses for the current user with optional filtering"""
    # Get query parameters
    category_id = request.args.get('category_id', type=int)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    
    # Build query
    query = Expense.query.filter_by(user_id=current_user.id)
    
    # Apply filters
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    if start_date:
        try:
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(Expense.date >= start_date_obj)
        except ValueError:
            return jsonify({'error': 'Invalid start_date format. Use YYYY-MM-DD'}), 400
    
    if end_date:
        try:
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(Expense.date <= end_date_obj)
        except ValueError:
            return jsonify({'error': 'Invalid end_date format. Use YYYY-MM-DD'}), 400
    
    # Order by date (newest first)
    query = query.order_by(Expense.date.desc(), Expense.created_at.desc())
    
    # Pagination
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'expenses': [expense.to_dict() for expense in pagination.items],
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': pagination.total,
            'pages': pagination.pages
        }
    }), 200


@expenses_blueprint.route('/<int:expense_id>', methods=['GET'])
@login_required
def get_expense(expense_id):
    """Get a specific expense"""
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first()
    
    if not expense:
        return jsonify({'error': 'Expense not found'}), 404
    
    return jsonify(expense.to_dict()), 200


@expenses_blueprint.route('/', methods=['POST'])
@login_required
def create_expense():
    """Create a new expense"""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Validate required fields
    amount = data.get('amount')
    category_id = data.get('category_id')
    date = data.get('date')
    
    if not amount or not category_id or not date:
        return jsonify({'error': 'Amount, category_id, and date are required'}), 400
    
    # Validate category exists
    category = Category.query.get(category_id)
    if not category:
        return jsonify({'error': 'Invalid category_id'}), 400
    
    # Parse date
    try:
        date_obj = datetime.strptime(date, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
    
    # Validate amount
    try:
        amount_float = float(amount)
        if amount_float <= 0:
            return jsonify({'error': 'Amount must be positive'}), 400
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid amount'}), 400
    
    # Create expense
    try:
        expense = Expense(
            user_id=current_user.id,
            category_id=category_id,
            amount=amount_float,
            description=data.get('description', '').strip(),
            merchant=data.get('merchant', '').strip(),
            date=date_obj
        )
        
        db.session.add(expense)
        db.session.commit()
        
        # Train or retrain ML model when user has enough expenses
        expense_count = Expense.query.filter_by(user_id=current_user.id).count()
        
        # Train model if:
        # 1. User has exactly 5 expenses (first time training)
        # 2. User has 10+ expenses and it's a multiple of 10 (periodic retraining)
        if expense_count % 5 == 0:
            try:
                retrain_user_model(current_user.id, db.session, Expense, Category)
            except Exception as e:
                print(f"Model retraining failed: {e}")
        
        return jsonify({
            'message': 'Expense created successfully',
            'expense': expense.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to create expense: {str(e)}'}), 500


@expenses_blueprint.route('/<int:expense_id>', methods=['PUT'])
@login_required
def update_expense(expense_id):
    """Update an existing expense"""
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first()
    
    if not expense:
        return jsonify({'error': 'Expense not found'}), 404
    
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Update fields
    if 'amount' in data:
        try:
            amount_float = float(data['amount'])
            if amount_float <= 0:
                return jsonify({'error': 'Amount must be positive'}), 400
            expense.amount = amount_float
        except (ValueError, TypeError):
            return jsonify({'error': 'Invalid amount'}), 400
    
    if 'category_id' in data:
        category = Category.query.get(data['category_id'])
        if not category:
            return jsonify({'error': 'Invalid category_id'}), 400
        expense.category_id = data['category_id']
    
    if 'date' in data:
        try:
            expense.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
    
    if 'description' in data:
        expense.description = data['description'].strip()
    
    if 'merchant' in data:
        expense.merchant = data['merchant'].strip()
    
    try:
        db.session.commit()
        return jsonify({
            'message': 'Expense updated successfully',
            'expense': expense.to_dict()
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to update expense: {str(e)}'}), 500


@expenses_blueprint.route('/<int:expense_id>', methods=['DELETE'])
@login_required
def delete_expense(expense_id):
    """Delete an expense"""
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first()
    
    if not expense:
        return jsonify({'error': 'Expense not found'}), 404
    
    try:
        db.session.delete(expense)
        db.session.commit()
        return jsonify({'message': 'Expense deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to delete expense: {str(e)}'}), 500


@expenses_blueprint.route('/categories', methods=['GET'])
@login_required
def get_categories():
    """Get all expense categories"""
    categories = Category.query.all()
    return jsonify({
        'categories': [
            {
                'id': cat.id,
                'name': cat.name,
                'icon': cat.icon
            }
            for cat in categories
        ]
    }), 200


@expenses_blueprint.route('/predict-category', methods=['POST'])
@login_required
def predict_category_route():
    """Predict category for a new expense using ML"""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    merchant = data.get('merchant', '').strip()
    description = data.get('description', '').strip()
    
    if not merchant and not description:
        return jsonify({'error': 'Merchant or description required'}), 400
    
    # Try to predict, with auto-training if model doesn't exist
    prediction = predict_category(
        current_user.id, 
        merchant, 
        description,
        db_session=db.session,
        Expense=Expense,
        Category=Category
    )
    
    if prediction:
        return jsonify({
            'predicted_category_id': prediction['category_id'],
            'confidence': prediction['confidence']
        }), 200
    else:
        # Check if user has enough expenses to train
        expense_count = Expense.query.filter_by(user_id=current_user.id).count()
        if expense_count < 5:
            return jsonify({
                'message': f'Add {5 - expense_count} more expenses to enable auto-categorization'
            }), 200
        else:
            return jsonify({
                'message': 'No prediction available. Low confidence or model needs retraining.'
            }), 200

