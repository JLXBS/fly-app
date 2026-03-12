import os
import psycopg2
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# 从环境变量获取数据库连接 URL
DATABASE_URL = os.environ.get('DATABASE_URL')

def get_db_connection():
    """创建数据库连接"""
    conn = psycopg2.connect(DATABASE_URL, sslmode='require')
    return conn

def init_db():
    """初始化数据库表"""
    conn = get_db_connection()
    cur = conn.cursor()
    
    # 创建 users 表
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(80) UNIQUE NOT NULL,
            email VARCHAR(120) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL
        )
    ''')
    
    conn.commit()
    cur.close()
    conn.close()

@app.before_request
def setup():
    """首次请求时初始化数据库"""
    init_db()

@app.route('/')
def index():
    if 'user_id' in session:
        return f"<h1>欢迎回来！</h1><p>用户ID: {session['user_id']}</p><a href='/logout'>退出登录</a>"
    return "<h1>Flask + PostgreSQL on Fly.io</h1><a href='/register'>注册</a> | <a href='/login'>登录</a>"

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if not username or not email or not password:
            flash('请填写所有字段')
            return render_template('register.html')
        
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            
            # 检查用户名是否已存在
            cur.execute('SELECT id FROM users WHERE username = %s', (username,))
            if cur.fetchone():
                flash('用户名已存在')
                return render_template('register.html')
            
            # 插入新用户
            password_hash = generate_password_hash(password)
            cur.execute(
                'INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)',
                (username, email, password_hash)
            )
            conn.commit()
            cur.close()
            conn.close()
            
            flash('注册成功！请登录。')
            return redirect(url_for('login'))
            
        except Exception as e:
            flash(f'注册失败: {str(e)}')
            return render_template('register.html')
    
    return "<form method='post'><h2>注册</h2><input name='username' placeholder='用户名' required><br><input name='email' type='email' placeholder='邮箱' required><br><input name='password' type='password' placeholder='密码' required><br><button type='submit'>注册</button></form><a href='/'>返回首页</a>"

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute('SELECT id, password_hash FROM users WHERE username = %s', (username,))
            user = cur.fetchone()
            cur.close()
            conn.close()
            
            if user and check_password_hash(user[1], password):
                session['user_id'] = user[0]
                return redirect(url_for('index'))
            else:
                flash('用户名或密码错误')
                
        except Exception as e:
            flash(f'登录失败: {str(e)}')
    
    return "<form method='post'><h2>登录</h2><input name='username' placeholder='用户名' required><br><input name='password' type='password' placeholder='密码' required><br><button type='submit'>登录</button></form><a href='/'>返回首页</a>"

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    # 本地开发时使用
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=True)