from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, Expense, Category, Budget
from datetime import datetime, timedelta
from sqlalchemy import func, extract, and_
from collections import defaultdict

analytics_blueprint = Blueprint('analytics', __name__)


@analytics_blueprint.route('/trends', methods=['GET'])
@login_required
def get_trends():
    """Get spending trends data for visualization"""
    period = request.args.get('period', 'monthly')  # monthly, yearly, weekly
    category_id = request.args.get('category_id', type=int)
    months = request.args.get('months', 6, type=int)  # Number of months to look back
    
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=months * 30)
    
    # Build query
    query = Expense.query.filter(
        Expense.user_id == current_user.id,
        Expense.date >= start_date,
        Expense.date <= end_date
    )
    
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    expenses = query.all()
    
    if period == 'monthly':
        # Group by month
        monthly_data = defaultdict(float)
        for expense in expenses:
            key = f"{expense.date.year}-{expense.date.month:02d}"
            monthly_data[key] += float(expense.amount)
        
        # Sort and format
        trends = [
            {'period': period, 'amount': amount}
            for period, amount in sorted(monthly_data.items())
        ]
    
    elif period == 'yearly':
        # Group by year
        yearly_data = defaultdict(float)
        for expense in expenses:
            key = str(expense.date.year)
            yearly_data[key] += float(expense.amount)
        
        trends = [
            {'period': period, 'amount': amount}
            for period, amount in sorted(yearly_data.items())
        ]
    
    elif period == 'weekly':
        # Group by week
        weekly_data = defaultdict(float)
        for expense in expenses:
            # Get week number
            week_start = expense.date - timedelta(days=expense.date.weekday())
            key = week_start.isoformat()
            weekly_data[key] += float(expense.amount)
        
        trends = [
            {'period': period, 'amount': amount}
            for period, amount in sorted(weekly_data.items())
        ]
    
    else:
        trends = []
    
    return jsonify({'trends': trends}), 200


