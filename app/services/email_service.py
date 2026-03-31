import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from fastapi import HTTPException
from config.settings import settings


def _send_email(to_email: str, subject: str, html_body: str) -> None:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = settings.SMTP_FROM
    msg["To"]      = to_email
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_FROM, to_email, msg.as_string())
    except smtplib.SMTPAuthenticationError:
        raise HTTPException(status_code=500, detail="Email authentication failed.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Email error: {str(e)}")


def send_otp_email(to_email: str, otp: str, admin_name: str = "Admin") -> None:
    html_body = f"""
    <html>
    <body style="font-family: Inter, sans-serif; max-width: 480px; margin: auto; padding: 32px; background: #080f1e; color: #f0f4ff;">
        <div style="background: #0d1829; border: 1px solid rgba(255,255,255,0.07); border-radius: 16px; padding: 32px;">
            <div style="display: flex; align-items: center; gap: 12; margin-bottom: 28px;">
                <div style="width: 40px; height: 40px; background: linear-gradient(135deg, #3b6ef5, #00c4a0); border-radius: 10px; display: inline-flex; align-items: center; justify-content: center; color: white; font-weight: 700; font-size: 18px;">P</div>
                <span style="font-size: 16px; font-weight: 600; margin-left: 10px;">Pharma Portal</span>
            </div>
            <h2 style="font-size: 20px; font-weight: 700; margin-bottom: 8px;">Admin Login OTP</h2>
            <p style="color: #8b98b8; margin-bottom: 24px;">Hello <strong style="color: #f0f4ff;">{admin_name}</strong>, use this OTP to sign in:</p>
            <div style="background: rgba(59,110,245,0.1); border: 1px solid rgba(59,110,245,0.2); border-radius: 12px; padding: 24px; text-align: center; margin-bottom: 24px;">
                <div style="font-size: 40px; font-weight: 700; letter-spacing: 14px; color: #3b6ef5; font-family: monospace;">{otp}</div>
            </div>
            <p style="color: #8b98b8; font-size: 13px;">Valid for <strong style="color: #f0f4ff;">{settings.OTP_EXPIRE_MINUTES} minutes</strong> · Single use only</p>
            <p style="color: #4a5568; font-size: 12px; margin-top: 16px;">If you didn't request this, please contact your system administrator.</p>
        </div>
    </body>
    </html>
    """
    _send_email(to_email, "Your Login OTP — Pharma Portal", html_body)


def send_submission_notifications(
    employee_email: str,
    employee_name: str,
    profile_type: str,
    overall_score: float
) -> None:
    employee_html = f"""
    <html>
    <body style="font-family: Inter, sans-serif; max-width: 480px; margin: auto; padding: 32px; background: #080f1e; color: #f0f4ff;">
        <div style="background: #0d1829; border: 1px solid rgba(255,255,255,0.07); border-radius: 16px; padding: 32px;">
            <div style="margin-bottom: 24px;">
                <div style="width: 40px; height: 40px; background: linear-gradient(135deg, #3b6ef5, #00c4a0); border-radius: 10px; display: inline-flex; align-items: center; justify-content: center; color: white; font-weight: 700; font-size: 18px;">P</div>
            </div>
            <h2 style="font-size: 22px; font-weight: 700; margin-bottom: 8px;">Profile Submitted!</h2>
            <p style="color: #8b98b8; margin-bottom: 24px;">Hello <strong style="color: #f0f4ff;">{employee_name}</strong>, your onboarding profile has been received successfully.</p>
            <div style="background: rgba(0,196,160,0.1); border: 1px solid rgba(0,196,160,0.2); border-radius: 10px; padding: 16px; margin-bottom: 20px;">
                <div style="font-size: 13px; color: #8b98b8; margin-bottom: 4px;">Overall Skills Score</div>
                <div style="font-size: 32px; font-weight: 700; color: #00c4a0; font-family: monospace;">{overall_score}%</div>
            </div>
            <p style="color: #8b98b8; font-size: 13px; line-height: 1.7;">Our AI system is now analysing your profile and matching you to the most suitable role. HR will be in touch with you shortly.</p>
            <div style="margin-top: 24px; padding-top: 20px; border-top: 1px solid rgba(255,255,255,0.07);">
                <p style="color: #4a5568; font-size: 12px;">Pharma Employee Portal · Internal Use Only</p>
            </div>
        </div>
    </body>
    </html>
    """

    admin_html = f"""
    <html>
    <body style="font-family: Inter, sans-serif; max-width: 480px; margin: auto; padding: 32px; background: #080f1e; color: #f0f4ff;">
        <div style="background: #0d1829; border: 1px solid rgba(255,255,255,0.07); border-radius: 16px; padding: 32px;">
            <h2 style="font-size: 20px; font-weight: 700; margin-bottom: 16px;">New Employee Submission</h2>
            <div style="background: rgba(59,110,245,0.1); border: 1px solid rgba(59,110,245,0.2); border-radius: 10px; padding: 16px; margin-bottom: 20px;">
                <div style="margin-bottom: 8px;"><span style="color: #8b98b8; font-size: 12px;">Name</span><br/><strong style="color: #f0f4ff;">{employee_name}</strong></div>
                <div style="margin-bottom: 8px;"><span style="color: #8b98b8; font-size: 12px;">Email</span><br/><strong style="color: #f0f4ff;">{employee_email}</strong></div>
                <div style="margin-bottom: 8px;"><span style="color: #8b98b8; font-size: 12px;">Profile Type</span><br/><strong style="color: #f0f4ff;">{profile_type}</strong></div>
                <div><span style="color: #8b98b8; font-size: 12px;">Overall Score</span><br/><strong style="color: #3b6ef5; font-size: 20px; font-family: monospace;">{overall_score}%</strong></div>
            </div>
            <p style="color: #8b98b8; font-size: 13px;">Login to the admin dashboard to view the full profile and AI fitness scores.</p>
        </div>
    </body>
    </html>
    """

    try:
        _send_email(employee_email, "Profile Submitted Successfully — Pharma Portal", employee_html)
    except Exception:
        pass

    try:
        _send_email(settings.SMTP_FROM, f"New Employee Submission: {employee_name}", admin_html)
    except Exception:
        pass