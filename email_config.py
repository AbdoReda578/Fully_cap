"""
Email configuration for MedReminder.

This file is safe to commit. Set real credentials via environment variables
or in a local-only `email_config.local.py` file.
"""

import os

# Gmail OAuth 2.0 Configuration (Modern and secure)
GMAIL_OAUTH_CONFIG = {
    'EMAIL_ADDRESS': os.getenv('MEDREMINDER_EMAIL_ADDRESS', 'REPLACE_WITH_EMAIL_ADDRESS'),
    'CLIENT_ID': os.getenv('MEDREMINDER_GMAIL_CLIENT_ID', 'REPLACE_WITH_CLIENT_ID'),
    'CLIENT_SECRET': os.getenv('MEDREMINDER_GMAIL_CLIENT_SECRET', 'REPLACE_WITH_CLIENT_SECRET'),
    'REFRESH_TOKEN': os.getenv('MEDREMINDER_GMAIL_REFRESH_TOKEN', 'REPLACE_WITH_REFRESH_TOKEN'),
    'USE_OAUTH': os.getenv('MEDREMINDER_GMAIL_USE_OAUTH', '1') == '1'
}

# Gmail Configuration (Legacy)
GMAIL_CONFIG = {
    'SMTP_SERVER': 'smtp.gmail.com',
    'SMTP_PORT': 587,
    'EMAIL_ADDRESS': os.getenv('MEDREMINDER_EMAIL_ADDRESS', 'REPLACE_WITH_EMAIL_ADDRESS'),
    'EMAIL_PASSWORD': os.getenv('MEDREMINDER_GMAIL_APP_PASSWORD', 'REPLACE_WITH_APP_PASSWORD'),
    'USE_TLS': True
}

# Outlook/Hotmail Configuration
OUTLOOK_CONFIG = {
    'SMTP_SERVER': 'smtp-mail.outlook.com',
    'SMTP_PORT': 587,
    'EMAIL_ADDRESS': os.getenv('MEDREMINDER_OUTLOOK_EMAIL', 'REPLACE_WITH_OUTLOOK_EMAIL'),
    'EMAIL_PASSWORD': os.getenv('MEDREMINDER_OUTLOOK_PASSWORD', 'REPLACE_WITH_OUTLOOK_PASSWORD'),
    'USE_TLS': True
}

# Yahoo Configuration
YAHOO_CONFIG = {
    'SMTP_SERVER': 'smtp.mail.yahoo.com',
    'SMTP_PORT': 587,
    'EMAIL_ADDRESS': os.getenv('MEDREMINDER_YAHOO_EMAIL', 'REPLACE_WITH_YAHOO_EMAIL'),
    'EMAIL_PASSWORD': os.getenv('MEDREMINDER_YAHOO_APP_PASSWORD', 'REPLACE_WITH_YAHOO_APP_PASSWORD'),
    'USE_TLS': True
}

# Custom SMTP Configuration
CUSTOM_CONFIG = {
    'SMTP_SERVER': os.getenv('MEDREMINDER_SMTP_SERVER', 'REPLACE_WITH_SMTP_SERVER'),
    'SMTP_PORT': int(os.getenv('MEDREMINDER_SMTP_PORT', '587')),
    'EMAIL_ADDRESS': os.getenv('MEDREMINDER_SMTP_EMAIL', 'REPLACE_WITH_SMTP_EMAIL'),
    'EMAIL_PASSWORD': os.getenv('MEDREMINDER_SMTP_PASSWORD', 'REPLACE_WITH_SMTP_PASSWORD'),
    'USE_TLS': os.getenv('MEDREMINDER_SMTP_USE_TLS', '1') == '1'
}

# Choose which configuration to use using env var MEDREMINDER_EMAIL_PROVIDER
# Supported values: gmail_oauth, gmail, outlook, yahoo, custom
CONFIG_OPTIONS = {
    'gmail_oauth': GMAIL_OAUTH_CONFIG,
    'gmail': GMAIL_CONFIG,
    'outlook': OUTLOOK_CONFIG,
    'yahoo': YAHOO_CONFIG,
    'custom': CUSTOM_CONFIG,
}

ACTIVE_CONFIG = CONFIG_OPTIONS.get(
    os.getenv('MEDREMINDER_EMAIL_PROVIDER', 'gmail_oauth').lower(),
    GMAIL_OAUTH_CONFIG,
)

# Email Settings
EMAIL_SETTINGS = {
    'SENDER_NAME': os.getenv('MEDREMINDER_SENDER_NAME', 'MedReminder'),
    'REPLY_TO': os.getenv('MEDREMINDER_REPLY_TO') or None,
    'MAX_RETRIES': int(os.getenv('MEDREMINDER_EMAIL_MAX_RETRIES', '3')),
    'RETRY_DELAY': int(os.getenv('MEDREMINDER_EMAIL_RETRY_DELAY', '5')),
}

# Alert timing (seconds)
ALERT_TIMING = {
    'SNOOZE_DURATION': int(os.getenv('MEDREMINDER_SNOOZE_DURATION', '300')),
    'CRITICAL_ALERT_DELAY': int(os.getenv('MEDREMINDER_CRITICAL_ALERT_DELAY', '300')),
    'MAX_SNOOZE_COUNT': int(os.getenv('MEDREMINDER_MAX_SNOOZE_COUNT', '3')),
}
