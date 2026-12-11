# Finance Tracker System - API Documentation

## Base URL
```
http://localhost:8000/api/
```

## Authentication

### Register
```http
POST /api/auth/register/
Content-Type: application/json

{
  "username": "user123",
  "email": "user@example.com",
  "password": "securepassword",
  "full_name": "User Name"
}
```

### Login
```http
POST /api/auth/login/
Content-Type: application/json

{
  "username": "user123",
  "password": "securepassword"
}

Response:
{
  "access": "jwt_access_token",
  "refresh": "jwt_refresh_token"
}
```

### Refresh Token
```http
POST /api/auth/refresh/
Authorization: Bearer {refresh_token}
```

---

## Endpoints

### Goals

#### List Goals
```http
GET /api/goals/
Authorization: Bearer {access_token}
```

#### Create Goal
```http
POST /api/goals/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "title": "Save for vacation",
  "description": "Save $5000 for vacation",
  "target_amount": "5000.00",
  "current_amount": "1000.00",
  "start_date": "2024-01-01",
  "end_date": "2024-12-31",
  "category": "saving"
}
```

#### Get Goal Progress
```http
GET /api/goals/progress/
Authorization: Bearer {access_token}
```

---

### Income

#### List Income Sources
```http
GET /api/income/sources/
Authorization: Bearer {access_token}
```

#### Create Income Source
```http
POST /api/income/sources/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "name": "Freelance Work",
  "type": "freelance",
  "currency": "USD"
}
```

#### List Income Entries
```http
GET /api/income/entries/
Authorization: Bearer {access_token}
```

#### Create Income Entry
```http
POST /api/income/entries/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "source": 1,
  "amount": "1000.00",
  "date": "2024-01-15",
  "currency": "USD",
  "notes": "Payment for project"
}
```

---

### Expenses

#### List Expense Categories
```http
GET /api/expenses/categories/
Authorization: Bearer {access_token}
```

#### Create Expense Category
```http
POST /api/expenses/categories/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "name": "Groceries",
  "type": "variable",
  "monthly_limit": "500.00"
}
```

#### List Expense Entries
```http
GET /api/expenses/entries/
Authorization: Bearer {access_token}
```

#### Create Expense Entry
```http
POST /api/expenses/entries/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "category": 1,
  "amount": "50.00",
  "date": "2024-01-15",
  "currency": "USD",
  "notes": "Weekly groceries"
}
```

---

### Reports

#### Generate Report
```http
POST /api/reports/generate/?from=2024-01-01&to=2024-01-31
Authorization: Bearer {access_token}
```

#### List Reports
```http
GET /api/reports/list/
Authorization: Bearer {access_token}
```

#### Get Report Detail
```http
GET /api/reports/detail/{id}/
Authorization: Bearer {access_token}
```

---

### Analytics

#### Get Analytics Summary
```http
GET /api/analytics/summary/
Authorization: Bearer {access_token}
```

Response:
```json
{
  "metrics": {
    "net_income": 5000.00,
    "saving_rate": 25.5,
    "average_expense": 150.00
  },
  "trends": {
    "cashflow": [...]
  },
  "goal_progress": [...],
  "comparison": {...}
}
```

#### Get Insights
```http
GET /api/analytics/insights/
Authorization: Bearer {access_token}
```

---

### Budgets

#### List Budgets
```http
GET /api/budgets/
Authorization: Bearer {access_token}
```

#### Create Budget
```http
POST /api/budgets/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "name": "Monthly Groceries Budget",
  "amount": "500.00",
  "currency": "USD",
  "period": "monthly",
  "start_date": "2024-01-01",
  "end_date": "2024-01-31",
  "category": 1
}
```

---

### Invoices

#### List Invoices
```http
GET /api/invoices/
Authorization: Bearer {access_token}
```

#### Create Invoice
```http
POST /api/invoices/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "invoice_number": "INV-2024-001",
  "client_name": "Client Name",
  "client_email": "client@example.com",
  "amount": "1000.00",
  "currency": "USD",
  "tax_percentage": "15.00",
  "issue_date": "2024-01-01",
  "due_date": "2024-01-31",
  "items": [
    {
      "description": "Service",
      "quantity": 1,
      "price": "1000.00"
    }
  ]
}
```

---

### Notifications

#### List Notifications
```http
GET /api/notifications/
Authorization: Bearer {access_token}
```

#### Mark Notification as Read
```http
PATCH /api/notifications/{id}/mark-read/
Authorization: Bearer {access_token}
```

---

### User Preferences

#### Get Preferences
```http
GET /api/preferences/
Authorization: Bearer {access_token}
```

#### Update Preferences
```http
PATCH /api/preferences/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "default_currency": "IQD",
  "timezone": "Asia/Baghdad",
  "date_format": "DD/MM/YYYY"
}
```

---

## Filtering & Search

### Date Range Filtering
```http
GET /api/income/entries/?date_after=2024-01-01&date_before=2024-01-31
```

### Amount Range Filtering
```http
GET /api/expenses/entries/?min_amount=10&max_amount=100
```

### Currency Filtering
```http
GET /api/income/entries/?currency=IQD
```

### Text Search
```http
GET /api/expenses/entries/?search=grocery
```

---

## Error Responses

### 400 Bad Request
```json
{
  "error": "Invalid date format. Use YYYY-MM-DD"
}
```

### 401 Unauthorized
```json
{
  "detail": "Authentication credentials were not provided."
}
```

### 403 Forbidden
```json
{
  "detail": "You do not have permission to perform this action."
}
```

### 404 Not Found
```json
{
  "detail": "Not found."
}
```

### 429 Too Many Requests
```json
{
  "detail": "Request was throttled. Expected available in 3600 seconds."
}
```

---

## Rate Limits

- Registration: 5 requests per hour per IP
- Login: 10 requests per hour per IP
- API calls: 1000 requests per hour per user

---

## Currency Conversion

All amounts are automatically converted to the user's default currency:
- Conversion happens at transaction date
- Uses latest exchange rate if date rate unavailable
- Cached for 24 hours

---

## Pagination

All list endpoints support pagination:
```http
GET /api/goals/?page=1&page_size=20
```

Response includes:
```json
{
  "count": 100,
  "next": "http://api/goals/?page=2",
  "previous": null,
  "results": [...]
}
```

---

## Swagger Documentation

Interactive API documentation available at:
```
http://localhost:8000/api/docs/
```

