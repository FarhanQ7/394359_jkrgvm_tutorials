import secrets
import string
import datetime
import os

class CredentialLogger:
    """
    Helper class to generate and log credentials for automated tests.
    """
    
    @staticmethod
    def generate_password(length=12):
        """Generates a secure random password."""
        alphabet = string.ascii_letters + string.digits + "!@#$%"
        password = ''.join(secrets.choice(alphabet) for i in range(length))
        return password

    @staticmethod
    def log_credentials(email, password, job_url, filepath="created_credentials.txt"):
        """Logs the generated credentials to a local file."""
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] User: {email} | Pass: {password} | Job: {job_url}\n"
        
        # Append to file
        with open(filepath, "a") as f:
            f.write(log_entry)
            
        print(f"✅ Credentials logged to {filepath}")
        return log_entry
