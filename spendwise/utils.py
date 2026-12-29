import pandas as pd
import numpy as np
import io
from datetime import datetime, date
from models import db, Category, Transaction

def parse_csv_bank_statement(file_stream, default_category_id=None):
    """
    Uses Pandas to read, clean, and standardize bank statement CSV files.
    Returns: dict with 'success', 'data' (list of dicts ready for insertion), and 'errors' or 'message'.
    """
    try:
        # Read CSV into Pandas DataFrame
        df = pd.read_csv(file_stream)
        
        if df.empty:
            return {"success": False, "error": "Uploaded CSV file is empty."}
        
        # Normalize column names (lowercase, strip whitespace, remove special chars)
        df.columns = [str(c).strip().lower().replace('_', ' ').replace('-', ' ') for c in df.columns]
        
        # Identify columns dynamically
        col_map = {}
        for col in df.columns:
            if any(k in col for k in ['date', 'txn date', 'transaction date', 'time']):
                col_map['date'] = col
            elif any(k in col for k in ['desc', 'description', 'title', 'payee', 'name', 'memo', 'details']):
                col_map['title'] = col
            elif any(k in col for k in ['amount', 'value', 'price', 'sum', 'debit/credit']):
                col_map['amount'] = col
            elif any(k in col for k in ['category', 'cat']):
                col_map['category'] = col
            elif any(k in col for k in ['type', 'transaction type', 'flow']):
                col_map['type'] = col
        
        if 'title' not in col_map or 'amount' not in col_map:
            return {
                "success": False,
                "error": f"Could not automatically locate 'Description/Title' and 'Amount' columns. Found columns: {list(df.columns)}"
            }
        
        # Rename identified columns for standardized processing
        rename_dict = {v: k for k, v in col_map.items()}
        df = df.rename(columns=rename_dict)
        
        # Clean Title
        df['title'] = df['title'].astype(str).str.strip()
        df = df[df['title'] != 'nan']
        df = df[df['title'] != '']
        
        # Clean Amount
        if df['amount'].dtype == object:
            df['amount'] = df['amount'].astype(str).str.replace('$', '').str.replace(',', '').str.strip()
            df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
        df['amount'] = df['amount'].fillna(0.0)
        
        # Determine Type (income or expense) & handle negative amounts
        if 'type' in df.columns:
            df['type'] = df['type'].astype(str).str.lower().apply(lambda x: 'income' if 'inc' in x or 'credit' in x or 'deposit' in x else 'expense')
        else:
            # If amount is negative, it's an expense; if positive, income
            df['type'] = df['amount'].apply(lambda val: 'income' if val > 0 else 'expense')
        
        # Make amount strictly positive
        df['amount'] = df['amount'].abs()

        # Parse Date
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'], errors='coerce')
            df['date'] = df['date'].dt.strftime('%Y-%m-%d').fillna(date.today().strftime('%Y-%m-%d'))
        else:
            df['date'] = date.today().strftime('%Y-%m-%d')
            
        # Match Categories
        categories = Category.query.all()
        cat_lookup = {c.name.lower(): c.id for c in categories}
        expense_cats = [c for c in categories if c.type == 'expense']
        income_cats = [c for c in categories if c.type == 'income']

        # Rule-based auto-categorizer keyword mapping
        keyword_rules = {
            'grocery': 'Food & Dining', 'supermarket': 'Food & Dining', 'food': 'Food & Dining',
            'restaurant': 'Food & Dining', 'cafe': 'Food & Dining', 'starbucks': 'Food & Dining', 'dinner': 'Food & Dining',
            'uber': 'Transportation', 'lyft': 'Transportation', 'fuel': 'Transportation', 'gas': 'Transportation',
            'amazon': 'Shopping', 'store': 'Shopping', 'mart': 'Shopping', 'nike': 'Shopping',
            'netflix': 'Entertainment', 'spotify': 'Entertainment', 'cinema': 'Entertainment', 'steam': 'Entertainment',
            'utility': 'Utilities & Bills', 'electric': 'Utilities & Bills', 'water': 'Utilities & Bills', 'internet': 'Utilities & Bills',
            'rent': 'Housing & Rent', 'apartment': 'Housing & Rent',
            'salary': 'Salary & Wages', 'payroll': 'Salary & Wages', 'stipend': 'Salary & Wages',
            'freelance': 'Freelance & Consulting', 'upwork': 'Freelance & Consulting', 'fiverr': 'Freelance & Consulting'
        }

        parsed_rows = []
        for _, row in df.iterrows():
            title_text = str(row['title']).lower()
            assigned_cat_id = None

            # Check if category column was present in CSV
            if 'category' in row and pd.notna(row['category']):
                c_name = str(row['category']).strip().lower()
                if c_name in cat_lookup:
                    assigned_cat_id = cat_lookup[c_name]

            # Try keyword match
            if not assigned_cat_id:
                for kw, target_cat_name in keyword_rules.items():
                    if kw in title_text and target_cat_name.lower() in cat_lookup:
                        assigned_cat_id = cat_lookup[target_cat_name.lower()]
                        break

            # Fallback based on type
            if not assigned_cat_id:
                if default_category_id:
                    assigned_cat_id = default_category_id
                else:
                    if row['type'] == 'income':
                        assigned_cat_id = income_cats[0].id if income_cats else categories[0].id
                    else:
                        assigned_cat_id = expense_cats[0].id if expense_cats else categories[0].id

            parsed_rows.append({
                'title': row['title'],
                'amount': float(row['amount']),
                'date': row['date'],
                'type': row['type'],
                'category_id': assigned_cat_id,
                'notes': f"Imported via CSV on {datetime.now().strftime('%Y-%m-%d')}"
            })

        return {
            "success": True,
            "data": parsed_rows,
            "count": len(parsed_rows),
            "total_income": sum(r['amount'] for r in parsed_rows if r['type'] == 'income'),
            "total_expense": sum(r['amount'] for r in parsed_rows if r['type'] == 'expense')
        }

    except Exception as e:
        return {"success": False, "error": f"Failed to parse CSV file: {str(e)}"}


