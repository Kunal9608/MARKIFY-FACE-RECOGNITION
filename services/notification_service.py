import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging
import time
import os
import urllib.request
import urllib.parse
import json

logger = logging.getLogger('markify.email')


def send_attendance_alert(name, emp_id, date_str, time_str, recipient_email, contact_number,
                          status="Present", confidence="N/A", late_duration=None):
    """
    Sends a professional HTML attendance confirmation email.
    Called via FastAPI BackgroundTasks (non-blocking).
    """
    sender_email = os.getenv("EMAIL_SENDER", "kunaldixit.2995@gmail.com")
    app_password  = os.getenv("EMAIL_APP_PASSWORD", "")
    from_name     = os.getenv("EMAIL_FROM_NAME", "Markify AI")

    if not app_password:
        logger.warning("Email not sent: EMAIL_APP_PASSWORD not configured in .env")
        return

    status_color = "#10b981" if status == "Present" else "#f59e0b"
    status_dot   = "🟢" if status == "Present" else "🟡"

    late_row = ""
    if late_duration:
        late_row = f"""
        <tr>
            <td style="padding:12px 16px; border-bottom:1px solid #f0f0f0; font-weight:600; color:#6b7280; font-size:13px; width:40%;">Late By</td>
            <td style="padding:12px 16px; border-bottom:1px solid #f0f0f0; color:#f59e0b; font-weight:700; font-size:14px;">{late_duration}</td>
        </tr>"""

    html_body = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Attendance Confirmation – Markify AI</title>
</head>
<body style="margin:0;padding:0;background-color:#f1f5f9;font-family:'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;">
    <table width="100%" cellpadding="0" cellspacing="0" style="padding:40px 20px;">
        <tr><td align="center">
            <table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
                <tr>
                    <td style="background:linear-gradient(135deg,#1e3a8a,#2563eb,#3b82f6);padding:36px 40px;text-align:center;">
                        <p style="margin:0;color:rgba(255,255,255,0.7);font-size:12px;letter-spacing:3px;text-transform:uppercase;font-weight:600;">MARKIFY AI</p>
                        <h1 style="margin:10px 0 0;color:#fff;font-size:26px;font-weight:700;">Attendance Confirmed {status_dot}</h1>
                    </td>
                </tr>
                <tr>
                    <td style="padding:36px 40px;">
                        <p style="margin:0 0 8px;color:#374151;font-size:16px;">Hello, <strong style="color:#111827;">{name}</strong></p>
                        <p style="margin:0 0 28px;color:#6b7280;font-size:14px;line-height:1.6;">Your attendance has been successfully recorded by the Markify AI biometric system.</p>
                        <table width="100%" cellpadding="0" cellspacing="0" style="border:1px solid #e5e7eb;border-radius:12px;overflow:hidden;margin-bottom:28px;">
                            <tr style="background:#f8fafc;">
                                <td style="padding:12px 16px;font-weight:700;color:#374151;font-size:13px;text-transform:uppercase;letter-spacing:0.5px;">Detail</td>
                                <td style="padding:12px 16px;font-weight:700;color:#374151;font-size:13px;text-transform:uppercase;letter-spacing:0.5px;">Value</td>
                            </tr>
                            <tr>
                                <td style="padding:12px 16px;border-bottom:1px solid #f0f0f0;font-weight:600;color:#6b7280;font-size:13px;">Employee</td>
                                <td style="padding:12px 16px;border-bottom:1px solid #f0f0f0;color:#111827;font-weight:700;font-size:14px;">{name} <span style="color:#6b7280;font-weight:500;">({emp_id})</span></td>
                            </tr>
                            <tr style="background:#fafafa;">
                                <td style="padding:12px 16px;border-bottom:1px solid #f0f0f0;font-weight:600;color:#6b7280;font-size:13px;">Date</td>
                                <td style="padding:12px 16px;border-bottom:1px solid #f0f0f0;color:#111827;font-weight:600;font-size:14px;">{date_str}</td>
                            </tr>
                            <tr>
                                <td style="padding:12px 16px;border-bottom:1px solid #f0f0f0;font-weight:600;color:#6b7280;font-size:13px;">Check-in Time</td>
                                <td style="padding:12px 16px;border-bottom:1px solid #f0f0f0;color:#2563eb;font-weight:700;font-size:15px;">{time_str}</td>
                            </tr>
                            <tr style="background:#fafafa;">
                                <td style="padding:12px 16px;border-bottom:1px solid #f0f0f0;font-weight:600;color:#6b7280;font-size:13px;">Status</td>
                                <td style="padding:12px 16px;border-bottom:1px solid #f0f0f0;">
                                    <span style="background:{status_color}22;color:{status_color};border:1px solid {status_color}44;padding:4px 14px;border-radius:30px;font-size:13px;font-weight:700;">{status}</span>
                                </td>
                            </tr>
                            {late_row}
                            <tr>
                                <td style="padding:12px 16px;font-weight:600;color:#6b7280;font-size:13px;">AI Match Confidence</td>
                                <td style="padding:12px 16px;color:#10b981;font-weight:700;font-size:14px;">{confidence}</td>
                            </tr>
                        </table>
                        <p style="margin:0;color:#6b7280;font-size:13px;line-height:1.7;text-align:center;background:#f8fafc;padding:16px;border-radius:10px;border:1px solid #e5e7eb;">
                            🔒 If you did not check in, please contact your administrator immediately.
                        </p>
                    </td>
                </tr>
                <tr>
                    <td style="background:#f8fafc;padding:20px 40px;border-top:1px solid #e5e7eb;text-align:center;">
                        <p style="margin:0;color:#9ca3af;font-size:12px;">© 2026 Markify AI. All rights reserved.</p>
                    </td>
                </tr>
            </table>
        </td></tr>
    </table>
