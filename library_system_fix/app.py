from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = 'library_secret_key_2024'

DB_PATH = 'library.db'

# ─── DB Setup ─────────────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'admin',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        email TEXT,
        phone TEXT,
        course TEXT,
        year TEXT,
        status TEXT DEFAULT 'active',
        registered_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        isbn TEXT UNIQUE NOT NULL,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        category TEXT,
        publisher TEXT,
        year TEXT,
        copies INTEGER DEFAULT 1,
        available INTEGER DEFAULT 1,
        status TEXT DEFAULT 'available',
        added_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS borrowings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        book_id INTEGER,
        borrow_date TEXT DEFAULT CURRENT_TIMESTAMP,
        due_date TEXT,
        return_date TEXT,
        status TEXT DEFAULT 'borrowed',
        FOREIGN KEY(student_id) REFERENCES students(id),
        FOREIGN KEY(book_id) REFERENCES books(id)
    )''')

    # Seed admin user
    existing = c.execute('SELECT id FROM users WHERE email=?', ('admin@library.com',)).fetchone()
    if not existing:
        c.execute('INSERT INTO users (name,email,password,role) VALUES (?,?,?,?)',
                  ('Admin User', 'admin@library.com', generate_password_hash('admin123'), 'admin'))

    # Seed sample students
    students = [
        ('STU001','Alice Nakamura','alice@uni.edu','0771234567','Computer Science','Year 2','active'),
        ('STU002','Brian Ochieng','brian@uni.edu','0782345678','Business Administration','Year 3','active'),
        ('STU003','Carol Atim','carol@uni.edu','0793456789','Medicine','Year 1','active'),
        ('STU004','David Ssemakula','david@uni.edu','0704567890','Engineering','Year 4','inactive'),
        ('STU005','Eva Namukasa','eva@uni.edu','0715678901','Law','Year 2','active'),
    ]
    for s in students:
        try:
            c.execute('INSERT INTO students (student_id,name,email,phone,course,year,status) VALUES (?,?,?,?,?,?,?)', s)
        except: pass

    # Seed sample books
    books = [
        ('978-0-06-112008-4','To Kill a Mockingbird','Harper Lee','Fiction','J.B. Lippincott','1960',5,4),
        ('978-0-7432-7356-5','The Great Gatsby','F. Scott Fitzgerald','Fiction','Scribner','1925',3,3),
        ('978-0-14-028329-7','1984','George Orwell','Dystopian','Secker & Warburg','1949',4,2),
        ('978-0-06-093546-9','To Kill a Mockingbird','Harper Lee','Fiction','HarperCollins','1988',2,2),
        ('978-0-7432-7357-2','Introduction to Algorithms','Cormen et al.','Computer Science','MIT Press','2009',3,3),
        ('978-0-521-88068-8','Database Systems','C.J. Date','Computer Science','Addison-Wesley','2004',2,1),
        ('978-0-13-110362-7','The C Programming Language','Kernighan & Ritchie','Computer Science','Prentice Hall','1988',4,4),
        ('978-0-13-468599-1','Clean Code','Robert C. Martin','Computer Science','Prentice Hall','2008',3,2),
    ]
    for b in books:
        try:
            c.execute('INSERT INTO books (isbn,title,author,category,publisher,year,copies,available) VALUES (?,?,?,?,?,?,?,?)', b)
        except: pass

    conn.commit()
    conn.close()

# ─── Auth Decorator ───────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route('/')
def landing():
    return render_template('landing.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        email = request.form.get('email','').strip()
        password = request.form.get('password','')
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_email'] = user['email']
            flash(f'Welcome back, {user["name"]}!', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid email or password.', 'danger')
    return render_template('login.html')

@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        email = request.form.get('email','').strip()
        password = request.form.get('password','')
        confirm = request.form.get('confirm_password','')
        if not all([name, email, password]):
            flash('All fields are required.', 'danger')
        elif password != confirm:
            flash('Passwords do not match.', 'danger')
        elif len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
        else:
            try:
                conn = get_db()
                conn.execute('INSERT INTO users (name,email,password) VALUES (?,?,?)',
                             (name, email, generate_password_hash(password)))
                conn.commit()
                conn.close()
                flash('Account created! Please login.', 'success')
                return redirect(url_for('login'))
            except sqlite3.IntegrityError:
                flash('Email already registered.', 'danger')
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('landing'))

@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db()
    total_students = conn.execute('SELECT COUNT(*) FROM students').fetchone()[0]
    total_books = conn.execute('SELECT COUNT(*) FROM books').fetchone()[0]
    total_borrowed = conn.execute("SELECT COUNT(*) FROM borrowings WHERE status='borrowed'").fetchone()[0]
    available_books = conn.execute('SELECT SUM(available) FROM books').fetchone()[0] or 0
    active_students = conn.execute("SELECT COUNT(*) FROM students WHERE status='active'").fetchone()[0]
    recent_borrowings = conn.execute('''
        SELECT b.id, s.name as student_name, bk.title, b.borrow_date, b.status
        FROM borrowings b
        JOIN students s ON b.student_id = s.id
        JOIN books bk ON b.book_id = bk.id
        ORDER BY b.borrow_date DESC LIMIT 5
    ''').fetchall()
    categories = conn.execute('SELECT category, COUNT(*) as cnt FROM books GROUP BY category').fetchall()
    conn.close()
    return render_template('dashboard.html',
        total_students=total_students, total_books=total_books,
        total_borrowed=total_borrowed, available_books=available_books,
        active_students=active_students, recent_borrowings=recent_borrowings,
        categories=categories)

# ─── Students ─────────────────────────────────────────────────────────────────

@app.route('/students')
@login_required
def students():
    conn = get_db()
    search = request.args.get('search','')
    if search:
        rows = conn.execute("SELECT * FROM students WHERE name LIKE ? OR student_id LIKE ? OR course LIKE ?",
                            (f'%{search}%', f'%{search}%', f'%{search}%')).fetchall()
    else:
        rows = conn.execute('SELECT * FROM students ORDER BY registered_at DESC').fetchall()
    conn.close()
    return render_template('students.html', students=rows, search=search)

@app.route('/students/register', methods=['GET','POST'])
@login_required
def register_student():
    if request.method == 'POST':
        data = (
            request.form.get('student_id','').strip(),
            request.form.get('name','').strip(),
            request.form.get('email','').strip(),
            request.form.get('phone','').strip(),
            request.form.get('course','').strip(),
            request.form.get('year','').strip(),
        )
        if not all([data[0], data[1]]):
            flash('Student ID and Name are required.', 'danger')
        else:
            try:
                conn = get_db()
                conn.execute('INSERT INTO students (student_id,name,email,phone,course,year) VALUES (?,?,?,?,?,?)', data)
                conn.commit()
                conn.close()
                flash('Student registered successfully!', 'success')
                return redirect(url_for('students'))
            except sqlite3.IntegrityError:
                flash('Student ID already exists.', 'danger')
    return render_template('student_form.html', student=None, action='Register')

@app.route('/students/edit/<int:sid>', methods=['GET','POST'])
@login_required
def edit_student(sid):
    conn = get_db()
    student = conn.execute('SELECT * FROM students WHERE id=?', (sid,)).fetchone()
    if not student:
        conn.close()
        flash('Student not found.', 'danger')
        return redirect(url_for('students'))
    if request.method == 'POST':
        conn.execute('''UPDATE students SET name=?,email=?,phone=?,course=?,year=?,status=?
                        WHERE id=?''',
                     (request.form['name'], request.form['email'], request.form['phone'],
                      request.form['course'], request.form['year'], request.form['status'], sid))
        conn.commit()
        conn.close()
        flash('Student updated successfully!', 'success')
        return redirect(url_for('students'))
    conn.close()
    return render_template('student_form.html', student=student, action='Update')

@app.route('/students/delete/<int:sid>', methods=['POST'])
@login_required
def delete_student(sid):
    conn = get_db()
    conn.execute('DELETE FROM students WHERE id=?', (sid,))
    conn.commit()
    conn.close()
    flash('Student deleted.', 'info')
    return redirect(url_for('students'))

# ─── Books ────────────────────────────────────────────────────────────────────

@app.route('/books')
@login_required
def books():
    conn = get_db()
    search = request.args.get('search','')
    category = request.args.get('category','')
    query = 'SELECT * FROM books WHERE 1=1'
    params = []
    if search:
        query += ' AND (title LIKE ? OR author LIKE ? OR isbn LIKE ?)'
        params += [f'%{search}%', f'%{search}%', f'%{search}%']
    if category:
        query += ' AND category=?'
        params.append(category)
    query += ' ORDER BY added_at DESC'
    rows = conn.execute(query, params).fetchall()
    categories = conn.execute('SELECT DISTINCT category FROM books WHERE category IS NOT NULL').fetchall()
    conn.close()
    return render_template('books.html', books=rows, categories=categories,
                           search=search, selected_category=category)

@app.route('/books/add', methods=['GET','POST'])
@login_required
def add_book():
    if request.method == 'POST':
        copies = int(request.form.get('copies', 1))
        data = (
            request.form.get('isbn','').strip(),
            request.form.get('title','').strip(),
            request.form.get('author','').strip(),
            request.form.get('category','').strip(),
            request.form.get('publisher','').strip(),
            request.form.get('year','').strip(),
            copies, copies
        )
        if not all([data[0], data[1], data[2]]):
            flash('ISBN, Title, and Author are required.', 'danger')
        else:
            try:
                conn = get_db()
                conn.execute('INSERT INTO books (isbn,title,author,category,publisher,year,copies,available) VALUES (?,?,?,?,?,?,?,?)', data)
                conn.commit()
                conn.close()
                flash('Book added successfully!', 'success')
                return redirect(url_for('books'))
            except sqlite3.IntegrityError:
                flash('ISBN already exists.', 'danger')
    return render_template('book_form.html', book=None, action='Add')

@app.route('/books/edit/<int:bid>', methods=['GET','POST'])
@login_required
def edit_book(bid):
    conn = get_db()
    book = conn.execute('SELECT * FROM books WHERE id=?', (bid,)).fetchone()
    if not book:
        conn.close()
        flash('Book not found.', 'danger')
        return redirect(url_for('books'))
    if request.method == 'POST':
        copies = int(request.form.get('copies', 1))
        conn.execute('''UPDATE books SET title=?,author=?,category=?,publisher=?,year=?,copies=?,available=?,status=?
                        WHERE id=?''',
                     (request.form['title'], request.form['author'], request.form['category'],
                      request.form['publisher'], request.form['year'], copies,
                      request.form.get('available', copies), request.form['status'], bid))
        conn.commit()
        conn.close()
        flash('Book updated successfully!', 'success')
        return redirect(url_for('books'))
    conn.close()
    return render_template('book_form.html', book=book, action='Update')

@app.route('/books/delete/<int:bid>', methods=['POST'])
@login_required
def delete_book(bid):
    conn = get_db()
    conn.execute('DELETE FROM books WHERE id=?', (bid,))
    conn.commit()
    conn.close()
    flash('Book deleted.', 'info')
    return redirect(url_for('books'))

# ─── Borrowings ───────────────────────────────────────────────────────────────

@app.route('/borrowings')
@login_required
def borrowings():
    conn = get_db()
    status_filter = request.args.get('status', '')
    search = request.args.get('search', '')
    query = '''
        SELECT br.id, br.borrow_date, br.due_date, br.return_date, br.status,
               s.name AS student_name, s.student_id AS student_code,
               bk.title AS book_title, bk.author AS book_author, bk.id AS book_id
        FROM borrowings br
        JOIN students s ON br.student_id = s.id
        JOIN books bk ON br.book_id = bk.id
        WHERE 1=1
    '''
    params = []
    if status_filter:
        query += ' AND br.status=?'
        params.append(status_filter)
    if search:
        query += ' AND (s.name LIKE ? OR s.student_id LIKE ? OR bk.title LIKE ?)'
        params += [f'%{search}%', f'%{search}%', f'%{search}%']
    query += ' ORDER BY br.borrow_date DESC'
    rows = conn.execute(query, params).fetchall()
    students = conn.execute("SELECT * FROM students WHERE status='active' ORDER BY name").fetchall()
    books = conn.execute("SELECT * FROM books WHERE available > 0 ORDER BY title").fetchall()
    conn.close()
    now_str = datetime.now().strftime('%Y-%m-%d')
    from datetime import timedelta
    min_due_date = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
    return render_template('borrowings.html', borrowings=rows, students=students,
                           books=books, status_filter=status_filter, search=search,
                           now_str=now_str, min_due_date=min_due_date)

@app.route('/borrowings/borrow', methods=['POST'])
@login_required
def borrow_book():
    student_id = request.form.get('student_id', '').strip()
    book_id = request.form.get('book_id', '').strip()
    due_date = request.form.get('due_date', '').strip()
    if not all([student_id, book_id, due_date]):
        flash('Student, book, and due date are required.', 'danger')
        return redirect(url_for('borrowings'))
    conn = get_db()
    # Check book availability
    book = conn.execute('SELECT * FROM books WHERE id=?', (book_id,)).fetchone()
    if not book or book['available'] < 1:
        conn.close()
        flash('This book has no available copies.', 'danger')
        return redirect(url_for('borrowings'))
    # Check student has no overdue borrowings
    overdue = conn.execute(
        "SELECT COUNT(*) FROM borrowings WHERE student_id=? AND status='borrowed'",
        (student_id,)).fetchone()[0]
    # Record borrowing
    borrow_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    conn.execute(
        'INSERT INTO borrowings (student_id, book_id, borrow_date, due_date, status) VALUES (?,?,?,?,?)',
        (student_id, book_id, borrow_date, due_date, 'borrowed'))
    # Decrement available copies
    new_available = book['available'] - 1
    new_status = 'available' if new_available > 0 else 'borrowed'
    conn.execute('UPDATE books SET available=?, status=? WHERE id=?',
                 (new_available, new_status, book_id))
    conn.commit()
    conn.close()
    flash('Book borrowed successfully!', 'success')
    return redirect(url_for('borrowings'))

@app.route('/borrowings/return/<int:brid>', methods=['POST'])
@login_required
def return_book(brid):
    conn = get_db()
    borrowing = conn.execute('SELECT * FROM borrowings WHERE id=?', (brid,)).fetchone()
    if not borrowing:
        conn.close()
        flash('Borrowing record not found.', 'danger')
        return redirect(url_for('borrowings'))
    if borrowing['status'] == 'returned':
        conn.close()
        flash('This book has already been returned.', 'warning')
        return redirect(url_for('borrowings'))
    return_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    conn.execute("UPDATE borrowings SET status='returned', return_date=? WHERE id=?",
                 (return_date, brid))
    # Increment available copies
    book = conn.execute('SELECT * FROM books WHERE id=?', (borrowing['book_id'],)).fetchone()
    new_available = book['available'] + 1
    conn.execute("UPDATE books SET available=?, status='available' WHERE id=?",
                 (new_available, borrowing['book_id']))
    conn.commit()
    conn.close()
    flash('Book returned successfully!', 'success')
    return redirect(url_for('borrowings'))

@app.route('/borrowings/delete/<int:brid>', methods=['POST'])
@login_required
def delete_borrowing(brid):
    conn = get_db()
    conn.execute('DELETE FROM borrowings WHERE id=?', (brid,))
    conn.commit()
    conn.close()
    flash('Borrowing record deleted.', 'info')
    return redirect(url_for('borrowings'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
