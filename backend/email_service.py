"""
Email Service for OPT - OpenPenTest
TODO: Configure SMTP settings and uncomment to enable email notifications
"""

# import smtplib
# from email.mime.text import MIMEText
# from email.mime.multipart import MIMEMultipart
# from typing import Optional
# import os

# # Email configuration - Set these environment variables
# SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.gmail.com')
# SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
# SMTP_USER = os.getenv('SMTP_USER', '')  # Your email
# SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '')  # App password
# FROM_EMAIL = os.getenv('FROM_EMAIL', 'noreply@openpentest.com')
# FROM_NAME = os.getenv('FROM_NAME', 'OPT - OpenPenTest')

# def send_email(to: str, subject: str, body: str, html: Optional[str] = None) -> bool:
#     """
#     Send an email using SMTP
    
#     Args:
#         to: Recipient email address
#         subject: Email subject
#         body: Plain text body
#         html: Optional HTML body
    
#     Returns:
#         bool: True if email sent successfully, False otherwise
#     """
#     try:
#         # Create message
#         msg = MIMEMultipart('alternative')
#         msg['Subject'] = subject
#         msg['From'] = f"{FROM_NAME} <{FROM_EMAIL}>"
#         msg['To'] = to
        
#         # Add plain text part
#         part1 = MIMEText(body, 'plain')
#         msg.attach(part1)
        
#         # Add HTML part if provided
#         if html:
#             part2 = MIMEText(html, 'html')
#             msg.attach(part2)
        
#         # Send email
#         with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
#             server.starttls()
#             server.login(SMTP_USER, SMTP_PASSWORD)
#             server.send_message(msg)
        
#         print(f"✅ Email sent to {to}: {subject}")
#         return True
        
#     except Exception as e:
#         print(f"❌ Failed to send email to {to}: {str(e)}")
#         return False


# def send_account_pending_email(user_email: str, user_name: str) -> bool:
#     """Send email to user notifying their account is pending approval"""
#     subject = "Account Pending Approval - OPT OpenPenTest"
    
#     body = f"""
# Hi {user_name},

# Thank you for registering with OPT - OpenPenTest!

# Your account has been created successfully, but it requires administrator approval before you can access the platform.

# You will receive another email once your account has been approved.

# If you have any questions, please contact your system administrator.

# Best regards,
# OPT - OpenPenTest Team
#     """
    
#     html = f"""
# <html>
#   <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
#     <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
#       <h2 style="color: #7c3aed;">Account Pending Approval</h2>
#       <p>Hi <strong>{user_name}</strong>,</p>
#       <p>Thank you for registering with <strong>OPT - OpenPenTest</strong>!</p>
#       <p>Your account has been created successfully, but it requires administrator approval before you can access the platform.</p>
#       <p>You will receive another email once your account has been approved.</p>
#       <p>If you have any questions, please contact your system administrator.</p>
#       <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
#       <p style="color: #666; font-size: 12px;">
#         Best regards,<br>
#         OPT - OpenPenTest Team
#       </p>
#     </div>
#   </body>
# </html>
#     """
    
#     return send_email(user_email, subject, body, html)


# def send_account_approved_email(user_email: str, user_name: str, max_scans: int) -> bool:
#     """Send email to user notifying their account has been approved"""
#     subject = "Account Approved - OPT OpenPenTest"
    
#     body = f"""
# Hi {user_name},

# Great news! Your account has been approved by an administrator.

# You can now log in to OPT - OpenPenTest and start using the platform.

# Your account details:
# - Maximum scans per day: {max_scans}

# Visit: http://localhost:3000/auth/login

# Best regards,
# OPT - OpenPenTest Team
#     """
    
