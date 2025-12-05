import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, g, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from crawler import search_baidu

DB_PATH = os.path.join(os.path.dirname(__file__), 'data.db')

app = Flask(__name__)
app.secret_key = os.urandom(24)

def get_db():
    db = getattr(g, '_db', None)
    if db is None:
        db = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
        g._db = db
    return db

def close_db(e=None):
    db = getattr(g, '_db', None)
    if db is not None:
        db.close()

app.teardown_appcontext(close_db)

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS raw_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        keyword TEXT NOT NULL,
        title TEXT,
        snippet TEXT,
        url TEXT,
        created_at TEXT NOT NULL,
        date TEXT NOT NULL
    );
    """)
    conn.commit()
    cur.execute("SELECT id FROM users WHERE username=?", ('admin',))
    row = cur.fetchone()
    if row is None:
        cur.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            ('admin', generate_password_hash('admin888'), datetime.utcnow().isoformat())
        )
        conn.commit()
    conn.close()

init_db()

def login_required(fn):
    def wrapper(*args, **kwargs):
        if not session.get('user'):
            return redirect(url_for('login'))
        return fn(*args, **kwargs)
    wrapper.__name__ = fn.__name__
    return wrapper

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        db = get_db()
        cur = db.execute('SELECT id, username, password_hash FROM users WHERE username=?', (username,))
        row = cur.fetchone()
        if row and check_password_hash(row['password_hash'], password):
            session['user'] = {'id': row['id'], 'username': row['username']}
            return redirect(url_for('dashboard'))
        return render_template('login.html', error='用户名或密码错误')
    if session.get('user'):
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

@app.route('/')
@login_required
def dashboard():
    return render_template('dashboard.html', results=None, keyword='')

@app.route('/search', methods=['POST'])
@login_required
def search():
    keyword = request.form.get('keyword', '').strip()
    if not keyword:
        return render_template('dashboard.html', results=[], keyword='')
    results = search_baidu(keyword)
    session['last_results'] = results
    session['last_keyword'] = keyword
    return render_template('dashboard.html', results=results, keyword=keyword)

@app.route('/save', methods=['POST'])
@login_required
def save():
    idxs = request.form.getlist('selected')
    keyword = session.get('last_keyword', '')
    results = session.get('last_results', [])
    if not results or not idxs:
        return redirect(url_for('dashboard'))
    db = get_db()
    now = datetime.utcnow().isoformat()
    date_str = datetime.utcnow().strftime('%Y-%m-%d')
    for i in idxs:
        try:
            j = int(i)
        except ValueError:
            continue
        if 0 <= j < len(results):
            r = results[j]
            db.execute(
                'INSERT INTO raw_data (keyword, title, snippet, url, created_at, date) VALUES (?, ?, ?, ?, ?, ?)',
                (keyword, r.get('title',''), r.get('snippet',''), r.get('url',''), now, date_str)
            )
    db.commit()
    return redirect(url_for('data_view'))

@app.route('/data')
@login_required
def data_view():
    q = request.args.get('q', '').strip()
    d = request.args.get('date', '').strip()
    db = get_db()
    sql = 'SELECT id, keyword, title, snippet, url, created_at, date FROM raw_data'
    params = []
    where = []
    if q:
        where.append('(keyword LIKE ? OR title LIKE ? OR snippet LIKE ? OR url LIKE ?)')
        v = f'%{q}%'
        params.extend([v, v, v, v])
    if d:
        where.append('date=?')
        params.append(d)
    if where:
        sql += ' WHERE ' + ' AND '.join(where)
    sql += ' ORDER BY created_at DESC'
    cur = db.execute(sql, tuple(params))
    rows = [dict(r) for r in cur.fetchall()]
    dates = [r['date'] for r in db.execute('SELECT DISTINCT date FROM raw_data ORDER BY date DESC').fetchall()]
    return render_template('data_view.html', rows=rows, dates=dates, q=q, d=d)

@app.route('/api/search')
@login_required
def api_search():
    keyword = request.args.get('wd', '').strip()
    results = search_baidu(keyword) if keyword else []
    return jsonify({'keyword': keyword, 'results': results})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

