import os
from app import app
from database import init_db
from models import Category, User, Transaction, Budget

with app.app_context():
    init_db(app)
    print("DB initialized properly.")
    print("Categories:", Category.query.all())
    print("Users:", User.query.all())
    print("Transactions:", Transaction.query.all())
    print("Budgets:", Budget.query.all())
