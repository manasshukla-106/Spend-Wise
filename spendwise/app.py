import os
from datetime import datetime, date
import json
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, Response, session
from models import db, Category, Transaction, Budget, User
from database import init_db, seed_initial_data_if_empty, DEFAULT_CATEGORIES
from utils import parse_csv_bank_statement, generate_analytics_summary, export_transactions_to_csv

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'spendwise-secret-key-college-project-2026')
db_path = os.path.join(os.path.dirname(__file__), 'instance', 'spendwise.db')
os.makedirs(os.path.dirname(db_path), exist_ok=True)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', f'sqlite:///{db_path}')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Add custom filter to Jinja2
app.jinja_env.filters['escapejs'] = lambda x: json.dumps(x)

# Initialize database
db.init_app(app)
init_db(app)

# ---------------------------------------------------------------------------
# Template Context Processor (Globals)
# ---------------------------------------------------------------------------
@app.context_processor
def inject_global_data():
    """Inject current month string and date helpers into all templates."""
    today = date.today()
    return {
        'current_year': today.year,
        'current_month_str': today.strftime('%Y-%m'),
        'today_str': today.strftime('%Y-%m-%d'),
        'current_user': _current_user()
    }

# ---------------------------------------------------------------------------
# Authentication Helper
# ---------------------------------------------------------------------------
def _current_user():
    """Return the logged-in User object or None."""
    user_id = session.get('user_id')
    if user_id is None:
        return None
    return User.query.get(user_id)

# ---------------------------------------------------------------------------
# Before Request - Authentication Middleware
# ---------------------------------------------------------------------------
@app.before_request
def before_request():
    """Redirect unauthenticated users to login page for non-API routes."""
    # Allow auth routes and API endpoints without authentication
    excluded_paths = ['/login', '/register', '/logout', '/api/check-auth', '/api/seed-reset', '/static']
    if any(request.path.startswith(p) for p in excluded_paths):
        return
    
    # Redirect unauthenticated users to login
    if _current_user() is None:
        return redirect(url_for('login'))

    # If the user is on the login or register page while logged in, redirect to dashboard
    if request.path in ['/login', '/register']:
        return redirect(url_for('dashboard'))

# ---------------------------------------------------------------------------
# View Routes
# ---------------------------------------------------------------------------

@app.route('/')
def dashboard():
    """Dashboard page showing high-level stats, budget progress, charts & recent transactions."""
    today = date.today()
    current_month_prefix = today.strftime('%Y-%m')

    # Get stats using Pandas utils
    stats = generate_analytics_summary()
    
    # Get recent 8 transactions
    recent_transactions = Transaction.query.order_by(Transaction.date.desc(), Transaction.id.desc()).limit(8).all()
    
    # Get all categories for modal dropdown
    categories = Category.query.order_by(Category.name.asc()).all()

    # Budget Overview calculations
    expense_categories = Category.query.filter_by(type='expense').all()
    budget_overview = []
    
    for cat in expense_categories:
        # Calculate actual spend for current month
        start_month = date(today.year, today.month, 1)
        if today.month == 12:
            next_month = date(today.year + 1, 1, 1)
        else:
            next_month = date(today.year, today.month + 1, 1)
            
        spent = db.session.query(db.func.sum(Transaction.amount))\
            .filter(Transaction.category_id == cat.id, 
                    Transaction.type == 'expense',
                    Transaction.date >= start_month,
                    Transaction.date < next_month).scalar() or 0.0
                    
        limit = cat.budget_limit or 0.0
        percentage = (spent / limit * 100) if limit > 0 else 0.0
        
        # Status determination
        if limit == 0:
            status = 'no_limit'
            badge_class = 'bg-gray-100 text-gray-700'
        elif percentage > 100:
            status = 'over_budget'
            badge_class = 'bg-red-100 text-red-700 font-bold'
        elif percentage >= 80:
            status = 'warning'
            badge_class = 'bg-yellow-100 text-yellow-700 font-semibold'
        else:
            status = 'on_track'
            badge_class = 'bg-emerald-100 text-emerald-700'

        budget_overview.append({
            'category': cat,
            'spent': round(spent, 2),
            'limit': round(limit, 2),
            'remaining': round(limit - spent, 2),
            'percentage': round(min(percentage, 100), 1),
            'raw_percentage': round(percentage, 1),
            'status': status,
            'badge_class': badge_class
        })

    # Sort budget overview by percentage descending
    budget_overview.sort(key=lambda x: x['raw_percentage'], reverse=True)

    return render_template('dashboard.html', 
                           stats=stats, 
                           recent_transactions=recent_transactions,
                           categories=categories,
                           budget_overview=budget_overview)

