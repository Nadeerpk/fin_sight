from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, Budget, Category, Expense
from datetime import datetime
from sqlalchemy import func, and_

budgets_blueprint = Blueprint('budgets', __name__)


@budgets_blueprint.route('/', methods=['GET'])
@login_required
def get_budgets():
    """Get budgets for current user"""
    month = request.args.get('month', type=int)
    year = request.args.get('year', type=int)
    
    # Default to current month/year if not specified
    if not month or not year:
        now = datetime.now()
        month = month or now.month
        year = year or now.year
    
    query = Budget.query.filter_by(user_id=current_user.id, month=month, year=year)
    budgets = query.all()
    
    # Calculate spending for each budget
    budgets_with_spending = []
    for budget in budgets:
        spending = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == current_user.id,
            Expense.category_id == budget.category_id,
            func.extract('month', Expense.date) == month,
            func.extract('year', Expense.date) == year
        ).scalar() or 0
        
        budget_dict = budget.to_dict()
        budget_dict['spending'] = float(spending)
        budget_dict['remaining'] = float(budget.amount) - float(spending)
        budget_dict['percentage_used'] = (float(spending) / float(budget.amount) * 100) if float(budget.amount) > 0 else 0
        budgets_with_spending.append(budget_dict)
    
    return jsonify({'budgets': budgets_with_spending}), 200


@budgets_blueprint.route('/', methods=['POST'])
@login_required
def create_budget():
    """Create or update a budget"""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    category_id = data.get('category_id')
    amount = data.get('amount')
    month = data.get('month')
    year = data.get('year')
    
    if not all([category_id, amount, month, year]):
        return jsonify({'error': 'category_id, amount, month, and year are required'}), 400
    
    # Validate category
    category = Category.query.get(category_id)
    if not category:
        return jsonify({'error': 'Invalid category_id'}), 400
    
    # Validate month/year
    if not (1 <= month <= 12):
        return jsonify({'error': 'Month must be between 1 and 12'}), 400
    
    if amount <= 0:
        return jsonify({'error': 'Amount must be positive'}), 400
    
    # Check if budget already exists
    existing_budget = Budget.query.filter_by(
        user_id=current_user.id,
        category_id=category_id,
        month=month,
        year=year
    ).first()
    
    if existing_budget:
        # Update existing budget
        existing_budget.amount = amount
        existing_budget.updated_at = datetime.utcnow()
        budget = existing_budget
    else:
        # Create new budget
        budget = Budget(
            user_id=current_user.id,
            category_id=category_id,
            amount=amount,
            month=month,
            year=year
        )
        db.session.add(budget)
    
    try:
        db.session.commit()
        
        # Calculate spending
        spending = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == current_user.id,
            Expense.category_id == category_id,
            func.extract('month', Expense.date) == month,
            func.extract('year', Expense.date) == year
        ).scalar() or 0
        
        budget_dict = budget.to_dict()
        budget_dict['spending'] = float(spending)
        budget_dict['remaining'] = float(budget.amount) - float(spending)
        budget_dict['percentage_used'] = (float(spending) / float(budget.amount) * 100) if float(budget.amount) > 0 else 0
        
        return jsonify({
            'message': 'Budget saved successfully',
            'budget': budget_dict
        }), 201 if not existing_budget else 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to save budget: {str(e)}'}), 500


@budgets_blueprint.route('/<int:budget_id>', methods=['DELETE'])
@login_required
def delete_budget(budget_id):
    """Delete a budget"""
    budget = Budget.query.filter_by(id=budget_id, user_id=current_user.id).first()
    
    if not budget:
        return jsonify({'error': 'Budget not found'}), 404
    
    try:
        db.session.delete(budget)
        db.session.commit()
        return jsonify({'message': 'Budget deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to delete budget: {str(e)}'}), 500

