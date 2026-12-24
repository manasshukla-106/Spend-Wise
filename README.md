<div align="center">

# 💰 SpendWise

### Smart Expense & Budget Tracker

**Track your income, expenses, budgets, and spending habits — all in one place.**

<br>

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-000000?style=for-the-badge&logo=flask&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.x-E992F8?style=for-the-badge&logo=sql&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.x-150458?style=for-the-badge&logo=pandas&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Chart.js](https://img.shields.io/badge/Chart.js-4-FF6384?style=for-the-badge&logo=chartdotjs&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind-CSS-38BDF8?style=for-the-badge&logo=tailwindcss&logoColor=white)

</div>

---

## 📌 Overview

**SpendWise** is a full-stack personal finance web application that helps users manage their money with clarity and confidence. It combines a modern, responsive frontend with a powerful Python backend to deliver real-time insights into spending patterns, budget adherence, and cash-flow trends.

Built entirely with **Flask**, **SQLAlchemy**, **Pandas**, and **Chart.js**, SpendWise is both a learning project and a fully functional finance tracker that anyone can use to take control of their monthly budget.

---

## ✨ Features

| Feature | Description |
|---|---|
| **📊 Financial Dashboard** | High-level summary of income, expenses, net balance, and savings rate at a glance. |
| **📝 Transaction Ledger** | Full CRUD support — add, edit, search, filter, and delete individual transactions with pagination. |
| **🏷️ Category Management** | Create, edit, and delete income & expense categories with custom icons and colors. |
| **🎯 Budget Tracker** | Set monthly spending limits per category, see live progress bars, and get instant over-budget warnings. |
| **📈 Pandas Analytics** | Deep-dive analytics engine powered by Pandas — category breakdowns, monthly cash-flow matrices, daily averages, and savings-rate calculations. |
| **📥 CSV Import** | Upload real bank statement CSV files. SpendWise auto-detects columns, cleans currency values, parses dates, and uses keyword rules to categorize transactions intelligently. |
| **📤 CSV Export** | Export your entire (or filtered) transaction ledger to a downloadable CSV file. |
| **📅 Interactive Charts** | Live-updating Chart.js visualizations — doughnut (expense distribution), line (monthly income vs expense trend), and grouped bar (budget vs actual). |
| **🔄 Collapsible Sidebar** | A sleek, persistent UI toggle that shrinks the navigation to icons only and remembers your preference. |
| **🗑️ One-Click Reset** | Wipe all user data and start fresh with a single confirmation prompt. |

---

## 🛠️ Tech Stack

```
Backend        Python 3.9+ · Flask 3 · Flask-SQLAlchemy · SQLite
Data Engine    Pandas (CSV parsing, groupby aggregation, pivot tables)
Frontend       HTML · CSS · JavaScript (ES6+) · Tailwind CSS (CDN)
Visualization  Chart.js 4 · FontAwesome 6
Database       SQLite (via SQLAlchemy ORM)
Dev Tools      VS Code · pip · Git
```

---

## 📂 Project Structure

```
SpendWise/
├── app.py                  # Flask application, all routes & API endpoints
├── models.py               # SQLAlchemy ORM models (Category, Transaction, Budget)
├── database.py             # Database initialization & default category seeding
├── utils.py                # Pandas-powered CSV parser, analytics engine, CSV exporter
├── requirements.txt        # Python dependencies
├── .gitignore
├── README.md
│
├── templates/              # Jinja2 HTML templates
│   ├── base.html           # Master layout (sidebar, modals, flash messages)
│   ├── dashboard.html      # Financial overview dashboard
│   ├── transactions.html   # Transaction ledger with filters & pagination
│   ├── categories.html     # Category management (CRUD)
│   ├── budgets.html        # Budget tracking & progress visualization
│   ├── analytics.html      # Pandas-powered analytics & insight tables
│   └── import_csv.html     # CSV bank statement upload page
│
├── static/
│   ├── css/
│   │   └── style.css       # Custom component styles (cards, buttons, sidebar)
│   └── js/
│       ├── main.js         # UI logic (modals, sidebar collapse, reset)
│       └── charts.js       # Chart.js initialization & data binding
│
└── instance/
    └── spendwise.db        # SQLite database file (auto-created)
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.9 or later**
- **pip** (included with Python)

### 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/SpendWise.git
cd SpendWise
```

### 2. Create a Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the Application

```bash
python app.py
```

> The app starts on **`http://127.0.0.1:5000`** in debug mode.

Open your browser and navigate to that URL. The database is created and seeded with default categories automatically on first run.

---

## 📄 How It Works

### Architecture

SpendWise follows a clean **MVC-inspired** pattern within Flask:

```
Browser (HTML/CSS/JS + Chart.js)
         │
         ▼
   Flask Routes  ──►  Jinja2 Templates (HTML views)
         │
         ▼
   SQLAlchemy ORM  ──►  SQLite Database
         │
         ▼
   Pandas Engine  ──►  CSV parsing / Analytics computation
```

### Key Components

**`models.py`** — Defines three SQLAlchemy models:
- `Category` — Stores name, type (income/expense), color, icon, and monthly budget limit.
- `Transaction` — Stores title, amount, date, type, notes, and links to a category.
- `Budget` — Stores a specific monthly budget limit tied to a category.

**`utils.py`** — The Pandas engine:
- `parse_csv_bank_statement()` — Reads a CSV file stream, normalizes column names, cleans currency values, parses date formats, and auto-categorizes rows using a keyword-matching rules table.
- `generate_analytics_summary()` — Pulls all transactions into a Pandas DataFrame, computes totals, savings rate, daily averages, category breakdowns (via `groupby`), and monthly trends (via `pivot/unstack`).
- `export_transactions_to_csv()` — Serializes transaction records to a Pandas DataFrame and returns a formatted CSV string.

**`app.py`** — Flask routes:
- Page routes: `/`, `/transactions`, `/categories`, `/budgets`, `/analytics`, `/import-csv`
- CRUD routes: `/transactions/add`, `/transactions/edit/<id>`, `/transactions/delete/<id>`, `/categories/add`, etc.
- API routes: `/api/chart-data`, `/api/budget-data`, `/api/seed-reset`

---

## 🖼️ Screenshots

<img width="1895" height="863" alt="Screenshot 2026-12-24 142721" src="https://github.com/user-attachments/assets/044eb1cb-cde8-4fb2-8a5a-185ec5c3bb4d" />
<img width="1891" height="861" alt="Screenshot 2026-12-24 142739" src="https://github.com/user-attachments/assets/f4715236-5122-4454-98c9-29d845f60581" />

---

## 📊 Pandas Analytics in Detail

When you visit the **Analytics** page, SpendWise runs this pipeline:

```python
# 1. Pull all transactions into a DataFrame
df = pd.DataFrame([{'title': t.title, 'amount': t.amount, ...} for t in transactions])

# 2. Separate income vs expense
income_df  = df[df['type'] == 'income']
expense_df = df[df['type'] == 'expense']

# 3. Aggregate by category
cat_grp = expense_df.groupby(['category_name'])['amount'].agg(['sum', 'count'])

# 4. Compute monthly trends
monthly = df.groupby(['month', 'type'])['amount'].sum().unstack()
```

The results power four insight cards (top category, daily avg, largest expense, data point count), two full data tables (category shares, monthly matrix), and all the Chart.js visualizations on the dashboard.

---

## 📥 CSV Import — Smart Column Detection

SpendWise's import engine is designed to be forgiving. It does not require a rigid schema. Here's what it looks for:

| Detected Column | Examples |
|---|---|
| **Date** | `Date`, `Txn Date`, `Transaction Date`, `Time` |
| **Title / Description** | `Desc`, `Description`, `Payee`, `Name`, `Memo`, `Details` |
| **Amount** | `Amount`, `Value`, `Price`, `Sum`, `Debit/Credit` |
| **Type** | `Type`, `Transaction Type`, `Flow` |
| **Category** | `Category`, `Cat` |

Negative amounts are automatically treated as **expenses**. The keyword table then maps terms like *"grocery"*, *"uber"*, *"netflix"*, *"salary"* to their appropriate categories.

---

## 🔒 Security & Best Practices

- All user input is handled through **SQLAlchemy ORM** queries — no raw SQL, no injection risk.
- File uploads are validated (`.csv` extension check, size-aware reading).
- Flash messages are used for all user-facing success/error feedback instead of exposing stack traces.
- The `SECRET_KEY` in `app.py` should be replaced with an environment variable in any production deployment.

---

## 📁 License

MIT © 2026 — Free to use, modify, and learn from.

---

<div align="center">

**Built with ❤️ using Python · Flask · Pandas · Chart.js**

*For questions or suggestions, open an issue on GitHub.*

</div>