@app.route('/transactions')
def transactions():
    """All transactions page with filtering, search, pagination & modal forms."""
    categories = Category.query.order_by(Category.name.asc()).all()
    
    # Query parameters
    search_q = request.args.get('q', '').strip()
    cat_id = request.args.get('category_id', type=int)
    tx_type = request.args.get('type', '').strip()
    start_date = request.args.get('start_date', '').strip()
    end_date = request.args.get('end_date', '').strip()
    page = request.args.get('page', 1, type=int)

    query = Transaction.query

    if search_q:
        query = query.filter(Transaction.title.ilike(f"%{search_q}%") | Transaction.notes.ilike(f"%{search_q}%"))
    if cat_id:
        query = query.filter(Transaction.category_id == cat_id)
    if tx_type in ['income', 'expense']:
        query = query.filter(Transaction.type == tx_type)
    if start_date:
        try:
            s_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(Transaction.date >= s_dt)
        except ValueError:
            pass
    if end_date:
        try:
            e_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(Transaction.date <= e_dt)
        except ValueError:
            pass

    # Order by newest first
    query = query.order_by(Transaction.date.desc(), Transaction.id.desc())

    # Pagination
    per_page = 12
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    tx_list = pagination.items

    return render_template('transactions.html',
                           transactions=tx_list,
                           pagination=pagination,
                           categories=categories,
                           search_q=search_q,
                           cat_id=cat_id,
                           tx_type=tx_type,
                           start_date=start_date,
                           end_date=end_date)

@app.route('/transactions/add', methods=['POST'])
def add_transaction():
    """Add a new transaction from modal or page form."""
    try:
        title = request.form.get('title', '').strip()
        amount = float(request.form.get('amount', 0.0))
        tx_type = request.form.get('type', 'expense')
        category_id = int(request.form.get('category_id'))
        date_str = request.form.get('date')
        notes = request.form.get('notes', '').strip()

        if not title or amount <= 0 or not category_id or not date_str:
            flash('Please fill out all required fields with valid values.', 'danger')
            return redirect(request.referrer or url_for('transactions'))

        tx_date = datetime.strptime(date_str, '%Y-%m-%d').date()

        tx = Transaction(
            title=title,
            amount=amount,
            type=tx_type,
            category_id=category_id,
            date=tx_date,
            notes=notes
        )
        db.session.add(tx)
        db.session.commit()
        flash(f'Transaction "{title}" of ₹{amount:.2f} added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding transaction: {str(e)}', 'danger')

    return redirect(request.referrer or url_for('transactions'))

@app.route('/transactions/edit/<int:tx_id>', methods=['POST'])
def edit_transaction(tx_id):
    """Edit an existing transaction."""
    tx = Transaction.query.get_or_404(tx_id)
    try:
        tx.title = request.form.get('title', '').strip()
        tx.amount = float(request.form.get('amount', 0.0))
        tx.type = request.form.get('type', tx.type)
        tx.category_id = int(request.form.get('category_id'))
        date_str = request.form.get('date')
        if date_str:
            tx.date = datetime.strptime(date_str, '%Y-%m-%d').date()
        tx.notes = request.form.get('notes', '').strip()

        db.session.commit()
        flash(f'Transaction #{tx_id} updated successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating transaction: {str(e)}', 'danger')

    return redirect(request.referrer or url_for('transactions'))

