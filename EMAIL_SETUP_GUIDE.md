# 📧 MedReminder Email Notification Setup Guide

## 🚀 Quick Setup

### Step 1: Configure Email Settings
1. Open `email_config.py`
2. Choose your email provider (Gmail recommended)
3. Update the configuration with your email credentials

### Step 2: Gmail Setup (Recommended)
1. **Enable 2-Factor Authentication**:
   - Go to [Google Account Security](https://myaccount.google.com/security)
   - Turn on 2-Step Verification

2. **Generate App Password**:
   - Go to Security > 2-Step Verification > App passwords
   - Select "Mail" and generate password
   - Copy the 16-character password

3. **Update Configuration**:
   ```python
   GMAIL_CONFIG = {
       'EMAIL_ADDRESS': 'your-email@gmail.com',     # Your Gmail address
       'EMAIL_PASSWORD': 'abcd efgh ijkl mnop',     # Generated app password
   }
   ```

### Step 3: Test Email System
1. Start the application
2. Login and go to "Test Notifications" page
3. Click "Test Email" to verify setup

## 📋 Features Overview

### 🎯 Family Member Selection
- **Only for me**: No family notifications
- **Select one family member**: Choose single recipient
- **Select multiple family members**: Choose multiple recipients
- **All family members**: Send to everyone in family

### 📧 Email Templates

#### 1. Normal Reminder
- Clean, professional design
- Medication details (name, dose, time)
- Three action buttons: ✅ Taken, ⏰ Snooze, ❌ Skip
- 5-minute response timeout

#### 2. Warning Email
- Sent when:
  - Snoozed more than 3 times
  - Reminder is dismissed/skipped
- Orange warning design
- Encourages immediate action

#### 3. Critical Alert
- Sent to ALL family members if no response in 5 minutes
- Red urgent design with pulsing animation
- Emergency contact information
- Immediate attention required

### 🔄 Smart Response System

#### Response Actions:
1. **✅ Taken**: Marks medication as completed
2. **⏰ Snooze**: Delays reminder by 5 minutes
3. **❌ Skip**: Marks as skipped (sends warning)

#### Escalation Logic:
1. **Initial Reminder** → Email sent with 5-minute timeout
2. **No Response** → Critical alert to all family members
3. **Multiple Snoozes** → Warning email after 3 snoozes
4. **Dismissal** → Immediate warning email

## ⚙️ Configuration Options

### Email Providers Supported:
- **Gmail** (Recommended)
- **Outlook/Hotmail**
- **Yahoo Mail**
- **Custom SMTP**

### Timing Settings:
```python
ALERT_TIMING = {
    'SNOOZE_DURATION': 300,      # 5 minutes
    'CRITICAL_ALERT_DELAY': 300, # 5 minutes
    'MAX_SNOOZE_COUNT': 3,       # Max snoozes before warning
}
```

## 🛠️ Troubleshooting

### Common Issues:

#### 1. Emails Not Sending
- ✅ Check email credentials in `email_config.py`
- ✅ Verify app password (not regular password for Gmail)
- ✅ Check spam/junk folder
- ✅ Ensure 2FA is enabled for Gmail/Yahoo

#### 2. Authentication Errors
- ✅ Use app-specific passwords for Gmail/Yahoo
- ✅ Enable "Less secure app access" for Outlook if needed
- ✅ Verify SMTP server settings

#### 3. Emails in Spam
- ✅ Add sender to contacts
- ✅ Mark as "Not Spam"
- ✅ Check email provider's spam filters

### Testing Steps:
1. **Basic Test**: Use test notification page
2. **Email Test**: Create reminder for 1 minute from now
3. **Response Test**: Click email buttons to test responses
4. **Family Test**: Add family members and test notifications

## 📱 Mobile Compatibility

### Email Templates:
- ✅ Responsive design
- ✅ Mobile-friendly buttons
- ✅ Touch-optimized interface
- ✅ Works on all email clients

### Response System:
- ✅ One-click responses from mobile
- ✅ No login required for email responses
- ✅ Immediate feedback after action

## 🔒 Security Features

### Token-Based Responses:
- ✅ Unique tokens for each email
- ✅ One-time use tokens
- ✅ Secure response tracking
- ✅ No sensitive data in URLs

### Privacy Protection:
- ✅ Encrypted email connections (TLS)
- ✅ No passwords stored in emails
- ✅ Secure response handling
- ✅ Family member privacy respected

## 📊 Monitoring & Analytics

### Response Tracking:
- ✅ Response times recorded
- ✅ Snooze count tracking
- ✅ Family member engagement
- ✅ Alert escalation history

### Data Storage:
- ✅ `email_responses.json` - Response tracking
- ✅ `reminders.json` - Reminder data
- ✅ Automatic cleanup of old responses

## 🎨 Customization

### Email Templates:
- Modify `email_templates.py` for custom designs
- Change colors, fonts, and layout
- Add custom branding or logos
- Personalize message content

### Alert Timing:
- Adjust snooze duration
- Change critical alert delay
- Modify maximum snooze count
- Customize response timeouts

## 📞 Support

### Getting Help:
1. Check this guide first
2. Test with simple reminder
3. Verify email configuration
4. Check application logs for errors

### Common Solutions:
- **Gmail**: Use app password, not regular password
- **Outlook**: May need "Less secure apps" enabled
- **Yahoo**: Requires app password with 2FA
- **Custom**: Verify SMTP settings with provider

---

## 🎉 You're All Set!

Your MedReminder email notification system is now configured with:
- ✅ Smart family member selection
- ✅ Beautiful responsive email templates
- ✅ Intelligent escalation system
- ✅ Mobile-friendly responses
- ✅ Secure token-based authentication

**Test it now**: Create a reminder for 2 minutes from now and watch the magic happen! 🚀💊
