# app.py

from flask import Flask, request, render_template
import mysql.connector
import os
import smtplib
import ssl
from email.mime.text import MIMEText
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

# Flask app
app = Flask(__name__)

# IMPORTANT: Database configuration from your .env file
db_config = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "emergency_app")
}

# IMPORTANT: Gmail configuration from your .env file
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD") # This must be an App Password
RECEIVER_EMAILS = os.getenv("SECURITY_EMAILS", "").split(",")
RECEIVER_EMAILS = [email.strip() for email in RECEIVER_EMAILS if email.strip()]
# You can add more email addresses here for parents, faculty, etc.

def send_alert_email(emergency_type, location):
    if not SENDER_EMAIL or not SENDER_PASSWORD:
        print("Error: SENDER_EMAIL or SENDER_PASSWORD not configured.")
        return

    subject = f"URGENT: Emergency Alert - {emergency_type}"
    body = f"An emergency alert has been sent from your campus.\n\nType: {emergency_type}\nLocation: {location}\n\nPlease respond immediately."

    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = SENDER_EMAIL
    msg['To'] = os.getenv("SECURITY_EMAIL")  # single receiver

    context = ssl.create_default_context()

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.sendmail(SENDER_EMAIL, os.getenv("SECURITY_EMAIL"), msg.as_string())
            print(f"Email sent to {os.getenv('SECURITY_EMAIL')}")
    except Exception as e:
        print(f"Failed to send email: {e}")


@app.route("/")
def index():
    # Renders the index.html template that extends from base.html
    return render_template("index.html")

@app.route("/alert", methods=["POST"])
def alert():
    # Get form data from the user's POST request
    emergency_type = request.form.get("emergency_type")
    location = request.form.get("location")

    # Connect to MySQL and save the alert
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO alerts (emergency_type, location) VALUES (%s, %s)",
            (emergency_type, location)
        )
        conn.commit()
        cursor.close()
        conn.close()
        print(f"Alert saved to database: Type='{emergency_type}', Location='{location}'")
    except Exception as e:
        # If the database connection fails, return an error message
        print(f"Error saving alert to database: {e}")
        return f"<h2>Error saving alert:</h2><pre>{e}</pre>"

    # Send the email alerts
    send_alert_email(emergency_type, location)

    # Return a success message to the user
    return f"""
    <div class="container text-center mt-5">
        <h2 class="text-success mb-3"> Alert Sent!</h2>
        <p><strong>Emergency Type:</strong> {emergency_type}</p>
        <p><strong>Location:</strong> {location}</p>
        <p>Notifications sent to security and faculty.</p>
        <p class="mt-4"><a href="/" class="btn btn-secondary">Back to Home</a></p>
    </div>
    """

if __name__ == "__main__":
    app.run(debug=True)