@app.route('/transactions/delete/<int:tx_id>', methods=['POST'])
def delete_transaction(tx_id):
    """Delete a transaction."""
    tx = Transaction.query.get_or_404(tx_id)
    try:
        title = tx.title
        db.session.delete(tx)
        db.session.commit()
        flash(f'Transaction "{title}" deleted successfully!', 'info')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting transaction: {str(e)}', 'danger')

    return redirect(request.referrer or url_for('transactions'))

@app.route('/transactions/export')
def export_csv():
    """Export current filtered list of transactions into CSV file using Pandas."""
    query = Transaction.query
    search_q = request.args.get('q', '').strip()
    cat_id = request.args.get('category_id', type=int)
    tx_type = request.args.get('type', '').strip()

    if search_q:
        query = query.filter(Transaction.title.ilike(f"%{search_q}%") | Transaction.notes.ilike(f"%{search_q}%"))
    if cat_id:
        query = query.filter(Transaction.category_id == cat_id)
    if tx_type in ['income', 'expense']:
        query = query.filter(Transaction.type == tx_type)

    transactions = query.order_by(Transaction.date.desc()).all()
    csv_data = export_transactions_to_csv(transactions)

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-disposition": f"attachment; filename=spendwise_export_{date.today().strftime('%Y%m%d')}.csv"}
    )

@app.route('/categories')
def categories():
    """Manage income & expense categories and set default budget limits."""
    expense_categories = Category.query.filter_by(type='expense').order_by(Category.name.asc()).all()
    income_categories = Category.query.filter_by(type='income').order_by(Category.name.asc()).all()
    return render_template('categories.html', 
                           expense_categories=expense_categories, 
                           income_categories=income_categories)

@app.route('/categories/add', methods=['POST'])
def add_category():
    """Add a new custom category."""
    try:
        name = request.form.get('name', '').strip()
        cat_type = request.form.get('type', 'expense')
        color = request.form.get('color', '#3b82f6')
        icon = request.form.get('icon', 'fa-folder')
        budget_limit = float(request.form.get('budget_limit', 0.0))

        if not name:
            flash('Category name cannot be empty.', 'danger')
            return redirect(url_for('categories'))

        existing = Category.query.filter(db.func.lower(Category.name) == db.func.lower(name)).first()
        if existing:
            flash(f'Category "{name}" already exists!', 'warning')
            return redirect(url_for('categories'))

        cat = Category(
            name=name,
            type=cat_type,
            color=color,
            icon=icon,
            budget_limit=budget_limit
        )
        db.session.add(cat)
        db.session.commit()
        flash(f'Category "{name}" created successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating category: {str(e)}', 'danger')

    return redirect(url_for('categories'))

@app.route('/categories/edit/<int:cat_id>', methods=['POST'])
def edit_category(cat_id):
    """Edit existing category."""
    cat = Category.query.get_or_404(cat_id)
    try:
        cat.name = request.form.get('name', '').strip()
        cat.type = request.form.get('type', cat.type)
        cat.color = request.form.get('color', cat.color)
        cat.icon = request.form.get('icon', cat.icon)
        cat.budget_limit = float(request.form.get('budget_limit', cat.budget_limit))

        db.session.commit()
        flash(f'Category "{cat.name}" updated!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating category: {str(e)}', 'danger')

    return redirect(url_for('categories'))

@app.route('/categories/delete/<int:cat_id>', methods=['POST'])
def delete_category(cat_id):
    """Delete a category if it has no transactions."""
    cat = Category.query.get_or_404(cat_id)
    tx_count = Transaction.query.filter_by(category_id=cat.id).count()
    if tx_count > 0:
        flash(f'Cannot delete category "{cat.name}" because it has {tx_count} transaction(s) assigned to it.', 'danger')
        return redirect(url_for('categories'))
        
    try:
        name = cat.name
        db.session.delete(cat)
        db.session.commit()
        flash(f'Category "{name}" deleted successfully.', 'info')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting category: {str(e)}', 'danger')

    return redirect(url_for('categories'))