def generate_analytics_summary(start_date=None, end_date=None):
    """
    Uses Pandas to compute deep analytics and stats from database transactions.
    """
    query = Transaction.query
    if start_date:
        query = query.filter(Transaction.date >= start_date)
    if end_date:
        query = query.filter(Transaction.date <= end_date)
        
    transactions = query.all()
    
    if not transactions:
        return {
            "has_data": False,
            "total_income": 0.0,
            "total_expense": 0.0,
            "net_savings": 0.0,
            "savings_rate": 0.0,
            "daily_avg_spend": 0.0,
            "top_expense_category": "N/A",
            "highest_single_expense": 0.0,
            "category_breakdown": [],
            "monthly_trends": []
        }

    # Convert SQLAlchemy objects to Pandas DataFrame
    data = []
    for t in transactions:
        data.append({
            'id': t.id,
            'title': t.title,
            'amount': t.amount,
            'date': t.date,
            'month': t.date.strftime('%Y-%m'),
            'type': t.type,
            'category_name': t.category.name if t.category else 'Uncategorized',
            'category_color': t.category.color if t.category else '#6b7280'
        })
    
    df = pd.DataFrame(data)
    
    # Financial metrics
    income_df = df[df['type'] == 'income']
    expense_df = df[df['type'] == 'expense']
    
    total_income = float(income_df['amount'].sum()) if not income_df.empty else 0.0
    total_expense = float(expense_df['amount'].sum()) if not expense_df.empty else 0.0
    net_savings = total_income - total_expense
    savings_rate = (net_savings / total_income * 100) if total_income > 0 else 0.0

    # Daily Average Spend
    if not expense_df.empty:
        unique_days = expense_df['date'].nunique()
        daily_avg_spend = float(total_expense / max(unique_days, 1))
        highest_expense_row = expense_df.loc[expense_df['amount'].idxmax()]
        highest_single_expense = {
            'title': highest_expense_row['title'],
            'amount': float(highest_expense_row['amount']),
            'category': highest_expense_row['category_name'],
            'date': str(highest_expense_row['date'])
        }
    else:
        daily_avg_spend = 0.0
        highest_single_expense = None

    # Category Breakdown for Expenses using Pandas groupby
    category_breakdown = []
    if not expense_df.empty:
        cat_grp = expense_df.groupby(['category_name', 'category_color'])['amount'].agg(['sum', 'count']).reset_index()
        cat_grp.columns = ['name', 'color', 'total', 'count']
        cat_grp['percentage'] = (cat_grp['total'] / total_expense * 100).round(1)
        cat_grp = cat_grp.sort_values(by='total', ascending=False)
        category_breakdown = cat_grp.to_dict(orient='records')

    # Monthly Trends (Income vs Expense) using Pandas pivot/groupby
    monthly_trends = []
    if not df.empty:
        df['month_dt'] = pd.to_datetime(df['month'])
        df_sorted = df.sort_values(by='month_dt')
        monthly_grp = df_sorted.groupby(['month', 'type'])['amount'].sum().unstack(fill_value=0.0).reset_index()
        
        if 'income' not in monthly_grp.columns:
            monthly_grp['income'] = 0.0
        if 'expense' not in monthly_grp.columns:
            monthly_grp['expense'] = 0.0
            
        monthly_grp['net'] = monthly_grp['income'] - monthly_grp['expense']
        monthly_trends = monthly_grp.to_dict(orient='records')

    top_expense_category = category_breakdown[0]['name'] if category_breakdown else "N/A"

    return {
        "has_data": True,
        "total_income": round(total_income, 2),
        "total_expense": round(total_expense, 2),
        "net_savings": round(net_savings, 2),
        "savings_rate": round(savings_rate, 1),
        "daily_avg_spend": round(daily_avg_spend, 2),
        "top_expense_category": top_expense_category,
        "highest_single_expense": highest_single_expense,
        "category_breakdown": category_breakdown,
        "monthly_trends": monthly_trends,
        "total_transactions": len(df)
    }

def export_transactions_to_csv(transactions):
    """
    Exports given transaction SQLAlchemy objects into a formatted CSV string using Pandas.
    """
    data = []
    for t in transactions:
        data.append({
            'Transaction ID': t.id,
            'Date': t.date.strftime('%Y-%m-%d') if t.date else '',
            'Title': t.title,
            'Type': t.type.capitalize(),
            'Category': t.category.name if t.category else 'Uncategorized',
            'Amount': t.amount,
            'Notes': t.notes or ''
        })
    df = pd.DataFrame(data)
    output = io.StringIO()
    df.to_csv(output, index=False)
    return output.getvalue()
