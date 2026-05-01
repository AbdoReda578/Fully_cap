#!/usr/bin/env python3
"""
Gmail OAuth 2.0 Setup Script for MedReminder
Run this script to set up Gmail OAuth credentials
"""

import json
import os
import webbrowser
from urllib.parse import urlencode, parse_qs
from urllib.request import urlopen, Request
import base64

def print_banner():
    print("=" * 60)
    print("🚀 Gmail OAuth 2.0 Setup for MedReminder")
    print("=" * 60)
    print()

def print_instructions():
    print("📋 STEP-BY-STEP SETUP INSTRUCTIONS:")
    print()
    print("1️⃣  Go to Google Cloud Console:")
    print("    https://console.cloud.google.com/")
    print()
    print("2️⃣  Create or Select Project:")
    print("    - Click 'Select a project' → 'New Project'")
    print("    - Name: 'MedReminder' → Create")
    print()
    print("3️⃣  Enable Gmail API:")
    print("    - Go to 'APIs & Services' → 'Library'")
    print("    - Search 'Gmail API' → Click it → Enable")
    print()
    print("4️⃣  Create OAuth Credentials:")
    print("    - Go to 'APIs & Services' → 'Credentials'")
    print("    - Click '+ CREATE CREDENTIALS' → 'OAuth 2.0 Client IDs'")
    print("    - Application type: 'Desktop application'")
    print("    - Name: 'MedReminder Desktop'")
    print("    - Click 'Create'")
    print()
    print("5️⃣  Download Credentials:")
    print("    - Click the download button (⬇️) next to your credential")
    print("    - Save as 'credentials.json' in this folder")
    print()
    print("=" * 60)

def check_credentials_file():
    """Check if credentials.json exists"""
    if os.path.exists('credentials.json'):
        print("✅ Found credentials.json file!")
        return True
    else:
        print("❌ credentials.json not found!")
        print("📁 Please download it from Google Cloud Console and save it here.")
        return False

def load_credentials():
    """Load credentials from JSON file"""
    try:
        with open('credentials.json', 'r') as f:
            creds = json.load(f)
        
        if 'installed' in creds:
            client_info = creds['installed']
        elif 'web' in creds:
            client_info = creds['web']
        else:
            raise ValueError("Invalid credentials format")
        
        return {
            'client_id': client_info['client_id'],
            'client_secret': client_info['client_secret'],
            'auth_uri': client_info['auth_uri'],
            'token_uri': client_info['token_uri']
        }
    except Exception as e:
        print(f"❌ Error loading credentials: {e}")
        return None

def get_authorization_url(client_id):
    """Generate authorization URL"""
    params = {
        'client_id': client_id,
        'redirect_uri': 'http://localhost:8080',
        'scope': 'https://www.googleapis.com/auth/gmail.send',
        'response_type': 'code',
        'access_type': 'offline',
        'prompt': 'consent'
    }
    
    auth_url = 'https://accounts.google.com/o/oauth2/auth?' + urlencode(params)
    return auth_url

def exchange_code_for_tokens(code, client_id, client_secret):
    """Exchange authorization code for tokens"""
    try:
        data = {
            'code': code,
            'client_id': client_id,
            'client_secret': client_secret,
            'redirect_uri': 'http://localhost:8080',
            'grant_type': 'authorization_code'
        }
        
        # Convert data to URL-encoded format
        post_data = urlencode(data).encode('utf-8')
        
        # Create request
        req = Request('https://oauth2.googleapis.com/token', data=post_data)
        req.add_header('Content-Type', 'application/x-www-form-urlencoded')
        
        # Make request
        with urlopen(req) as response:
            result = json.loads(response.read().decode('utf-8'))
        
        return result
    except Exception as e:
        print(f"❌ Error exchanging code for tokens: {e}")
        return None

def update_config_file(client_id, client_secret, refresh_token):
    """Update email_config.py with OAuth credentials"""
    try:
        # Read current config
        with open('email_config.py', 'r') as f:
            content = f.read()
        
        # Replace placeholders
        content = content.replace('REPLACE_WITH_CLIENT_ID', client_id)
        content = content.replace('REPLACE_WITH_CLIENT_SECRET', client_secret)
        content = content.replace('REPLACE_WITH_REFRESH_TOKEN', refresh_token)
        
        # Write updated config
        with open('email_config.py', 'w') as f:
            f.write(content)
        
        print("✅ Updated email_config.py with OAuth credentials!")
        return True
    except Exception as e:
        print(f"❌ Error updating config file: {e}")
        return False

def main():
    print_banner()
    
    # Check if credentials file exists
    if not check_credentials_file():
        print()
        print("🔧 Please complete the setup steps:")
        print_instructions()
        return
    
    # Load credentials
    creds = load_credentials()
    if not creds:
        return
    
    print("📧 Setting up OAuth for the email configured in email_config.py")
    print()
    
    # Generate authorization URL
    auth_url = get_authorization_url(creds['client_id'])
    
    print("🌐 Opening authorization URL in your browser...")
    print("   If it doesn't open automatically, copy this URL:")
    print(f"   {auth_url}")
    print()
    
    # Open browser
    try:
        webbrowser.open(auth_url)
    except:
        pass
    
    print("📋 After authorizing:")
    print("   1. You'll be redirected to localhost:8080")
    print("   2. Copy the 'code' parameter from the URL")
    print("   3. The URL will look like: http://localhost:8080/?code=XXXXX")
    print()
    
    # Get authorization code from user
    auth_code = input("🔑 Paste the authorization code here: ").strip()
    
    if not auth_code:
        print("❌ No authorization code provided!")
        return
    
    print("🔄 Exchanging code for tokens...")
    
    # Exchange code for tokens
    tokens = exchange_code_for_tokens(auth_code, creds['client_id'], creds['client_secret'])
    
    if not tokens:
        return
    
    if 'refresh_token' not in tokens:
        print("❌ No refresh token received!")
        print("   This might happen if you've authorized this app before.")
        print("   Try revoking access at: https://myaccount.google.com/permissions")
        print("   Then run this script again.")
        return
    
    print("✅ Successfully obtained tokens!")
    print()
    
    # Update config file
    success = update_config_file(
        creds['client_id'],
        creds['client_secret'],
        tokens['refresh_token']
    )
    
    if success:
        print("🎉 Gmail OAuth setup complete!")
        print()
        print("📋 Next steps:")
        print("   1. Restart your Flask application")
        print("   2. Go to Test Notification page")
        print("   3. Status should show 'Gmail OAuth 2.0' ✅")
        print("   4. Send test emails to verify it works!")
        print()
        print("🗑️  You can now delete credentials.json (optional)")
    else:
        print("❌ Failed to update configuration file")
        print("📋 Manual setup required:")
        print(f"   CLIENT_ID: {creds['client_id']}")
        print(f"   CLIENT_SECRET: {creds['client_secret']}")
        print(f"   REFRESH_TOKEN: {tokens['refresh_token']}")

if __name__ == "__main__":
    main()