@app.route('/budgets')
def budgets():
    """Monthly budget tracking & variance page."""
    today = date.today()
    expense_categories = Category.query.filter_by(type='expense').order_by(Category.name.asc()).all()
    
    start_month = date(today.year, today.month, 1)
    if today.month == 12:
        next_month = date(today.year + 1, 1, 1)
    else:
        next_month = date(today.year, today.month + 1, 1)

    budget_cards = []
    total_budgeted = 0.0
    total_spent = 0.0

    for cat in expense_categories:
        spent = db.session.query(db.func.sum(Transaction.amount))\
            .filter(Transaction.category_id == cat.id,
                    Transaction.type == 'expense',
                    Transaction.date >= start_month,
                    Transaction.date < next_month).scalar() or 0.0
                    
        limit = cat.budget_limit or 0.0
        total_budgeted += limit
        total_spent += spent
        
        pct = (spent / limit * 100) if limit > 0 else 0.0
        
        budget_cards.append({
            'category': cat,
            'spent': round(spent, 2),
            'limit': round(limit, 2),
            'remaining': round(limit - spent, 2),
            'percentage': round(min(pct, 100), 1),
            'raw_percentage': round(pct, 1)
        })

    return render_template('budgets.html',
                           budget_cards=budget_cards,
                           total_budgeted=round(total_budgeted, 2),
                           total_spent=round(total_spent, 2),
                           total_remaining=round(total_budgeted - total_spent, 2))

@app.route('/budgets/update', methods=['POST'])
def update_budget():
    """Bulk update category budget limits."""
    try:
        for key, val in request.form.items():
            if key.startswith('budget_limit_'):
                cat_id = int(key.replace('budget_limit_', ''))
                cat = Category.query.get(cat_id)
                if cat:
                    cat.budget_limit = float(val) if val else 0.0
        db.session.commit()
        flash('Budget limits updated successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating budgets: {str(e)}', 'danger')

    return redirect(url_for('budgets'))

@app.route('/analytics')
def analytics():
    """Deep analytics page powered by Pandas."""
    stats = generate_analytics_summary()
    return render_template('analytics.html', stats=stats)

@app.route('/import-csv', methods=['GET', 'POST'])
def import_csv():
    """Upload and process bank statement CSV files using Pandas."""
    if request.method == 'GET':
        categories = Category.query.order_by(Category.name.asc()).all()
        return render_template('import_csv.html', categories=categories)

    if 'csv_file' not in request.files:
        flash('No file uploaded.', 'danger')
        return redirect(url_for('import_csv'))

    file = request.files['csv_file']
    if file.filename == '':
        flash('No file selected.', 'warning')
        return redirect(url_for('import_csv'))

    if not file.filename.endswith('.csv'):
        flash('Please upload a valid .csv file.', 'danger')
        return redirect(url_for('import_csv'))

    default_cat_id = request.form.get('default_category_id', type=int)

    # Use Pandas helper in utils.py
    result = parse_csv_bank_statement(file.stream, default_category_id=default_cat_id)

    if not result['success']:
        flash(f"CSV Parsing Error: {result['error']}", 'danger')
        return redirect(url_for('import_csv'))

    rows = result['data']
    count = 0
    try:
        for r in rows:
            tx = Transaction(
                title=r['title'],
                amount=r['amount'],
                type=r['type'],
                category_id=r['category_id'],
                date=datetime.strptime(r['date'], '%Y-%m-%d').date(),
                notes=r['notes']
            )
            db.session.add(tx)
            count += 1
        db.session.commit()
        flash(f"Successfully imported {count} transactions from CSV! (Total Income: ₹{result['total_income']:.2f}, Total Expense: ₹{result['total_expense']:.2f})", 'success')
    except Exception as e:
        db.session.rollback()
        flash(f"Error saving imported transactions: {str(e)}", 'danger')

    return redirect(url_for('transactions'))


# ---------------------------------------------------------------------------
# API Routes (for AJAX & Chart.js)
# ---------------------------------------------------------------------------