@analytics_blueprint.route('/category-breakdown', methods=['GET'])
@login_required
def get_category_breakdown():
    """Get spending breakdown by category"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = db.session.query(
        Category.name,
        Category.icon,
        func.sum(Expense.amount).label('total')
    ).join(Expense).filter(
        Expense.user_id == current_user.id
    )
    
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
    
    results = query.group_by(Category.id, Category.name, Category.icon).all()
    
    breakdown = [
        {
            'category': name,
            'icon': icon,
            'amount': float(total),
            'percentage': 0  # Will be calculated on frontend
        }
        for name, icon, total in results
    ]
    
    # Calculate percentages
    total_amount = sum(item['amount'] for item in breakdown)
    if total_amount > 0:
        for item in breakdown:
            item['percentage'] = (item['amount'] / total_amount) * 100
    
    return jsonify({'breakdown': breakdown}), 200


@analytics_blueprint.route('/insights', methods=['GET'])
@login_required
def get_insights():
    """Generate spending insights and comparisons"""
    insights = []
    
    now = datetime.now()
    current_month_start = now.replace(day=1).date()
    
    # Previous month
    if now.month == 1:
        prev_month_start = now.replace(year=now.year - 1, month=12, day=1).date()
    else:
        prev_month_start = now.replace(month=now.month - 1, day=1).date()
    
    prev_month_end = current_month_start - timedelta(days=1)
    
    # Current month spending
    current_month_total = db.session.query(func.sum(Expense.amount)).filter(
        Expense.user_id == current_user.id,
        Expense.date >= current_month_start
    ).scalar() or 0
    
    # Previous month spending
    prev_month_total = db.session.query(func.sum(Expense.amount)).filter(
        Expense.user_id == current_user.id,
        Expense.date >= prev_month_start,
        Expense.date < current_month_start
    ).scalar() or 0
    
    # Month-over-month comparison
    if prev_month_total > 0:
        change_percent = ((current_month_total - prev_month_total) / prev_month_total) * 100
        if abs(change_percent) > 5:  # Only show if change is significant
            if change_percent > 0:
                insights.append({
                    'type': 'increase',
                    'message': f'You spent {abs(change_percent):.1f}% more this month compared to last month',
                    'value': change_percent
                })
            else:
                insights.append({
                    'type': 'decrease',
                    'message': f'You spent {abs(change_percent):.1f}% less this month compared to last month',
                    'value': change_percent
                })
    
    # Category comparisons
    current_categories = db.session.query(
        Category.name,
        func.sum(Expense.amount).label('total')
    ).join(Expense).filter(
        Expense.user_id == current_user.id,
        Expense.date >= current_month_start
    ).group_by(Category.id, Category.name).all()
    
    prev_categories = db.session.query(
        Category.name,
        func.sum(Expense.amount).label('total')
    ).join(Expense).filter(
        Expense.user_id == current_user.id,
        Expense.date >= prev_month_start,
        Expense.date < current_month_start
    ).group_by(Category.id, Category.name).all()
    
    prev_cat_dict = {name: float(total) for name, total in prev_categories}
    
    for cat_name, cat_total in current_categories:
        cat_total_float = float(cat_total)
        prev_total = prev_cat_dict.get(cat_name, 0)
        
        if prev_total > 0 and cat_total_float > 0:
            change = ((cat_total_float - prev_total) / prev_total) * 100
            if abs(change) > 20:  # 20% threshold for category insights
                if change > 0:
                    insights.append({
                        'type': 'category_increase',
                        'message': f'You spent {abs(change):.0f}% more on {cat_name} this month',
                        'category': cat_name,
                        'value': change
                    })
                else:
                    insights.append({
                        'type': 'category_decrease',
                        'message': f'You spent {abs(change):.0f}% less on {cat_name} this month',
                        'category': cat_name,
                        'value': change
                    })
    
    # Budget alerts
    current_month = now.month
    current_year = now.year
    budgets = Budget.query.filter_by(
        user_id=current_user.id,
        month=current_month,
        year=current_year
    ).all()
    
    for budget in budgets:
        spending = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == current_user.id,
            Expense.category_id == budget.category_id,
            func.extract('month', Expense.date) == current_month,
            func.extract('year', Expense.date) == current_year
        ).scalar() or 0
        
        percentage = (float(spending) / float(budget.amount) * 100) if float(budget.amount) > 0 else 0
        
        if percentage >= 100:
            insights.append({
                'type': 'budget_exceeded',
                'message': f'You\'ve exceeded your {budget.category.name} budget for this month',
                'category': budget.category.name,
                'percentage': percentage
            })
        elif percentage >= 80:
            insights.append({
                'type': 'budget_warning',
                'message': f'You\'ve used {percentage:.0f}% of your {budget.category.name} budget',
                'category': budget.category.name,
                'percentage': percentage
            })
    
    return jsonify({'insights': insights}), 200


@analytics_blueprint.route('/recurring', methods=['GET'])
@login_required
def get_recurring_expenses():
    """Detect and return recurring expenses"""
    # Get all expenses
    expenses = Expense.query.filter_by(user_id=current_user.id).order_by(Expense.date.desc()).all()
    
    # Group by merchant and similar amounts
    merchant_groups = defaultdict(list)
    
    for expense in expenses:
        if expense.merchant:
            merchant_groups[expense.merchant.lower().strip()].append(expense)
    
    recurring_expenses = []
    
    for merchant, expense_list in merchant_groups.items():
        if len(expense_list) < 2:
            continue
        
        # Sort by date
        expense_list.sort(key=lambda x: x.date)
        
        # Check if amounts are similar (within 10%)
        amounts = [float(e.amount) for e in expense_list]
        avg_amount = sum(amounts) / len(amounts)
        
        similar_amounts = all(
            abs(amount - avg_amount) / avg_amount < 0.1
            for amount in amounts
        )
        
        if not similar_amounts:
            continue
        
        # Check if dates are regular (monthly pattern)
        if len(expense_list) >= 3:
            dates = [e.date for e in expense_list]
            intervals = []
            
            for i in range(len(dates) - 1):
                delta = (dates[i] - dates[i + 1]).days
                intervals.append(delta)
            
            # Check if intervals are roughly monthly (25-35 days)
            avg_interval = sum(intervals) / len(intervals)
            is_monthly = all(25 <= interval <= 35 for interval in intervals)
            
            if is_monthly:
                recurring_expenses.append({
                    'merchant': expense_list[0].merchant,
                    'average_amount': avg_amount,
                    'frequency': 'monthly',
                    'last_date': expense_list[0].date.isoformat(),
                    'count': len(expense_list),
                    'category': expense_list[0].category.name if expense_list[0].category else None,
                    'category_id': expense_list[0].category_id
                })
    
    return jsonify({'recurring_expenses': recurring_expenses}), 200

