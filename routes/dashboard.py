from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, Expense, Category
from datetime import datetime, timedelta
from sqlalchemy import func, extract

dashboard_blueprint = Blueprint('dashboard', __name__)


@dashboard_blueprint.route('/stats', methods=['GET'])
@login_required
def get_stats():
    """Get dashboard statistics"""
    # Get optional date range
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    # Build base query
    query = Expense.query.filter_by(user_id=current_user.id)
    
    # Apply date filters if provided
    if start_date:
        try:
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(Expense.date >= start_date_obj)
        except ValueError:
            pass
    
    if end_date:
        try:
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(Expense.date <= end_date_obj)
        except ValueError:
            pass
    
    # Calculate total spending
    total_result = db.session.query(func.sum(Expense.amount)).filter_by(user_id=current_user.id)
    if start_date:
        try:
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            total_result = total_result.filter(Expense.date >= start_date_obj)
        except ValueError:
            pass
    if end_date:
        try:
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            total_result = total_result.filter(Expense.date <= end_date_obj)
        except ValueError:
            pass
    
    total_spending = total_result.scalar() or 0
    
    # Get spending by category
    category_stats = db.session.query(
        Category.name,
        Category.icon,
        func.sum(Expense.amount).label('total')
    ).join(Expense).filter(
        Expense.user_id == current_user.id
    )
    
    if start_date:
        try:
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            category_stats = category_stats.filter(Expense.date >= start_date_obj)
        except ValueError:
            pass
    
    if end_date:
        try:
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            category_stats = category_stats.filter(Expense.date <= end_date_obj)
        except ValueError:
            pass
    
    category_stats = category_stats.group_by(Category.id, Category.name, Category.icon).all()
    
    # Get expense count
    expense_count = query.count()
    
    # Get this month's spending
    today = datetime.now().date()
    first_day_month = today.replace(day=1)
    this_month_total = db.session.query(func.sum(Expense.amount)).filter(
        Expense.user_id == current_user.id,
        Expense.date >= first_day_month
    ).scalar() or 0
    
    # Get last month's spending
    if first_day_month.month == 1:
        first_day_last_month = first_day_month.replace(year=first_day_month.year - 1, month=12)
    else:
        first_day_last_month = first_day_month.replace(month=first_day_month.month - 1)
    
    last_month_total = db.session.query(func.sum(Expense.amount)).filter(
        Expense.user_id == current_user.id,
        Expense.date >= first_day_last_month,
        Expense.date < first_day_month
    ).scalar() or 0
    
    return jsonify({
        'total_spending': float(total_spending),
        'expense_count': expense_count,
        'this_month_total': float(this_month_total),
        'last_month_total': float(last_month_total),
        'by_category': [
            {
                'category': name,
                'icon': icon,
                'total': float(total)
            }
            for name, icon, total in category_stats
        ]
    }), 200

