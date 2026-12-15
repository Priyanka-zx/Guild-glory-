import os, sqlite3, secrets, hashlib, hmac
from functools import wraps
from pathlib import Path
from flask import Flask, request, redirect, url_for, session, flash, render_template_string, abort

BASE = Path(__file__).resolve().parent
DATA = Path(os.environ.get('DATA_DIR', '/data'))
try: DATA.mkdir(parents=True, exist_ok=True)
except Exception: DATA = BASE / 'data'; DATA.mkdir(exist_ok=True)
DB = DATA / 'arrow_head.db'
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=os.environ.get('RAILWAY_ENVIRONMENT') is not None)
OWNER_USER = os.environ.get('OWNER_USERNAME', 'ALOK')
OWNER_PASS = os.environ.get('OWNER_PASSWORD', 'ASHU')

SCHEMA="CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, salt TEXT NOT NULL, pw TEXT NOT NULL, role TEXT NOT NULL, credits INTEGER NOT NULL DEFAULT 0, created TEXT DEFAULT CURRENT_TIMESTAMP);"
def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; c.execute(SCHEMA); c.commit(); return c
def hashpw(password, salt=None):
    salt=salt or secrets.token_hex(16); return salt, hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 240000).hex()
def init():
    c=db(); row=c.execute('SELECT id FROM users WHERE username=?',(OWNER_USER,)).fetchone()
    if not row:
        salt,pw=hashpw(OWNER_PASS); c.execute('INSERT INTO users(username,salt,pw,role,credits) VALUES(?,?,?,?,?)',(OWNER_USER,salt,pw,'owner',999999)); c.commit()
    c.close()
init()
def current_user():
    if not session.get('uid'): return None
    c=db(); u=c.execute('SELECT id,username,role,credits FROM users WHERE id=?',(session['uid'],)).fetchone(); c.close(); return u
def login_required(fn):
    @wraps(fn)
    def w(*a,**k):
        if not current_user(): return redirect(url_for('login'))
        return fn(*a,**k)
    return w
def owner_required(fn):
    @wraps(fn)
    def w(*a,**k):
        u=current_user()
        if not u: return redirect(url_for('login'))
        if u['role']!='owner': abort(403)
        return fn(*a,**k)
    return w
STYLE='''<style>*{box-sizing:border-box}body{margin:0;background:#080d18;color:#eaf1ff;font:15px Arial,sans-serif}.wrap{max-width:1000px;margin:35px auto;padding:18px}.card{background:#111b2d;border:1px solid #263955;border-radius:16px;padding:22px;margin:14px 0;box-shadow:0 12px 35px #0005}.brand{font-size:28px;font-weight:800;letter-spacing:2px;color:#76e4d3}.muted{color:#9fb0c9}input,select{width:100%;padding:12px;margin:7px 0 14px;background:#091322;color:white;border:1px solid #344965;border-radius:9px}button,.btn{background:#67d9c7;color:#07131c;border:0;border-radius:9px;padding:11px 16px;font-weight:700;cursor:pointer;text-decoration:none;display:inline-block}button.danger{background:#ff7d8b}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:10px;border-bottom:1px solid #293a53}a{color:#7ee8da}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}.stat{font-size:27px;font-weight:800}.msg{color:#ffcf76}.top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}'''
PAGE='''<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><title>ARROW HEAD</title>'''+STYLE+'''</head><body><div class="wrap"><div class="top"><div><div class="brand">ARROW HEAD</div><div class="muted">Frontend Developer: Ashu · Backend Developer: Komal</div></div>{% if user %}<div>{{user.username}} · {{user.role|title}} · Credits: {{user.credits}} &nbsp; <a href="/logout">Logout</a></div>{% endif %}</div>{% with messages=get_flashed_messages() %}{% for m in messages %}<p class="msg">{{m}}</p>{% endfor %}{% endwith %}{{body|safe}}</div></body></html>'''
def page(body, **ctx): return render_template_string(PAGE, body=render_template_string(body, **ctx), user=current_user())
@app.get('/')
def home():
    if not current_user(): return redirect('/login')
    u=current_user()
    c=db(); count=c.execute('SELECT COUNT(*) n FROM users').fetchone()['n']; c.close()
    body='''<div class="card"><h2>Dashboard</h2><div class="grid"><div><div class="muted">Your role</div><div class="stat">{{u.role|title}}</div></div><div><div class="muted">Available credits</div><div class="stat">{{u.credits}}</div></div><div><div class="muted">Saved accounts</div><div class="stat">{{accounts}}</div></div>{% if u.role=="owner" %}<div><div class="muted">Platform users</div><div class="stat">{{users}}</div></div>{% endif %}</div></div><div class="card"><h3>Original project integration</h3><p>Project files from the supplied Python source are included. This dashboard currently provides secure account-file viewing and user/credit administration.</p><p class="muted">Account generation, proxy-based registration, guild joining and automated BR-rank actions are not exposed from the web panel.</p><a class="btn" href="/accounts">View saved accounts</a></div>{% if u.role=="owner" %}<div class="card"><h3>Owner controls</h3><a class="btn" href="/users">Manage users & credits</a></div>{% endif %}'''
    accfile=BASE/'accs.txt'; accounts=0
    if accfile.exists(): accounts=sum(1 for x in accfile.read_text(errors='ignore').splitlines() if x.strip() and not x.startswith('#'))
    return page(body,u=u,accounts=accounts,users=count)