#     html = f"""
# <html>
#   <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
#     <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
#       <h2 style="color: #10b981;">Account Approved!</h2>
#       <p>Hi <strong>{user_name}</strong>,</p>
#       <p>Great news! Your account has been approved by an administrator.</p>
#       <p>You can now log in to <strong>OPT - OpenPenTest</strong> and start using the platform.</p>
#       <div style="background: #f3f4f6; padding: 15px; border-radius: 5px; margin: 20px 0;">
#         <p style="margin: 0;"><strong>Your account details:</strong></p>
#         <ul style="margin: 10px 0;">
#           <li>Maximum scans per day: <strong>{max_scans}</strong></li>
#         </ul>
#       </div>
#       <a href="http://localhost:3000/auth/login" 
#          style="display: inline-block; background: #7c3aed; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; margin: 10px 0;">
#         Log In Now
#       </a>
#       <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
#       <p style="color: #666; font-size: 12px;">
#         Best regards,<br>
#         OPT - OpenPenTest Team
#       </p>
#     </div>
#   </body>
# </html>
#     """
    
#     return send_email(user_email, subject, body, html)


# def send_account_rejected_email(user_email: str, user_name: str, reason: Optional[str] = None) -> bool:
#     """Send email to user notifying their account has been rejected"""
#     subject = "Account Registration Not Approved - OPT OpenPenTest"
    
#     reason_text = f"\n\nReason: {reason}" if reason else ""
    
#     body = f"""
# Hi {user_name},

# Unfortunately, your account registration was not approved by an administrator.{reason_text}

# If you believe this is a mistake or have questions, please contact your system administrator.

# Best regards,
# OPT - OpenPenTest Team
#     """
    
#     html = f"""
# <html>
#   <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
#     <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
#       <h2 style="color: #ef4444;">Account Registration Not Approved</h2>
#       <p>Hi <strong>{user_name}</strong>,</p>
#       <p>Unfortunately, your account registration was not approved by an administrator.</p>
#       {f'<div style="background: #fef2f2; border-left: 4px solid #ef4444; padding: 15px; margin: 20px 0;"><p style="margin: 0; color: #991b1b;"><strong>Reason:</strong> {reason}</p></div>' if reason else ''}
#       <p>If you believe this is a mistake or have questions, please contact your system administrator.</p>
#       <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
#       <p style="color: #666; font-size: 12px;">
#         Best regards,<br>
#         OPT - OpenPenTest Team
#       </p>
#     </div>
#   </body>
# </html>
#     """
    
#     return send_email(user_email, subject, body, html)


# def send_admin_new_user_notification(admin_email: str, user_name: str, user_email: str) -> bool:
#     """Send email to admin notifying about new user registration"""
#     subject = "New User Registration Pending Approval - OPT OpenPenTest"
    
#     body = f"""
# Hello Administrator,

# A new user has registered and is waiting for approval:

# Name: {user_name}
# Email: {user_email}

# Please review and approve/reject this registration in the admin panel.

# Visit: http://localhost:3000/dashboard/admin/users

# Best regards,
# OPT - OpenPenTest System
#     """
    
#     html = f"""
# <html>
#   <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
#     <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
#       <h2 style="color: #7c3aed;">New User Registration Pending</h2>
#       <p>Hello Administrator,</p>
#       <p>A new user has registered and is waiting for approval:</p>
#       <div style="background: #f3f4f6; padding: 15px; border-radius: 5px; margin: 20px 0;">
#         <p style="margin: 5px 0;"><strong>Name:</strong> {user_name}</p>
#         <p style="margin: 5px 0;"><strong>Email:</strong> {user_email}</p>
#       </div>
#       <p>Please review and approve/reject this registration in the admin panel.</p>
#       <a href="http://localhost:3000/dashboard/admin/users" 
#          style="display: inline-block; background: #7c3aed; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; margin: 10px 0;">
#         Review in Admin Panel
#       </a>
#       <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
#       <p style="color: #666; font-size: 12px;">
#         Best regards,<br>
#         OPT - OpenPenTest System
#       </p>
#     </div>
#   </body>
# </html>
#     """
    
#     return send_email(admin_email, subject, body, html)


# Example usage (commented out):
# if __name__ == "__main__":
#     # Test sending emails
#     send_account_pending_email("user@example.com", "John Doe")
#     send_account_approved_email("user@example.com", "John Doe", 10)
#     send_account_rejected_email("user@example.com", "John Doe", "Invalid email domain")
#     send_admin_new_user_notification("admin@example.com", "John Doe", "user@example.com")
