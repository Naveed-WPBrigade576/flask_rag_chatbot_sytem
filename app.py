# import module 
import os
import json
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash, Response, stream_with_context
from mail_utils import mail, send_magic_link, verify_token
from database import init_db, save_user ,user_exists,is_active, update_user_role, get_role, get_all_users, save_message, load_messages, update_user_status, delete_user, delete_messages
from chatbot import ask_chatbot
load_dotenv()

#build flask app
app = Flask(__name__)
#get secret key from .env for flask app session security /flask generate secret-key
app.secret_key = os.getenv("SECRET_KEY") or os.urandom(24)
# Mail config used flask configuration dictionary 
app.config.update(
    MAIL_SERVER=os.getenv("MAIL_SERVER"),
    MAIL_PORT=int(os.getenv("MAIL_PORT") or 587),
    MAIL_USE_TLS=(os.getenv("MAIL_USE_TLS", "True").lower() in ("1","true","yes")),
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_DEFAULT_SENDER=os.getenv("MAIL_DEFAULT_SENDER", os.getenv("MAIL_USERNAME")),
)
# used mail object contect with flask app 
mail.init_app(app)
# Initialize database 
init_db()
# ----- Routes -----
# Home page redirects to login page 
@app.route('/')
def index():
    return redirect(url_for('login'))
# API endpoint for Login (user submits username + email -> only send magic link if DB has user)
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
# API endpoint foruser click on email link to verify 
@app.route('/verify/<token>')
def verify(token):
    email = verify_token(app, token)
    if not email:
        flash("Invalid or expired link.", "danger")
        return redirect(url_for('login'))
    update_user_status(email, "active")
    session['email'] = email
    role = get_role(email)
    if role == 'admin':
        flash("Welcome Admin! Redirecting to dashboard...", "success")
        return redirect(url_for('admin'))
    else:
        flash("Email verified — you're logged in.", "success")
        return redirect(url_for('chat'))
# API endpoint for open Chat page
@app.route('/chat')
def chat():
    email = session.get('email')
    if not email or not is_active(email):
        flash("Please login & verify via magic link.", "warning")
        return redirect(url_for('login'))
    history = load_messages(email)
    return render_template('chat.html', email=email, history=history)
# API endpoint for secure chat with authentication 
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
    reply = ask_chatbot(message, stream=False)
    save_message(email, "bot", reply)
    return jsonify({"reply": reply})
#API endpoint for  Logout
@app.route('/logout')
def logout():
    email = session.get('email')
    if email:
        delete_messages(email)
    session.pop('email', None)
    flash("Logged out.", "info")
    return redirect(url_for('login'))
# API endpoint for Admin
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    email = session.get('email')
    if not email or not is_active(email):
        flash("Please log in first.", "warning")
        return redirect(url_for('login'))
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
            ustatus = request.form.get('status', 'inactive')
            if uname and uemail:
                save_user(uname, uemail, urole, ustatus)
                flash(f"User '{uname}' added with role '{urole}' and status '{ustatus}'.", "success")

# Change user role
        elif action == 'update_role':
            uemail = request.form.get('role_email', '').strip().lower()
            new_role = request.form.get('new_role', 'user')
            if uemail:
                update_user_role(uemail, new_role)
                flash(f"Role updated for {uemail} → {new_role}.", "info")
# Update user status (activate/deactivate)
        elif action == 'update_status':
            uemail = request.form.get('status_email', '').strip().lower()
            new_status = request.form.get('new_status', '')
            if uemail and new_status in ['active', 'inactive']:
                update_user_status(uemail, new_status)
                flash(f"User {uemail} status updated to {new_status}.", "success")
# Delete user
        elif action == 'delete_user':
            uemail = request.form.get('delete_email', '').strip().lower()
            if uemail:
                delete_user(uemail)
                flash(f"User {uemail} has been deleted.", "warning")
    users = get_all_users()
    return render_template('admin.html', users=users)


# API endpoint used  for streaming chat/typing effect 
@app.route("/stream", methods=["POST"])
def stream():
    email = session.get('email')
    if not email or not is_active(email):
         return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json()
    query = data.get("query", "")
    
    # 1. Save User Message in messages table of chatbot.db when user conversation with chatbot
    save_message(email, "user", query)

    def generate():
        full_reply = []
        try:
            for token in ask_chatbot(query, stream=True):
                if token:
                    full_reply.append(token)
                    payload = json.dumps({"text": token})
                    yield f"data: {payload}\n\n"
        except Exception as e:
            err_payload = json.dumps({"text": f"Error: {str(e)}"})
            yield f"data: {err_payload}\n\n"
        
        yield "data: [DONE]\n\n"
        
        # 2. Save Bot Reply (Accumulated) in messages table of chatbot.db when user conversation with chatbot
        save_message(email, "bot", "".join(full_reply))

    response = Response(stream_with_context(generate()),
       mimetype="text/event-stream")
    response.headers["Cache-Control"] = "no-cache"
    response.headers["X-Accel-Buffering"] = "no"
    response.headers["Content-Type"] = "text/event-stream"
    return response
# Run Flask app directly with this file
if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)


