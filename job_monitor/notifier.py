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
        html = "<html><body>"
        html += "<h2>Daily Procurement Job Report</h2>"
        html += f"<p>Found {len(jobs)} new jobs.</p>"
        
        for job in jobs:
            html += "<hr>"
            html += f"<h3>{job['role']} at {job['company']}</h3>"
            html += "<h4>Responsibilities:</h4>"
            html += "<ul>"
            for resp in job['responsibilities']:
                html += f"<li>{resp}</li>"
            html += "</ul>"
            html += f"<p><a href='{job['link']}'>View Job Posting</a></p>"
        
        html += "</body></html>"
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
