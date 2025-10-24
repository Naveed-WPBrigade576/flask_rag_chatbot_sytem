# app.py
import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask_mail import Mail
from mail_utils import mail, send_magic_link, verify_token
from database import init_db, save_user ,user_exists,is_active, update_user_role, get_role, activate_user, get_all_users, save_message, load_messages
from chatbot import get_bot_reply 
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret")
# Mail config
app.config.update(
    MAIL_SERVER=os.getenv("MAIL_SERVER"),
    MAIL_PORT=int(os.getenv("MAIL_PORT") or 587),
    MAIL_USE_TLS=(os.getenv("MAIL_USE_TLS", "True").lower() in ("1","true","yes")),
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_DEFAULT_SENDER=os.getenv("MAIL_DEFAULT_SENDER", os.getenv("MAIL_USERNAME")),
)
mail.init_app(app)
# Init DB
init_db()
# Admin protection (simple password from env)
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "changeme")
# ----- Routes -----
@app.route('/')
def index():
    return redirect(url_for('login'))
# Login (user submits username + email -> only send magic link if DB has user)
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username','').strip()
        email = request.form.get('email','').strip().lower()
        if user_exists(username, email):
            link = send_magic_link(app, email)
            print("Magic link (for debug):", link)
            flash("Magic link sent to your email (check spam).", "info")
        else:
            flash("No matching user found. Contact admin.", "danger")
        return redirect(url_for('login'))
    return render_template('login.html')
# Verification link
@app.route('/verify/<token>')
def verify(token):
    email = verify_token(app, token)
    if not email:
        flash("Invalid or expired link.", "danger")
        return redirect(url_for('login'))
    activate_user(email)
    session['email'] = email
    from database import get_role
    role = get_role(email)
    if role == 'admin':
        flash("Welcome Admin! Redirecting to dashboard...", "success")
        return redirect(url_for('admin'))
    else:
        flash("Email verified — you're logged in.", "success")
        return redirect(url_for('chat'))
# Chat page
@app.route('/chat')
def chat():
    email = session.get('email')
    if not email or not is_active(email):
        flash("Please login & verify via magic link.", "warning")
        return redirect(url_for('login'))
    history = load_messages(email)
    return render_template('chat.html', email=email, history=history)
    
@app.route('/api/chat', methods=['POST'])
def api_chat():
    email = session.get('email')
    if not email or not is_active(email):
        return jsonify({"error":"unauthorized"}), 401
    data = request.get_json() or {}
    message = data.get('message','').strip()
    if not message:
        return jsonify({"error":"empty"}), 400
    save_message(email, "user", message)
    reply = get_bot_reply(message)
    save_message(email, "bot", reply)
    return jsonify({"reply": reply})
# Logout
@app.route('/logout')
def logout():
    session.pop('email', None)
    flash("Logged out.", "info")
    return redirect(url_for('login'))
# Admin
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    email = session.get('email')
    if not email or not is_active(email):
        flash("Please log in first.", "warning")
        return redirect(url_for('login'))
    from database import get_role
    role = get_role(email)
    if role != 'admin':
        flash("Access denied. Admins only!", "danger")
        return redirect(url_for('chat'))
    if request.method == 'POST':
        action = request.form.get('action')
# Add new user
        if action == 'add':
            uname = request.form.get('username', '').strip()
            uemail = request.form.get('email', '').strip().lower()
            urole = request.form.get('role', 'user')
            if uname and uemail:
                save_user(uname, uemail, urole)
                flash(f"User '{uname}' added with role '{urole}'.", "success")
 # Activate existing user
        elif action == 'activate':
            uemail = request.form.get('activate_email', '').strip().lower()
            if uemail:
                activate_user(uemail)
                flash(f"User '{uemail}' activated.", "success")
# Change user role
        elif action == 'update_role':
            uemail = request.form.get('role_email', '').strip().lower()
            new_role = request.form.get('new_role', 'user')
            if uemail:
                update_user_role(uemail, new_role)
                flash(f"Role updated for {uemail} → {new_role}.", "info")
    users = get_all_users()
    return render_template('admin.html', users=users)
# Run Flask app
if __name__ == "__main__":
    app.run(debug=True)