@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        name=request.form.get('username','').strip(); pw=request.form.get('password','')
        c=db(); u=c.execute('SELECT * FROM users WHERE username=?',(name,)).fetchone(); c.close()
        if u and hmac.compare_digest(hashpw(pw,u['salt'])[1],u['pw']): session.clear(); session['uid']=u['id']; return redirect('/')
        flash('Invalid username or password.')
    return page('''<div class="card" style="max-width:430px;margin:55px auto"><h2>Login</h2><form method="post"><label>Username</label><input name="username" required autocomplete="username"><label>Password</label><input type="password" name="password" required autocomplete="current-password"><button>Login</button></form></div>''')
@app.get('/logout')
def logout(): session.clear(); return redirect('/login')
@app.get('/accounts')
@login_required
def accounts():
    rows=[]; f=BASE/'accs.txt'
    if f.exists():
        for line in f.read_text(errors='ignore').splitlines():
            parts=line.strip().split('|')
            if len(parts)>=3 and parts[0].upper()!='UID': rows.append((parts[0],parts[2]))
    body='''<div class="card"><h2>Saved Accounts</h2><p class="muted">Passwords and tokens are deliberately not displayed.</p><table><tr><th>#</th><th>UID</th><th>Region</th></tr>{% for uid,region in rows %}<tr><td>{{loop.index}}</td><td>{{uid}}</td><td>{{region}}</td></tr>{% else %}<tr><td colspan="3">No saved accounts found in accs.txt.</td></tr>{% endfor %}</table><p><a href="/">Back to dashboard</a></p></div>'''
    return page(body,rows=rows)
@app.route('/users',methods=['GET','POST'])
@owner_required
def users():
    c=db()
    if request.method=='POST':
        action=request.form.get('action')
        if action=='create':
            name=request.form.get('username','').strip(); pw=request.form.get('password',''); role=request.form.get('role','user'); credits=request.form.get('credits','0')
            try:
                n=int(credits)
                if not name or len(name)>40 or len(pw)<8 or role not in ('user','admin') or n<0: raise ValueError()
                salt,ph=hashpw(pw); c.execute('INSERT INTO users(username,salt,pw,role,credits) VALUES(?,?,?,?,?)',(name,salt,ph,role,n)); c.commit(); flash('User created.')
            except sqlite3.IntegrityError: flash('Username already exists.')
            except Exception: flash('Check username, password (minimum 8 characters), role and credits.')
        elif action=='credit':
            try:
                uid=int(request.form['id']); n=int(request.form['credits']);
                if n<0: raise ValueError()
                c.execute('UPDATE users SET credits=? WHERE id=? AND role!=\'owner\'',(n,uid)); c.commit(); flash('Credits updated.')
            except Exception: flash('Invalid credit value.')
        elif action=='delete':
            try: c.execute('DELETE FROM users WHERE id=? AND role!=\'owner\'',(int(request.form['id']),)); c.commit(); flash('User deleted.')
            except Exception: flash('Could not delete user.')
    rows=c.execute('SELECT id,username,role,credits,created FROM users ORDER BY id').fetchall(); c.close()
    body='''<div class="card"><h2>Create user / admin</h2><form method="post"><input type="hidden" name="action" value="create"><label>Username</label><input name="username" required><label>Password (minimum 8 characters)</label><input type="password" name="password" minlength="8" required><label>Role</label><select name="role"><option value="user">User</option><option value="admin">Admin</option></select><label>Initial credits</label><input type="number" min="0" name="credits" value="0"><button>Create account</button></form></div><div class="card"><h2>Users & credits</h2><table><tr><th>Username</th><th>Role</th><th>Credits</th><th>Update credits</th><th>Delete</th></tr>{% for x in rows %}<tr><td>{{x.username}}</td><td>{{x.role}}</td><td>{{x.credits}}</td><td>{% if x.role!='owner' %}<form method="post"><input type="hidden" name="action" value="credit"><input type="hidden" name="id" value="{{x.id}}"><input style="width:90px" type="number" min="0" name="credits" value="{{x.credits}}"><button>Save</button></form>{% else %}—{% endif %}</td><td>{% if x.role!='owner' %}<form method="post" onsubmit="return confirm('Delete this user?')"><input type="hidden" name="action" value="delete"><input type="hidden" name="id" value="{{x.id}}"><button class="danger">Delete</button></form>{% else %}—{% endif %}</td></tr>{% endfor %}</table><p><a href="/">Back</a></p></div>'''
    return page(body,rows=rows)
@app.get('/health')
def health(): return {'ok':True,'app':'ARROW HEAD'}
