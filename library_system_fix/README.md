# 📚 LibraMS — Library Management System

A full-featured Library Management System built with **Flask** and **SQLite**.

---

## 🚀 Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the app
```bash
python app.py
```

### 3. Open your browser
```
http://localhost:5000
```

---

## 🔑 Default Login

| Field    | Value               |
|----------|---------------------|
| Email    | admin@library.com   |
| Password | admin123            |

---

## 📁 Project Structure

```
library_system/
├── app.py                  # Main Flask application
├── requirements.txt        # Dependencies
├── library.db              # SQLite database (auto-created)
└── templates/
    ├── base.html           # Shared layout with sidebar
    ├── landing.html        # Public landing page
    ├── login.html          # Login page
    ├── signup.html         # Sign-up page
    ├── dashboard.html      # Admin dashboard
    ├── students.html       # Student list
    ├── student_form.html   # Register / Edit student
    ├── books.html          # Book catalogue
    └── book_form.html      # Add / Edit book
```

---

## ✨ Features

- **Landing Page** — Public-facing marketing page
- **Auth System** — Signup, Login, Logout with hashed passwords
- **Dashboard** — Stats overview, recent borrowings, category breakdown
- **Students** — Register, search, update, delete students
- **Books** — Add, search, filter, update, delete books
- **SQLite DB** — Auto-initialised with sample data on first run

---

## 🎨 Design

- Warm parchment & gold colour palette (editorial/library aesthetic)
- Playfair Display serif + DM Sans body fonts
- Fully responsive sidebar layout
- Status badges, avatar initials, confirm-before-delete

---

## 🔒 Security

- Passwords hashed with Werkzeug `generate_password_hash`
- Session-based authentication
- `@login_required` decorator on all protected routes