@app.route('/api/chart-data')
def chart_data():
    """Returns JSON payload formatted for Chart.js rendering."""
    stats = generate_analytics_summary()
    
    # 1. Doughnut chart: Expense distribution by category
    category_labels = [c['name'] for c in stats['category_breakdown']]
    category_values = [c['total'] for c in stats['category_breakdown']]
    category_colors = [c['color'] for c in stats['category_breakdown']]
    
    # 2. Line/Bar chart: Monthly trend (Income vs Expense)
    monthly_labels = [m['month'] for m in stats['monthly_trends']]
    monthly_income = [m['income'] for m in stats['monthly_trends']]
    monthly_expense = [m['expense'] for m in stats['monthly_trends']]

    return jsonify({
        'categories': {
            'labels': category_labels,
            'values': category_values,
            'colors': category_colors
        },
        'trends': {
            'labels': monthly_labels,
            'income': monthly_income,
            'expense': monthly_expense
        }
    })

@app.route('/api/budget-data')
def budget_data():
    """Returns JSON payload for budget vs actual spending charts."""
    today = date.today()
    start_month = date(today.year, today.month, 1)
    if today.month == 12:
        next_month = date(today.year + 1, 1, 1)
    else:
        next_month = date(today.year, today.month + 1, 1)

    categories = Category.query.filter_by(type='expense').order_by(Category.name.asc()).all()
    labels = []
    budget_limits = []
    actual_spent = []

    for cat in categories:
        spent = db.session.query(db.func.sum(Transaction.amount))\
            .filter(Transaction.category_id == cat.id,
                    Transaction.type == 'expense',
                    Transaction.date >= start_month,
                    Transaction.date < next_month).scalar() or 0.0
                    
        label_list = labels if 'labels' in locals() else [] # safe check
        labels.append(cat.name)
        budget_limits.append(cat.budget_limit or 0.0)
        actual_spent.append(round(spent, 2))

    return jsonify({
        'labels': labels,
        'budgets': budget_limits,
        'spent': actual_spent
    })

@app.route('/api/seed-reset', methods=['POST'])
def seed_reset():
    """Re-seed sample data endpoint for testing/demonstration."""
    try:
        Transaction.query.delete()
        Budget.query.delete()
        Category.query.delete()
        db.session.commit()
        seed_initial_data_if_empty()
        return jsonify({'success': True, 'message': 'Database re-seeded with realistic sample data.'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500


# ---------------------------------------------------------------------------
# Auth Routes
# ---------------------------------------------------------------------------

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login page."""
    # If already logged in, redirect to dashboard
    if _current_user() is not None:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        if not email or not password:
            flash('Please enter both email and password.', 'warning')
            return redirect(url_for('login'))

        user = User.query.filter_by(email=email).first()
        if user is None or not user.check_password(password):
            flash('Invalid email or password.', 'danger')
            return redirect(url_for('login'))

        session['user_id'] = user.id
        flash(f'Welcome back, {user.name}!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration page."""
    # If already logged in, redirect to dashboard
    if _current_user() is not None:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()

        if not name or not email or not password or not confirm_password:
            flash('Please fill in all fields (name, email, password, confirm password).', 'warning')
            return redirect(url_for('register'))

        if password != confirm_password:
            flash('Passwords do not match. Please try again.', 'danger')
            return redirect(url_for('register'))

        # Check if user already exists
        existing = User.query.filter(db.func.lower(User.email) == db.func.lower(email)).first()
        if existing:
            flash(f'An account with email "{email}" already exists!', 'warning')
            return redirect(url_for('register'))

        user = User(name=name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/logout')
def logout():
    """User logout."""
    session.pop('user_id', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('dashboard'))


@app.route('/api/check-auth')
def check_auth():
    """API endpoint to check if user is logged in."""
    user = _current_user()
    if user is not None:
        return jsonify({'logged_in': True, 'user': user.to_dict()})
    return jsonify({'logged_in': False})


if __name__ == '__main__':
    app.run(debug=True, port=5000)
