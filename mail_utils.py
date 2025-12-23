# mail_utils.py
from flask_mail import Mail, Message               #flask_mail is flask extension for sending emails 
from itsdangerous import URLSafeTimedSerializer    # secure token generation
from flask import url_for
mail = Mail()

def send_magic_link(app, email):
    s = URLSafeTimedSerializer(app.config['SECRET_KEY'])
    token = s.dumps(email, salt='email-confirm')
    link = url_for('verify', token=token, _external=True)
    subject = "Your magic login link"
    body = f"Click this link to login to the chatbot:\n\n{link}\n\nThis link expires in 1 hour."
    msg = Message(subject=subject, recipients=[email], body=body)
    mail.send(msg)
    return link  

def verify_token(app, token, max_age=3600):
    s = URLSafeTimedSerializer(app.config['SECRET_KEY'])
    try:
        email = s.loads(token, salt='email-confirm', max_age=max_age)
    except Exception:
        return None
    return email



