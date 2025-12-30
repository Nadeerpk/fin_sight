# FinSight - Expense Tracker

A comprehensive expense tracking application with receipt scanning capabilities.

## Features

### Phase 1: Core Functionality
- ✅ User registration & authentication (email/password)
- ✅ Manual expense entry (amount, category, date, description, merchant)
- ✅ Expense categories (Food, Transport, Entertainment, Bills, etc.)
- ✅ Expense listing with filtering (by date range, category)
- ✅ Basic dashboard with total spending

### Phase 2: Receipt Scanning
- ✅ Upload receipt image (JPEG, PNG, GIF)
- ✅ OCR processing to extract:
  - Merchant name
  - Total amount
  - Date
  - Line items (optional)
- ✅ Smart form pre-filling based on OCR results
- ✅ Receipt image storage linked to expense

### Phase 3: Intelligence & Analytics
- ✅ Auto-categorization using ML model trained on user's past expenses
- ✅ Monthly budgets by category with progress tracking
- ✅ Spending trends visualization (line charts, pie charts)
- ✅ Expense insights ("You spent 30% more on dining this month")
- ✅ Recurring expense detection (subscriptions, bills)

## Setup Instructions

### Prerequisites
- Python 3.8 or higher
- Tesseract OCR (for receipt scanning)
- scikit-learn (for ML categorization - installed via requirements.txt)

### Install Tesseract OCR

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install tesseract-ocr
```

**macOS:**
```bash
brew install tesseract
```

**Windows:**
Download and install from: https://github.com/UB-Mannheim/tesseract/wiki

### Installation

1. Clone or navigate to the project directory:
```bash
cd fin_sight
```

2. Create and activate virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run the application:
```bash
python app.py
```

5. Open your browser and navigate to:
```
http://localhost:5000
```

## Usage

1. **Register/Login**: Create an account or login with existing credentials
2. **Add Expenses**: Manually enter expenses or use receipt scanning
3. **View Dashboard**: See spending statistics and category breakdown
4. **Filter Expenses**: Filter by category and date range
5. **Scan Receipts**: Upload receipt images to automatically extract expense data

## Project Structure

```
fin_sight/
├── app.py                 # Main Flask application
├── models.py              # Database models
├── requirements.txt       # Python dependencies
├── routes/
│   ├── auth.py           # Authentication routes
│   ├── expenses.py       # Expense management routes
│   ├── receipts.py       # Receipt upload/processing routes
│   └── dashboard.py      # Dashboard statistics routes
├── utils/
│   └── ocr_processor.py  # OCR processing utilities
├── templates/
│   └── index.html        # Main frontend template
├── static/
│   ├── css/
│   │   └── style.css     # Stylesheet
│   └── js/
│       └── app.js        # Frontend JavaScript
└── uploads/              # Receipt image storage
```

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login user
- `POST /api/auth/logout` - Logout user
- `GET /api/auth/me` - Get current user
- `GET /api/auth/check` - Check authentication status

### Expenses
- `GET /api/expenses/` - List expenses (with filters)
- `POST /api/expenses/` - Create expense
- `GET /api/expenses/<id>` - Get expense
- `PUT /api/expenses/<id>` - Update expense
- `DELETE /api/expenses/<id>` - Delete expense
- `GET /api/expenses/categories` - Get all categories

### Dashboard
- `GET /api/dashboard/stats` - Get dashboard statistics

### Receipts
- `POST /api/receipts/upload` - Upload receipt image
- `POST /api/receipts/process` - Process receipt (OCR only)
- `GET /api/receipts/<id>` - Get receipt
- `GET /api/receipts/expense/<expense_id>` - Get receipt by expense

### Budgets
- `GET /api/budgets/` - Get budgets (with optional month/year filters)
- `POST /api/budgets/` - Create or update budget
- `DELETE /api/budgets/<id>` - Delete budget

### Analytics
- `GET /api/analytics/trends` - Get spending trends (monthly/weekly/yearly)
- `GET /api/analytics/category-breakdown` - Get spending by category
- `GET /api/analytics/insights` - Get spending insights and comparisons
- `GET /api/analytics/recurring` - Detect and list recurring expenses

### ML Features
- `POST /api/expenses/predict-category` - Predict category for new expense using ML

## Notes

- The database (SQLite) will be created automatically on first run
- Default categories are created automatically
- Receipt images are stored in the `uploads/` directory
- OCR accuracy depends on image quality and clarity
- ML models are stored per-user in the `ml_models/` directory
- ML categorization improves as you add more expenses (trains every 10 expenses)
- Budgets track spending progress with visual indicators
- Recurring expenses are detected automatically based on merchant patterns

## Troubleshooting

**OCR not working:**
- Ensure Tesseract OCR is installed and in your PATH
- On Windows, you may need to set the `TESSERACT_CMD` environment variable

**Database errors:**
- Delete `fin_sight.db` and restart the application to recreate the database

**Port already in use:**
- Change the port in `app.py` or stop the process using port 5000

