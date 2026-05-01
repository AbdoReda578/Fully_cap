"""
Gmail OAuth 2.0 Service for MedReminder
Handles secure email sending using Google's OAuth 2.0
"""

import smtplib
import json
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
from datetime import datetime, timedelta
import threading

class GmailOAuthService:
    def __init__(self, config):
        self.email_address = config.get('EMAIL_ADDRESS')
        self.client_id = config.get('CLIENT_ID')
        self.client_secret = config.get('CLIENT_SECRET')
        self.refresh_token = config.get('REFRESH_TOKEN')
        self.access_token = None
        self.token_expires_at = None
        
    def get_access_token(self):
        """Get or refresh access token"""
        if self.access_token and self.token_expires_at:
            if datetime.now() < self.token_expires_at:
                return self.access_token
        
        # Refresh the access token
        return self.refresh_access_token()
    
    def refresh_access_token(self):
        """Refresh the access token using refresh token"""
        try:
            print(f"🔄 Refreshing access token...")
            print(f"   Client ID: {self.client_id[:20]}...")
            print(f"   Refresh Token: {self.refresh_token[:20]}...")

            url = 'https://oauth2.googleapis.com/token'
            data = {
                'client_id': self.client_id,
                'client_secret': self.client_secret,
                'refresh_token': self.refresh_token,
                'grant_type': 'refresh_token'
            }

            response = requests.post(url, data=data)
            print(f"   Response status: {response.status_code}")

            if response.status_code == 200:
                token_data = response.json()
                self.access_token = token_data['access_token']
                expires_in = token_data.get('expires_in', 3600)
                self.token_expires_at = datetime.now() + timedelta(seconds=expires_in - 60)
                print(f"✅ Access token refreshed successfully")
                print(f"   New token: {self.access_token[:20]}...")
                print(f"   Expires at: {self.token_expires_at}")
                return self.access_token
            else:
                print(f"❌ Failed to refresh token: {response.status_code}")
                print(f"   Response: {response.text}")
                return None

        except Exception as e:
            print(f"❌ Error refreshing access token: {e}")
            return None
    
    def send_email(self, to_email, subject, html_content):
        """Send email using Gmail API directly (more reliable than SMTP OAuth)"""
        try:
            print(f"📧 Sending Gmail API email to: {to_email}")

            access_token = self.get_access_token()
            if not access_token:
                raise Exception("Failed to get access token")

            print(f"🔑 Got access token: {access_token[:20]}...")

            # Create email message in RFC 2822 format
            message = MIMEMultipart('alternative')
            message['From'] = self.email_address
            message['To'] = to_email
            message['Subject'] = subject

            # Add HTML content
            html_part = MIMEText(html_content, 'html')
            message.attach(html_part)

            # Encode message for Gmail API
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')

            print(f"📝 Message encoded, sending via Gmail API...")

            # Send via Gmail API
            api_url = 'https://gmail.googleapis.com/gmail/v1/users/me/messages/send'
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            data = {
                'raw': raw_message
            }

            response = requests.post(api_url, headers=headers, json=data)

            if response.status_code == 200:
                print(f"✅ Gmail API email sent successfully to {to_email}")
                return True
            else:
                print(f"❌ Gmail API error: {response.status_code}")
                print(f"   Response: {response.text}")
                return False

        except Exception as e:
            print(f"❌ Failed to send Gmail API email to {to_email}: {str(e)}")
            return False
    
    def generate_oauth_string(self, email, access_token):
        """Generate OAuth string for SMTP authentication"""
        auth_bytes = f'user={email}\x01auth=Bearer {access_token}\x01\x01'.encode('utf-8')
        return base64.b64encode(auth_bytes).decode('utf-8')
    
    def send_email_async(self, to_email, subject, html_content):
        """Send email asynchronously"""
        def send_email():
            self.send_email(to_email, subject, html_content)
        
        email_thread = threading.Thread(target=send_email)
        email_thread.daemon = True
        email_thread.start()


def setup_gmail_oauth():
    """
    Setup instructions for Gmail OAuth 2.0
    This function provides step-by-step instructions
    """
    instructions = """
    🔧 Gmail OAuth 2.0 Setup Instructions:
    
    1. Go to Google Cloud Console: https://console.cloud.google.com/
    2. Create a new project or select existing one
    3. Enable Gmail API:
       - Go to APIs & Services > Library
       - Search for "Gmail API"
       - Click Enable
    
    4. Create OAuth 2.0 Credentials:
       - Go to APIs & Services > Credentials
       - Click "Create Credentials" > "OAuth 2.0 Client IDs"
       - Choose "Desktop application"
       - Name it "MedReminder"
       - Download the JSON file
    
    5. Get Refresh Token:
       - Use the provided script to get refresh token
       - This requires one-time user consent
    
    6. Update email_config.py with:
       - CLIENT_ID
       - CLIENT_SECRET  
       - REFRESH_TOKEN
    """
    return instructions


def get_oauth_credentials_interactive():
    """
    Interactive script to get OAuth credentials
    Run this once to get the refresh token
    """
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        
        SCOPES = ['https://www.googleapis.com/auth/gmail.send']
        
        print("🔐 Starting Gmail OAuth setup...")
        print("📋 Make sure you have:")
        print("   1. Created Google Cloud Project")
        print("   2. Enabled Gmail API")
        print("   3. Created OAuth 2.0 credentials")
        print("   4. Downloaded credentials.json file")
        print()
        
        credentials_file = input("📁 Enter path to your credentials.json file: ")
        
        flow = InstalledAppFlow.from_client_secrets_file(credentials_file, SCOPES)
        creds = flow.run_local_server(port=0)
        
        print("\n✅ OAuth setup successful!")
        print("📋 Add these to your email_config.py:")
        print(f"   CLIENT_ID: '{creds.client_id}'")
        print(f"   CLIENT_SECRET: '{creds.client_secret}'")
        print(f"   REFRESH_TOKEN: '{creds.refresh_token}'")
        
        return {
            'client_id': creds.client_id,
            'client_secret': creds.client_secret,
            'refresh_token': creds.refresh_token
        }
        
    except ImportError:
        print("❌ Missing required packages. Install with:")
        print("   pip install google-auth google-auth-oauthlib google-auth-httplib2")
        return None
    except Exception as e:
        print(f"❌ Error during OAuth setup: {e}")
        return None


if __name__ == "__main__":
    print("🚀 Gmail OAuth 2.0 Setup for MedReminder")
    print("=" * 50)
    print(setup_gmail_oauth())
    print("\n" + "=" * 50)
    
    setup = input("\n🤔 Do you want to run the interactive setup now? (y/n): ")
    if setup.lower() == 'y':
        get_oauth_credentials_interactive()
    else:
        print("📝 Follow the instructions above to set up Gmail OAuth manually.")
