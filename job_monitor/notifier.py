import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

logger = logging.getLogger(__name__)

class JobNotifier:
    def __init__(self):
        self.email_user = os.getenv("EMAIL_USER")
        self.email_pass = os.getenv("EMAIL_PASS")
        self.email_to = os.getenv("EMAIL_TO", self.email_user) # Default to self
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))

    def format_email(self, jobs):
        html = """
        <html>
        <head>
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 800px;
                    margin: 0 auto;
                    padding: 20px;
                    background-color: #f5f5f5;
                }}
                .container {{
                    background-color: white;
                    border-radius: 8px;
                    padding: 30px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                }}
                .header {{
                    border-bottom: 3px solid #2563eb;
                    padding-bottom: 15px;
                    margin-bottom: 25px;
                }}
                .header h1 {{
                    margin: 0;
                    color: #1e40af;
                    font-size: 28px;
                }}
                .total-count {{
                    background-color: #dbeafe;
                    border-left: 4px solid #2563eb;
                    padding: 15px;
                    margin-bottom: 25px;
                    border-radius: 4px;
                }}
                .total-count p {{
                    margin: 0;
                    font-size: 18px;
                    font-weight: 600;
                    color: #1e40af;
                }}
                .job-card {{
                    border: 1px solid #e5e7eb;
                    border-radius: 6px;
                    padding: 20px;
                    margin-bottom: 20px;
                    background-color: #fafafa;
                }}
                .job-card:hover {{
                    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                    transition: box-shadow 0.3s ease;
                }}
                .job-title {{
                    font-size: 20px;
                    color: #111827;
                    margin: 0 0 10px 0;
                }}
                .company-name {{
                    color: #6b7280;
                    font-size: 16px;
                    margin-bottom: 10px;
                }}
                .role-badge {{
                    display: inline-block;
                    padding: 4px 12px;
                    border-radius: 12px;
                    font-size: 12px;
                    font-weight: 600;
                    margin-bottom: 15px;
                }}
                .role-ic {{
                    background-color: #d1fae5;
                    color: #065f46;
                }}
                .role-management {{
                    background-color: #fce7f3;
                    color: #9f1239;
                }}
                .role-unknown {{
                    background-color: #e5e7eb;
                    color: #4b5563;
                }}
                .responsibilities {{
                    margin: 15px 0;
                }}
                .responsibilities h4 {{
                    font-size: 14px;
                    color: #6b7280;
                    margin-bottom: 8px;
                    text-transform: uppercase;
                    letter-spacing: 0.5px;
                }}
                .responsibilities ul {{
                    margin: 0;
                    padding-left: 20px;
                }}
                .responsibilities li {{
                    margin-bottom: 6px;
                    color: #374151;
                }}
                .job-link {{
                    display: inline-block;
                    margin-top: 15px;
                    padding: 10px 20px;
                    background-color: #2563eb;
                    color: white !important;
                    text-decoration: none;
                    border-radius: 6px;
                    font-weight: 500;
                }}
                .job-link:hover {{
                    background-color: #1d4ed8;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>📋 Daily Procurement Job Report</h1>
                </div>
                
                <div class="total-count">
                    <p>🎯 {total_count} new procurement roles posted in the last 24 hours</p>
                </div>
        """.format(total_count=len(jobs))
        
        for job in jobs:
            role_type = job.get('role_type', 'Unknown')
            badge_class = 'role-ic' if 'IC' in role_type or 'Individual' in role_type else ('role-management' if 'Management' in role_type else 'role-unknown')
            
            html += f"""
                <div class="job-card">
                    <h2 class="job-title">{job['role']}</h2>
                    <p class="company-name">📍 {job['company']}</p>
                    <span class="role-badge {badge_class}">{role_type}</span>
                    
                    <div class="responsibilities">
                        <h4>Key Responsibilities:</h4>
                        <ul>
            """
            
            for resp in job['responsibilities']:
                html += f"<li>{resp}</li>\n"
            
            html += f"""
                        </ul>
                    </div>
                    
                    <a href="{job['link']}" class="job-link">View Full Job Posting →</a>
                </div>
            """
        
        html += """
            </div>
        </body>
        </html>
        """
        return html

    def send_email(self, jobs):
        if not self.email_user or not self.email_pass:
            logger.warning("Email credentials not set. Cannot send email.")
            return

        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"Procurement Jobs Report - {len(jobs)} New Listings"
        msg["From"] = self.email_user
        msg["To"] = self.email_to

        html_content = self.format_email(jobs)
        part = MIMEText(html_content, "html")
        msg.attach(part)

        try:
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email_user, self.email_pass)
                server.sendmail(self.email_user, self.email_to, msg.as_string())
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            raise
