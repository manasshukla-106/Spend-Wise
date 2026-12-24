from models import db, Category, Transaction, Budget
from datetime import datetime, date, timedelta
import random

DEFAULT_CATEGORIES = [
    # Expenses
    {"name": "Food & Dining", "type": "expense", "color": "#ef4444", "icon": "fa-utensils", "budget_limit": 500.0},
    {"name": "Shopping", "type": "expense", "color": "#ec4899", "icon": "fa-shopping-bag", "budget_limit": 300.0},
    {"name": "Housing & Rent", "type": "expense", "color": "#8b5cf6", "icon": "fa-house", "budget_limit": 1200.0},
    {"name": "Utilities & Bills", "type": "expense", "color": "#6366f1", "icon": "fa-bolt", "budget_limit": 250.0},
    {"name": "Transportation", "type": "expense", "color": "#3b82f6", "icon": "fa-car", "budget_limit": 200.0},
    {"name": "Entertainment", "type": "expense", "color": "#06b6d4", "icon": "fa-gamepad", "budget_limit": 150.0},
    {"name": "Healthcare & Medical", "type": "expense", "color": "#10b981", "icon": "fa-heart-pulse", "budget_limit": 200.0},
    {"name": "Education & Books", "type": "expense", "color": "#f59e0b", "icon": "fa-graduation-cap", "budget_limit": 100.0},
    {"name": "Miscellaneous", "type": "expense", "color": "#6b7280", "icon": "fa-ellipsis-h", "budget_limit": 150.0},
    
    # Income
    {"name": "Salary & Wages", "type": "income", "color": "#10b981", "icon": "fa-wallet", "budget_limit": 0.0},
    {"name": "Freelance & Consulting", "type": "income", "color": "#3b82f6", "icon": "fa-laptop-code", "budget_limit": 0.0},
    {"name": "Investments & Dividends", "type": "income", "color": "#8b5cf6", "icon": "fa-chart-line", "budget_limit": 0.0},
    {"name": "Gifts & Cash Back", "type": "income", "color": "#f59e0b", "icon": "fa-gift", "budget_limit": 0.0}
]

def init_db(app):
    with app.app_context():
        db.create_all()
        seed_initial_data_if_empty()

def seed_initial_data_if_empty():
    # Keep the logic for creating the initial database,
    # but comment out or remove the lines that add Transactions and Budgets
    # if you want a totally clean start.
    
    if Category.query.first() is not None:
        return  # Database already seeded

    print("Seeding initial categories...")
    
    # 1. Add Default Categories
    for cat_data in DEFAULT_CATEGORIES:
        # Override budget_limit to 0.0 for initial setup
        cat_data['budget_limit'] = 0.0
        category = Category(**cat_data)
        db.session.add(category)

    db.session.commit()
    print("Categories seeded. Transactions and Budgets left empty.")