</body>
</html>"""

    msg = MIMEMultipart('alternative')
    msg['From']    = f'{from_name} <{sender_email}>'
    msg['To']      = recipient_email if recipient_email else sender_email
    msg['Subject'] = f"✅ Attendance Confirmed: {name} – {date_str}"
    msg.attach(MIMEText(html_body, 'html'))

    # Retry loop (max 2 retries)
    max_retries = 2
    for attempt in range(1, max_retries + 2):
        try:
            server = smtplib.SMTP('smtp.gmail.com', 587, timeout=10)
            server.ehlo()
            server.starttls()
            server.login(sender_email, app_password)
            server.send_message(msg)
            server.quit()
            logger.info(f"[Markify] Email sent to {recipient_email or sender_email} (attempt {attempt})")
            return
        except Exception as e:
            logger.warning(f"[Markify] Email attempt {attempt} failed: {e}")
            if attempt <= max_retries:
                time.sleep(3)
            else:
                logger.error(f"[Markify] Email permanently failed after {max_retries + 1} attempts: {e}")


def send_sms_notification(name, emp_id, date_str, time_str, contact_number):
    """
    Sends a real-time SMS alert via Fast2SMS.
    Called via FastAPI BackgroundTasks (non-blocking).
    """
    api_key = os.getenv("FAST2SMS_API_KEY")
    if not api_key:
        logger.warning("SMS not sent: FAST2SMS_API_KEY not configured in .env")
        return

    # Clean the contact number (ensure only digits, handle +91)
    clean_number = "".join(filter(str.isdigit, contact_number))
    if clean_number.startswith('91') and len(clean_number) > 10:
        clean_number = clean_number[2:]

    url = "https://www.fast2sms.com/dev/bulkV2"
    sms_body = f"Markify AI: Hello {name} ({emp_id}), your attendance is marked for {date_str} at {time_str}."

    data = urllib.parse.urlencode({
        'route': 'q',
        'message': sms_body,
        'language': 'english',
        'flash': 0,
        'numbers': clean_number
    }).encode('ascii')

    req = urllib.request.Request(url, data=data)
    req.add_header("authorization", api_key)

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            if res_data.get('return'):
                logger.info(f"[Markify] SMS sent to {clean_number}: {res_data.get('message')}")
            else:
                logger.warning(f"[Markify] SMS API error for {clean_number}: {res_data.get('message')}")
    except Exception as e:
        logger.error(f"[Markify] SMS failed for {clean_number}: {str(e)}")


def send_welcome_email(name, emp_id, role, dob, contact, email):
    """
    Sends a welcome / registration confirmation email.
    Called via FastAPI BackgroundTasks (non-blocking).
    """
    sender_email = os.getenv("EMAIL_SENDER", "kunaldixit.2995@gmail.com")
    app_password  = os.getenv("EMAIL_APP_PASSWORD", "")
    from_name     = os.getenv("EMAIL_FROM_NAME", "Markify AI")

    if not app_password:
        logger.warning("Welcome email not sent: EMAIL_APP_PASSWORD not configured in .env")
        return

    recipient = email if email else sender_email

    import datetime
    reg_date = datetime.date.today().strftime('%d %B %Y')

    html_body = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Welcome to Markify AI</title>
</head>
<body style="margin:0;padding:0;background-color:#f1f5f9;font-family:'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;">
    <table width="100%" cellpadding="0" cellspacing="0" style="padding:40px 20px;">
        <tr><td align="center">
            <table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">

                <!-- Header -->
                <tr>
                    <td style="background:linear-gradient(135deg,#1e3a8a,#2563eb,#3b82f6);padding:40px;text-align:center;">
                        <p style="margin:0 0 6px;color:rgba(255,255,255,0.7);font-size:11px;letter-spacing:3px;text-transform:uppercase;font-weight:700;">MARKIFY AI</p>
                        <h1 style="margin:0 0 8px;color:#ffffff;font-size:28px;font-weight:800;">Welcome Aboard! 🎉</h1>
                        <p style="margin:0;color:rgba(255,255,255,0.8);font-size:14px;">Your account has been created successfully.</p>
                    </td>
                </tr>

                <!-- Greeting -->
                <tr>
                    <td style="padding:36px 40px 0;">
                        <p style="margin:0 0 6px;color:#374151;font-size:16px;">Hello, <strong style="color:#1e3a8a;">{name}</strong> 👋</p>
                        <p style="margin:0;color:#6b7280;font-size:14px;line-height:1.7;">
                            You have been successfully registered on the <strong>Markify AI</strong> Smart Attendance Monitoring System.
                            Please find your registration details below. Keep this email safe for future reference.
                        </p>
                    </td>
                </tr>

                <!-- Details Table -->
                <tr>
                    <td style="padding:24px 40px;">
                        <table width="100%" cellpadding="0" cellspacing="0" style="border:1px solid #e5e7eb;border-radius:12px;overflow:hidden;">
                            <tr style="background:#eff6ff;">
                                <td style="padding:12px 16px;font-weight:700;color:#1e40af;font-size:12px;text-transform:uppercase;letter-spacing:0.8px;" colspan="2">Registration Details</td>
                            </tr>
                            <tr>
                                <td style="padding:12px 16px;border-top:1px solid #f0f0f0;font-weight:600;color:#6b7280;font-size:13px;width:40%;">Full Name</td>
                                <td style="padding:12px 16px;border-top:1px solid #f0f0f0;color:#111827;font-weight:700;font-size:14px;">{name}</td>
                            </tr>
                            <tr style="background:#fafafa;">
                                <td style="padding:12px 16px;border-top:1px solid #f0f0f0;font-weight:600;color:#6b7280;font-size:13px;">Employee ID</td>
                                <td style="padding:12px 16px;border-top:1px solid #f0f0f0;color:#2563eb;font-weight:800;font-size:15px;letter-spacing:0.5px;">{emp_id}</td>
                            </tr>
                            <tr>
                                <td style="padding:12px 16px;border-top:1px solid #f0f0f0;font-weight:600;color:#6b7280;font-size:13px;">Role</td>
                                <td style="padding:12px 16px;border-top:1px solid #f0f0f0;color:#111827;font-weight:600;font-size:14px;">{role}</td>
                            </tr>
                            <tr style="background:#fafafa;">
                                <td style="padding:12px 16px;border-top:1px solid #f0f0f0;font-weight:600;color:#6b7280;font-size:13px;">Date of Birth</td>
                                <td style="padding:12px 16px;border-top:1px solid #f0f0f0;color:#111827;font-weight:600;font-size:14px;">{dob}</td>
                            </tr>
                            <tr>
                                <td style="padding:12px 16px;border-top:1px solid #f0f0f0;font-weight:600;color:#6b7280;font-size:13px;">Contact</td>
                                <td style="padding:12px 16px;border-top:1px solid #f0f0f0;color:#111827;font-weight:600;font-size:14px;">{contact}</td>
                            </tr>
                            <tr style="background:#fafafa;">
                                <td style="padding:12px 16px;border-top:1px solid #f0f0f0;font-weight:600;color:#6b7280;font-size:13px;">Registration Date</td>
                                <td style="padding:12px 16px;border-top:1px solid #f0f0f0;color:#111827;font-weight:600;font-size:14px;">{reg_date}</td>
                            </tr>
                        </table>
                    </td>
                </tr>

                <!-- How to use -->
                <tr>
                    <td style="padding:0 40px 28px;">
                        <table width="100%" cellpadding="0" cellspacing="0" style="background:#f0fdf4;border:1px solid #bbf7d0;border-radius:12px;overflow:hidden;">
                            <tr>
                                <td style="padding:20px 24px;">
                                    <p style="margin:0 0 10px;font-weight:800;color:#166534;font-size:14px;">✅ How to Mark Your Attendance</p>
                                    <ol style="margin:0;padding-left:18px;color:#374151;font-size:13px;line-height:2;">
                                        <li>Visit the <strong>Attendance Kiosk</strong> terminal at your workplace.</li>
                                        <li>Stand in front of the camera and look directly at it.</li>
                                        <li>The system will identify you automatically using <strong>AI face recognition</strong>.</li>
                                        <li>You will receive a confirmation email each time your attendance is recorded.</li>
                                        <li>Arrive <strong>on time</strong> — late arrivals are flagged automatically.</li>
                                    </ol>
                                </td>
                            </tr>
                        </table>
                    </td>
                </tr>

                <!-- Note -->
                <tr>
                    <td style="padding:0 40px 28px;">
                        <p style="margin:0;color:#6b7280;font-size:13px;line-height:1.7;text-align:center;background:#f8fafc;padding:16px;border-radius:10px;border:1px solid #e5e7eb;">
                            🔒 If you did not expect this email or believe this is an error, please contact your administrator immediately.
                        </p>
                    </td>
                </tr>

                <!-- Footer -->
                <tr>
                    <td style="background:#f8fafc;padding:20px 40px;border-top:1px solid #e5e7eb;text-align:center;">
                        <p style="margin:0;color:#9ca3af;font-size:12px;">© 2026 Markify AI · All rights reserved.</p>
                    </td>
                </tr>

            </table>
        </td></tr>
    </table>
</body>
</html>"""

    msg = MIMEMultipart('alternative')
    msg['From']    = f'{from_name} <{sender_email}>'
    msg['To']      = recipient
    msg['Subject'] = f"🎉 Welcome to Markify AI – Registration Confirmed, {name}!"
    msg.attach(MIMEText(html_body, 'html'))

    max_retries = 2
    for attempt in range(1, max_retries + 2):
        try:
            server = smtplib.SMTP('smtp.gmail.com', 587, timeout=10)
            server.ehlo(); server.starttls()
            server.login(sender_email, app_password)
            server.send_message(msg); server.quit()
            logger.info(f"[Markify] Welcome email sent to {recipient} (attempt {attempt})")
            return
        except Exception as e:
            logger.warning(f"[Markify] Welcome email attempt {attempt} failed: {e}")
            if attempt <= max_retries:
                time.sleep(3)
            else:
                logger.error(f"[Markify] Welcome email permanently failed: {e}")
