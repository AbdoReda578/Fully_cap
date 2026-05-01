"""
Email Templates for MedReminder Notification System
"""
from datetime import datetime

def get_normal_template(reminder_data, response_token):
    """Normal medication reminder email template"""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Medication Reminder - MedReminder</title>
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f8fafc;
            }}
            .container {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                border-radius: 20px;
                padding: 0;
                overflow: hidden;
                box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
            }}
            .header {{
                background: rgba(255, 255, 255, 0.1);
                backdrop-filter: blur(10px);
                padding: 2rem;
                text-align: center;
                color: white;
            }}
            .header h1 {{
                margin: 0;
                font-size: 2rem;
                font-weight: 700;
            }}
            .header .icon {{
                font-size: 3rem;
                margin-bottom: 1rem;
            }}
            .content {{
                background: white;
                padding: 2rem;
            }}
            .medication-card {{
                background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
                color: white;
                padding: 1.5rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
            }}
            .medication-card h2 {{
                margin: 0 0 1rem 0;
                font-size: 1.8rem;
            }}
            .medication-details {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 1rem;
                margin: 1rem 0;
            }}
            .detail-item {{
                background: rgba(255, 255, 255, 0.2);
                padding: 0.8rem;
                border-radius: 8px;
                text-align: center;
            }}
            .detail-label {{
                font-size: 0.9rem;
                opacity: 0.9;
                margin-bottom: 0.3rem;
            }}
            .detail-value {{
                font-size: 1.1rem;
                font-weight: 600;
            }}
            .actions {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 1rem;
                margin: 2rem 0;
            }}
            .btn {{
                display: inline-block;
                padding: 1rem 1.5rem;
                text-decoration: none;
                border-radius: 10px;
                font-weight: 600;
                text-align: center;
                transition: all 0.3s ease;
                font-size: 1rem;
            }}
            .btn-accept {{
                background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%);
                color: white;
            }}
            .btn-snooze {{
                background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
                color: white;
            }}
            .btn-reject {{
                background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
                color: white;
            }}
            .footer {{
                background: #f3f4f6;
                padding: 1.5rem;
                text-align: center;
                color: #6b7280;
                font-size: 0.9rem;
            }}
            .urgent-note {{
                background: rgba(239, 68, 68, 0.1);
                border: 1px solid rgba(239, 68, 68, 0.3);
                color: #dc2626;
                padding: 1rem;
                border-radius: 8px;
                margin: 1rem 0;
                text-align: center;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <div class="icon">💊</div>
                <h1>Medication Reminder</h1>
                <p>It's time for your medication!</p>
            </div>
            
            <div class="content">
                <div class="medication-card">
                    <h2>{reminder_data['med_name']}</h2>
                    <div class="medication-details">
                        <div class="detail-item">
                            <div class="detail-label">Dose</div>
                            <div class="detail-value">{reminder_data['dose']}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Time</div>
                            <div class="detail-value">{reminder_data['time']}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">For</div>
                            <div class="detail-value">{reminder_data.get('for_user', 'You')}</div>
                        </div>
                    </div>
                </div>
                
                <p>Please respond to this reminder by clicking one of the buttons below:</p>
                
                <div class="actions">
                    <a href="http://localhost:3006/email-response/{response_token}/accept" class="btn btn-accept">
                        ✅ Taken
                    </a>
                    <a href="http://localhost:3006/email-response/{response_token}/snooze" class="btn btn-snooze">
                        ⏰ Snooze 5min
                    </a>
                    <a href="http://localhost:3006/email-response/{response_token}/reject" class="btn btn-reject">
                        ❌ Skip
                    </a>
                </div>
                
                <p style="font-size: 0.9rem; color: #6b7280; text-align: center;">
                    If you don't respond within 5 minutes, we'll send an urgent alert to all family members.
                </p>
            </div>
            
            <div class="footer">
                <p>This is an automated message from MedReminder</p>
                <p>Stay healthy and never miss a dose! 💙</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_warning_template(reminder_data, response_token, warning_type, snooze_count=0):
    """Warning email template for multiple snoozes or dismissals"""
    warning_messages = {
        'multiple_snooze': f"⚠️ You've snoozed this reminder {snooze_count} times. Please take your medication soon!",
        'dismissed': "⚠️ This reminder was dismissed. Please ensure you've taken your medication."
    }
    
    warning_message = warning_messages.get(warning_type, "⚠️ Please pay attention to this medication reminder.")
    
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>⚠️ Medication Warning - MedReminder</title>
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f8fafc;
            }}
            .container {{
                background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
                border-radius: 20px;
                padding: 0;
                overflow: hidden;
                box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
            }}
            .header {{
                background: rgba(255, 255, 255, 0.1);
                backdrop-filter: blur(10px);
                padding: 2rem;
                text-align: center;
                color: white;
            }}
            .header h1 {{
                margin: 0;
                font-size: 2rem;
                font-weight: 700;
            }}
            .header .icon {{
                font-size: 3rem;
                margin-bottom: 1rem;
            }}
            .content {{
                background: white;
                padding: 2rem;
            }}
            .warning-banner {{
                background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
                color: white;
                padding: 1.5rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
                font-size: 1.1rem;
                font-weight: 600;
            }}
            .medication-card {{
                background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
                color: white;
                padding: 1.5rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
            }}
            .medication-card h2 {{
                margin: 0 0 1rem 0;
                font-size: 1.8rem;
            }}
            .medication-details {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 1rem;
                margin: 1rem 0;
            }}
            .detail-item {{
                background: rgba(255, 255, 255, 0.2);
                padding: 0.8rem;
                border-radius: 8px;
                text-align: center;
            }}
            .detail-label {{
                font-size: 0.9rem;
                opacity: 0.9;
                margin-bottom: 0.3rem;
            }}
            .detail-value {{
                font-size: 1.1rem;
                font-weight: 600;
            }}
            .actions {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 1rem;
                margin: 2rem 0;
            }}
            .btn {{
                display: inline-block;
                padding: 1rem 1.5rem;
                text-decoration: none;
                border-radius: 10px;
                font-weight: 600;
                text-align: center;
                transition: all 0.3s ease;
                font-size: 1rem;
            }}
            .btn-accept {{
                background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%);
                color: white;
            }}
            .btn-snooze {{
                background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
                color: white;
            }}
            .btn-reject {{
                background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
                color: white;
            }}
            .footer {{
                background: #f3f4f6;
                padding: 1.5rem;
                text-align: center;
                color: #6b7280;
                font-size: 0.9rem;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <div class="icon">⚠️</div>
                <h1>Medication Warning</h1>
                <p>Important reminder about your medication</p>
            </div>
            
            <div class="content">
                <div class="warning-banner">
                    {warning_message}
                </div>
                
                <div class="medication-card">
                    <h2>{reminder_data['med_name']}</h2>
                    <div class="medication-details">
                        <div class="detail-item">
                            <div class="detail-label">Dose</div>
                            <div class="detail-value">{reminder_data['dose']}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Time</div>
                            <div class="detail-value">{reminder_data['time']}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">For</div>
                            <div class="detail-value">{reminder_data.get('for_user', 'You')}</div>
                        </div>
                    </div>
                </div>
                
                <p><strong>Please take action now to ensure your health and safety:</strong></p>
                
                <div class="actions">
                    <a href="http://localhost:3006/email-response/{response_token}/accept" class="btn btn-accept">
                        ✅ Taken Now
                    </a>
                    <a href="http://localhost:3006/email-response/{response_token}/snooze" class="btn btn-snooze">
                        ⏰ Final Snooze
                    </a>
                    <a href="http://localhost:3006/email-response/{response_token}/reject" class="btn btn-reject">
                        ❌ Skip (Not Recommended)
                    </a>
                </div>
            </div>
            
            <div class="footer">
                <p>This is an automated warning from MedReminder</p>
                <p>Your health is our priority! 💙</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_critical_template(reminder_data, family_members):
    """Critical alert email template for family members"""
    family_list = ", ".join(family_members) if family_members else "Family members"
    
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>🚨 URGENT: Medication Alert - MedReminder</title>
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f8fafc;
            }}
            .container {{
                background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
                border-radius: 20px;
                padding: 0;
                overflow: hidden;
                box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
                animation: pulse 2s infinite;
            }}
            @keyframes pulse {{
                0%, 100% {{ transform: scale(1); }}
                50% {{ transform: scale(1.02); }}
            }}
            .header {{
                background: rgba(255, 255, 255, 0.1);
                backdrop-filter: blur(10px);
                padding: 2rem;
                text-align: center;
                color: white;
            }}
            .header h1 {{
                margin: 0;
                font-size: 2rem;
                font-weight: 700;
            }}
            .header .icon {{
                font-size: 3rem;
                margin-bottom: 1rem;
                animation: flash 1s infinite;
            }}
            @keyframes flash {{
                0%, 100% {{ opacity: 1; }}
                50% {{ opacity: 0.5; }}
            }}
            .content {{
                background: white;
                padding: 2rem;
            }}
            .critical-banner {{
                background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
                color: white;
                padding: 2rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
                font-size: 1.2rem;
                font-weight: 700;
                border: 3px solid #fca5a5;
            }}
            .medication-card {{
                background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
                color: white;
                padding: 1.5rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
            }}
            .medication-card h2 {{
                margin: 0 0 1rem 0;
                font-size: 1.8rem;
            }}
            .medication-details {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 1rem;
                margin: 1rem 0;
            }}
            .detail-item {{
                background: rgba(255, 255, 255, 0.2);
                padding: 0.8rem;
                border-radius: 8px;
                text-align: center;
            }}
            .detail-label {{
                font-size: 0.9rem;
                opacity: 0.9;
                margin-bottom: 0.3rem;
            }}
            .detail-value {{
                font-size: 1.1rem;
                font-weight: 600;
            }}
            .action-needed {{
                background: rgba(239, 68, 68, 0.1);
                border: 2px solid #ef4444;
                color: #dc2626;
                padding: 1.5rem;
                border-radius: 10px;
                margin: 2rem 0;
                text-align: center;
                font-weight: 600;
            }}
            .contact-info {{
                background: #f3f4f6;
                padding: 1.5rem;
                border-radius: 10px;
                margin: 1.5rem 0;
            }}
            .footer {{
                background: #f3f4f6;
                padding: 1.5rem;
                text-align: center;
                color: #6b7280;
                font-size: 0.9rem;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <div class="icon">🚨</div>
                <h1>URGENT MEDICATION ALERT</h1>
                <p>Immediate attention required!</p>
            </div>
            
            <div class="content">
                <div class="critical-banner">
                    🚨 CRITICAL ALERT 🚨<br>
                    No response to medication reminder for over 5 minutes!
                </div>
                
                <div class="medication-card">
                    <h2>{reminder_data['med_name']}</h2>
                    <div class="medication-details">
                        <div class="detail-item">
                            <div class="detail-label">Dose</div>
                            <div class="detail-value">{reminder_data['dose']}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Scheduled Time</div>
                            <div class="detail-value">{reminder_data['time']}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Patient</div>
                            <div class="detail-value">{reminder_data.get('for_user', 'Family Member')}</div>
                        </div>
                    </div>
                </div>
                
                <div class="action-needed">
                    <h3>⚠️ IMMEDIATE ACTION REQUIRED</h3>
                    <p>The patient has not responded to their medication reminder. Please:</p>
                    <ul style="text-align: left; margin: 1rem 0;">
                        <li>Contact them immediately</li>
                        <li>Verify they have taken their medication</li>
                        <li>Ensure they are safe and well</li>
                        <li>Help them respond to future reminders</li>
                    </ul>
                </div>
                
                <div class="contact-info">
                    <h4>📞 Emergency Contacts</h4>
                    <p><strong>Patient:</strong> {reminder_data.get('for_user', 'N/A')}</p>
                    <p><strong>Family Members:</strong> {family_list}</p>
                    <p><strong>Time of Alert:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                </div>
            </div>
            
            <div class="footer">
                <p><strong>This is an automated CRITICAL alert from MedReminder</strong></p>
                <p>Please respond immediately to ensure patient safety! 🚨</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_critical_no_response_template(reminder_data, family_members):
    """Critical alert for no response within 5 minutes"""
    family_list = ", ".join(family_members) if family_members else "Family members"

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>🚨 CRITICAL: No Response - MedReminder</title>
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f8fafc;
            }}
            .container {{
                background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%);
                border-radius: 20px;
                padding: 0;
                overflow: hidden;
                box-shadow: 0 20px 40px rgba(0, 0, 0, 0.2);
                animation: urgentPulse 2s infinite;
            }}
            @keyframes urgentPulse {{
                0%, 100% {{ transform: scale(1); box-shadow: 0 20px 40px rgba(220, 38, 38, 0.2); }}
                50% {{ transform: scale(1.02); box-shadow: 0 25px 50px rgba(220, 38, 38, 0.4); }}
            }}
            .header {{
                background: rgba(255, 255, 255, 0.1);
                backdrop-filter: blur(10px);
                padding: 2rem;
                text-align: center;
                color: white;
            }}
            .header h1 {{
                margin: 0;
                font-size: 2rem;
                font-weight: 700;
                animation: flash 1s infinite;
            }}
            @keyframes flash {{
                0%, 100% {{ opacity: 1; }}
                50% {{ opacity: 0.7; }}
            }}
            .header .icon {{
                font-size: 4rem;
                margin-bottom: 1rem;
                animation: shake 0.5s infinite;
            }}
            @keyframes shake {{
                0%, 100% {{ transform: translateX(0); }}
                25% {{ transform: translateX(-5px); }}
                75% {{ transform: translateX(5px); }}
            }}
            .content {{
                background: white;
                padding: 2rem;
            }}
            .critical-banner {{
                background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%);
                color: white;
                padding: 2rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
                font-size: 1.3rem;
                font-weight: 700;
                border: 3px solid #fca5a5;
                animation: borderPulse 1s infinite;
            }}
            @keyframes borderPulse {{
                0%, 100% {{ border-color: #fca5a5; }}
                50% {{ border-color: #ef4444; }}
            }}
            .medication-card {{
                background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
                color: white;
                padding: 1.5rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
            }}
            .medication-card h2 {{
                margin: 0 0 1rem 0;
                font-size: 1.8rem;
            }}
            .emergency-actions {{
                background: rgba(220, 38, 38, 0.1);
                border: 2px solid #dc2626;
                color: #991b1b;
                padding: 2rem;
                border-radius: 15px;
                margin: 2rem 0;
                text-align: center;
                font-weight: 600;
            }}
            .contact-info {{
                background: #fef2f2;
                border: 1px solid #fecaca;
                padding: 1.5rem;
                border-radius: 10px;
                margin: 1.5rem 0;
            }}
            .contact-info h4 {{
                color: #991b1b;
                margin-bottom: 0.5rem;
            }}
            .footer {{
                background: #f3f4f6;
                padding: 1.5rem;
                text-align: center;
                color: #6b7280;
                font-size: 0.9rem;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <div class="icon">🚨</div>
                <h1>CRITICAL ALERT</h1>
                <p>NO RESPONSE TO MEDICATION REMINDER</p>
            </div>

            <div class="content">
                <div class="critical-banner">
                    🚨 URGENT: NO RESPONSE FOR 5+ MINUTES 🚨<br>
                    Patient has not responded to medication reminder
                </div>

                <div class="medication-card">
                    <h2>{reminder_data['med_name']}</h2>
                    <p><strong>Dose:</strong> {reminder_data['dose']}</p>
                    <p><strong>Scheduled Time:</strong> {reminder_data['time']}</p>
                    <p><strong>Patient:</strong> {reminder_data.get('for_user', 'Family Member')}</p>
                </div>

                <div class="emergency-actions">
                    <h3>🚨 IMMEDIATE ACTION REQUIRED</h3>
                    <p><strong>The patient has not responded to their medication reminder.</strong></p>
                    <ul style="text-align: left; margin: 1rem 0;">
                        <li><strong>📞 Call them immediately</strong></li>
                        <li><strong>🏥 Check if they need medical assistance</strong></li>
                        <li><strong>💊 Verify medication was taken</strong></li>
                        <li><strong>👨‍⚕️ Contact doctor if concerned</strong></li>
                    </ul>
                </div>

                <div class="contact-info">
                    <h4>📞 Emergency Information</h4>
                    <p><strong>Patient:</strong> {reminder_data.get('for_user', 'N/A')}</p>
                    <p><strong>Family Members:</strong> {family_list}</p>
                    <p><strong>Alert Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                    <p><strong>Medication:</strong> {reminder_data['med_name']} ({reminder_data['dose']})</p>
                </div>
            </div>

            <div class="footer">
                <p><strong>🚨 CRITICAL HEALTH ALERT from MedReminder 🚨</strong></p>
                <p>Please respond immediately to ensure patient safety!</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_warning_rejected_template(reminder_data, response_token):
    """Warning email template when user rejects taking medication"""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>⚠️ Medication Rejected - MedReminder</title>
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f8fafc;
            }}
            .container {{
                background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
                border-radius: 20px;
                padding: 0;
                overflow: hidden;
                box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
            }}
            .header {{
                background: rgba(255, 255, 255, 0.1);
                backdrop-filter: blur(10px);
                padding: 2rem;
                text-align: center;
                color: white;
            }}
            .header h1 {{
                margin: 0;
                font-size: 2rem;
                font-weight: 700;
            }}
            .header .icon {{
                font-size: 3rem;
                margin-bottom: 1rem;
            }}
            .content {{
                background: white;
                padding: 2rem;
            }}
            .rejection-banner {{
                background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
                color: white;
                padding: 2rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
                font-size: 1.2rem;
                font-weight: 700;
            }}
            .medication-card {{
                background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
                color: white;
                padding: 1.5rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
            }}
            .medication-card h2 {{
                margin: 0 0 1rem 0;
                font-size: 1.8rem;
            }}
            .actions {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 1rem;
                margin: 2rem 0;
            }}
            .btn {{
                display: inline-block;
                padding: 1rem 1.5rem;
                text-decoration: none;
                border-radius: 10px;
                font-weight: 600;
                text-align: center;
                transition: all 0.3s ease;
                font-size: 1rem;
            }}
            .btn-accept {{
                background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%);
                color: white;
            }}
            .btn-reschedule {{
                background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
                color: white;
            }}
            .footer {{
                background: #f3f4f6;
                padding: 1.5rem;
                text-align: center;
                color: #6b7280;
                font-size: 0.9rem;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <div class="icon">⚠️</div>
                <h1>Medication Rejected</h1>
                <p>Important health concern</p>
            </div>

            <div class="content">
                <div class="rejection-banner">
                    🚫 MEDICATION DOSE REJECTED<br>
                    This medication was marked as "skipped" or "rejected"
                </div>

                <div class="medication-card">
                    <h2>{reminder_data['med_name']}</h2>
                    <p><strong>Dose:</strong> {reminder_data['dose']}</p>
                    <p><strong>Scheduled Time:</strong> {reminder_data['time']}</p>
                    <p><strong>Patient:</strong> {reminder_data.get('for_user', 'Family Member')}</p>
                </div>

                <p><strong>⚠️ Health Concern:</strong> Skipping prescribed medications can be dangerous and may affect your health and recovery. Please consider:</p>

                <ul style="margin: 1rem 0; padding-left: 2rem; color: #666;">
                    <li>Consult with your doctor if you're experiencing side effects</li>
                    <li>Don't stop medications without medical advice</li>
                    <li>Consider rescheduling if timing is inconvenient</li>
                    <li>Contact family members if you need support</li>
                </ul>

                <div class="actions">
                    <a href="http://localhost:3006/email-response/{response_token}/accept" class="btn btn-accept">
                        ✅ Take Now
                    </a>
                    <a href="http://localhost:3006/email-response/{response_token}/snooze" class="btn btn-reschedule">
                        ⏰ Reschedule
                    </a>
                </div>
            </div>

            <div class="footer">
                <p>This is an automated health alert from MedReminder</p>
                <p>Your health and safety are our priority! 💙</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_success_taken_template(reminder_data):
    """Success confirmation email when medication is taken"""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>✅ Medication Taken - MedReminder</title>
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f8fafc;
            }}
            .container {{
                background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%);
                border-radius: 20px;
                padding: 0;
                overflow: hidden;
                box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
            }}
            .header {{
                background: rgba(255, 255, 255, 0.1);
                backdrop-filter: blur(10px);
                padding: 2rem;
                text-align: center;
                color: white;
            }}
            .header h1 {{
                margin: 0;
                font-size: 2rem;
                font-weight: 700;
            }}
            .header .icon {{
                font-size: 3rem;
                margin-bottom: 1rem;
                animation: bounce 2s infinite;
            }}
            @keyframes bounce {{
                0%, 20%, 50%, 80%, 100% {{ transform: translateY(0); }}
                40% {{ transform: translateY(-10px); }}
                60% {{ transform: translateY(-5px); }}
            }}
            .content {{
                background: white;
                padding: 2rem;
            }}
            .success-banner {{
                background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%);
                color: white;
                padding: 2rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
                font-size: 1.2rem;
                font-weight: 700;
            }}
            .medication-card {{
                background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
                color: white;
                padding: 1.5rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
            }}
            .health-tip {{
                background: rgba(34, 197, 94, 0.1);
                border: 1px solid rgba(34, 197, 94, 0.3);
                color: #059669;
                padding: 1.5rem;
                border-radius: 10px;
                margin: 2rem 0;
            }}
            .footer {{
                background: #f3f4f6;
                padding: 1.5rem;
                text-align: center;
                color: #6b7280;
                font-size: 0.9rem;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <div class="icon">✅</div>
                <h1>Great Job!</h1>
                <p>Medication taken successfully</p>
            </div>

            <div class="content">
                <div class="success-banner">
                    🎉 MEDICATION TAKEN SUCCESSFULLY! 🎉<br>
                    You're staying on track with your health goals
                </div>

                <div class="medication-card">
                    <h2>{reminder_data['med_name']}</h2>
                    <p><strong>Dose:</strong> {reminder_data['dose']}</p>
                    <p><strong>Time:</strong> {reminder_data['time']}</p>
                    <p><strong>Status:</strong> ✅ Completed</p>
                </div>

                <div class="health-tip">
                    <h3>💡 Health Tip</h3>
                    <p>Excellent work staying consistent with your medication schedule! Consistency is key to:</p>
                    <ul style="margin: 1rem 0; padding-left: 2rem;">
                        <li>Maintaining stable medication levels</li>
                        <li>Achieving the best therapeutic results</li>
                        <li>Preventing health complications</li>
                        <li>Building healthy habits</li>
                    </ul>
                </div>
            </div>

            <div class="footer">
                <p>Keep up the great work with MedReminder!</p>
                <p>Your health journey matters! 💙</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_followup_missed_template(reminder_data, response_token):
    """Follow-up email for missed medication dose"""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>📋 Missed Dose Follow-up - MedReminder</title>
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f8fafc;
            }}
            .container {{
                background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%);
                border-radius: 20px;
                padding: 0;
                overflow: hidden;
                box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
            }}
            .header {{
                background: rgba(255, 255, 255, 0.1);
                backdrop-filter: blur(10px);
                padding: 2rem;
                text-align: center;
                color: white;
            }}
            .header h1 {{
                margin: 0;
                font-size: 2rem;
                font-weight: 700;
            }}
            .header .icon {{
                font-size: 3rem;
                margin-bottom: 1rem;
            }}
            .content {{
                background: white;
                padding: 2rem;
            }}
            .followup-banner {{
                background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%);
                color: white;
                padding: 2rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
                font-size: 1.2rem;
                font-weight: 700;
            }}
            .medication-card {{
                background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
                color: white;
                padding: 1.5rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
            }}
            .guidance {{
                background: rgba(59, 130, 246, 0.1);
                border: 1px solid rgba(59, 130, 246, 0.3);
                color: #1d4ed8;
                padding: 1.5rem;
                border-radius: 10px;
                margin: 2rem 0;
            }}
            .actions {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 1rem;
                margin: 2rem 0;
            }}
            .btn {{
                display: inline-block;
                padding: 1rem 1.5rem;
                text-decoration: none;
                border-radius: 10px;
                font-weight: 600;
                text-align: center;
                transition: all 0.3s ease;
                font-size: 1rem;
            }}
            .btn-take {{
                background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%);
                color: white;
            }}
            .btn-skip {{
                background: linear-gradient(135deg, #6b7280 0%, #4b5563 100%);
                color: white;
            }}
            .footer {{
                background: #f3f4f6;
                padding: 1.5rem;
                text-align: center;
                color: #6b7280;
                font-size: 0.9rem;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <div class="icon">📋</div>
                <h1>Missed Dose Check-in</h1>
                <p>Following up on your medication</p>
            </div>

            <div class="content">
                <div class="followup-banner">
                    📋 MISSED DOSE FOLLOW-UP<br>
                    We noticed you may have missed your scheduled medication
                </div>

                <div class="medication-card">
                    <h2>{reminder_data['med_name']}</h2>
                    <p><strong>Dose:</strong> {reminder_data['dose']}</p>
                    <p><strong>Scheduled Time:</strong> {reminder_data['time']}</p>
                    <p><strong>Status:</strong> ⏰ Missed</p>
                </div>

                <div class="guidance">
                    <h3>📋 What to do about missed doses:</h3>
                    <ul style="margin: 1rem 0; padding-left: 2rem;">
                        <li><strong>Take it now</strong> if it's within a few hours of the scheduled time</li>
                        <li><strong>Skip this dose</strong> if it's almost time for your next dose</li>
                        <li><strong>Never double dose</strong> to make up for a missed one</li>
                        <li><strong>Consult your doctor</strong> if you frequently miss doses</li>
                    </ul>
                </div>

                <div class="actions">
                    <a href="http://localhost:3006/email-response/{response_token}/accept" class="btn btn-take">
                        ✅ Take Now
                    </a>
                    <a href="http://localhost:3006/email-response/{response_token}/reject" class="btn btn-skip">
                        ⏭️ Skip This Dose
                    </a>
                </div>
            </div>

            <div class="footer">
                <p>This is a helpful follow-up from MedReminder</p>
                <p>We're here to support your health journey! 💙</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_critical_emergency_template(reminder_data, family_members):
    """Critical emergency alert template - enhanced version"""
    family_list = ", ".join(family_members) if family_members else "Family members"

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>🚨 EMERGENCY: Medical Alert - MedReminder</title>
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f8fafc;
            }}
            .container {{
                background: linear-gradient(135deg, #991b1b 0%, #7f1d1d 100%);
                border-radius: 20px;
                padding: 0;
                overflow: hidden;
                box-shadow: 0 25px 50px rgba(0, 0, 0, 0.3);
                animation: emergencyPulse 1s infinite;
            }}
            @keyframes emergencyPulse {{
                0%, 100% {{
                    transform: scale(1);
                    box-shadow: 0 25px 50px rgba(153, 27, 27, 0.3);
                }}
                50% {{
                    transform: scale(1.03);
                    box-shadow: 0 30px 60px rgba(153, 27, 27, 0.5);
                }}
            }}
            .header {{
                background: rgba(255, 255, 255, 0.1);
                backdrop-filter: blur(10px);
                padding: 2rem;
                text-align: center;
                color: white;
            }}
            .header h1 {{
                margin: 0;
                font-size: 2.2rem;
                font-weight: 700;
                animation: urgentFlash 0.8s infinite;
            }}
            @keyframes urgentFlash {{
                0%, 100% {{ opacity: 1; color: white; }}
                50% {{ opacity: 0.8; color: #fecaca; }}
            }}
            .header .icon {{
                font-size: 4rem;
                margin-bottom: 1rem;
                animation: emergencyShake 0.3s infinite;
            }}
            @keyframes emergencyShake {{
                0%, 100% {{ transform: translateX(0) rotate(0deg); }}
                25% {{ transform: translateX(-8px) rotate(-2deg); }}
                75% {{ transform: translateX(8px) rotate(2deg); }}
            }}
            .content {{
                background: white;
                padding: 2rem;
            }}
            .emergency-banner {{
                background: linear-gradient(135deg, #991b1b 0%, #7f1d1d 100%);
                color: white;
                padding: 2.5rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
                font-size: 1.4rem;
                font-weight: 700;
                border: 4px solid #fca5a5;
                animation: borderFlash 0.5s infinite;
            }}
            @keyframes borderFlash {{
                0%, 100% {{ border-color: #fca5a5; }}
                50% {{ border-color: #ef4444; }}
            }}
            .medication-card {{
                background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
                color: white;
                padding: 1.5rem;
                border-radius: 15px;
                margin: 1.5rem 0;
                text-align: center;
            }}
            .emergency-instructions {{
                background: rgba(153, 27, 27, 0.1);
                border: 3px solid #991b1b;
                color: #7f1d1d;
                padding: 2rem;
                border-radius: 15px;
                margin: 2rem 0;
                text-align: center;
                font-weight: 600;
            }}
            .contact-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 1rem;
                margin: 2rem 0;
            }}
            .contact-card {{
                background: #fef2f2;
                border: 2px solid #fecaca;
                padding: 1.5rem;
                border-radius: 10px;
                text-align: center;
            }}
            .contact-card h4 {{
                color: #991b1b;
                margin-bottom: 0.5rem;
            }}
            .footer {{
                background: #f3f4f6;
                padding: 1.5rem;
                text-align: center;
                color: #6b7280;
                font-size: 0.9rem;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <div class="icon">🚨</div>
                <h1>MEDICAL EMERGENCY</h1>
                <p>IMMEDIATE RESPONSE REQUIRED</p>
            </div>

            <div class="content">
                <div class="emergency-banner">
                    🚨 MEDICAL EMERGENCY ALERT 🚨<br>
                    CRITICAL MEDICATION SITUATION DETECTED
                </div>

                <div class="medication-card">
                    <h2>{reminder_data['med_name']}</h2>
                    <p><strong>Dose:</strong> {reminder_data['dose']}</p>
                    <p><strong>Scheduled Time:</strong> {reminder_data['time']}</p>
                    <p><strong>Patient:</strong> {reminder_data.get('for_user', 'Family Member')}</p>
                    <p><strong>Status:</strong> 🚨 EMERGENCY</p>
                </div>

                <div class="emergency-instructions">
                    <h3>🚨 EMERGENCY PROTOCOL ACTIVATED</h3>
                    <p><strong>This is a critical medical alert requiring immediate action:</strong></p>
                    <ul style="text-align: left; margin: 1rem 0; font-size: 1.1rem;">
                        <li><strong>📞 CALL PATIENT IMMEDIATELY</strong></li>
                        <li><strong>🏥 CHECK FOR MEDICAL EMERGENCY</strong></li>
                        <li><strong>👨‍⚕️ CONTACT DOCTOR IF NEEDED</strong></li>
                        <li><strong>🚑 CALL 911 IF UNRESPONSIVE</strong></li>
                    </ul>
                </div>

                <div class="contact-grid">
                    <div class="contact-card">
                        <h4>📞 Patient Contact</h4>
                        <p><strong>{reminder_data.get('for_user', 'N/A')}</strong></p>
                        <p>Primary contact person</p>
                    </div>
                    <div class="contact-card">
                        <h4>👨‍⚕️ Medical Info</h4>
                        <p><strong>{reminder_data['med_name']}</strong></p>
                        <p>Critical medication</p>
                    </div>
                    <div class="contact-card">
                        <h4>⏰ Alert Time</h4>
                        <p><strong>{datetime.now().strftime('%H:%M:%S')}</strong></p>
                        <p>{datetime.now().strftime('%Y-%m-%d')}</p>
                    </div>
                    <div class="contact-card">
                        <h4>👥 Family Network</h4>
                        <p><strong>{len(family_members) if family_members else 0} members</strong></p>
                        <p>Notified simultaneously</p>
                    </div>
                </div>
            </div>

            <div class="footer">
                <p><strong>🚨 CRITICAL MEDICAL EMERGENCY ALERT 🚨</strong></p>
                <p><strong>RESPOND IMMEDIATELY - PATIENT SAFETY AT RISK</strong></p>
            </div>
        </div>
    </body>
    </html>
    """

def get_template_by_type(template_type, reminder_data, response_token=None, **kwargs):
    """Get email template by type"""
    templates = {
        'normal': lambda: get_normal_template(reminder_data, response_token),
        'warning_snooze': lambda: get_warning_template(reminder_data, response_token, 'multiple_snooze', kwargs.get('snooze_count', 4)),
        'warning_rejected': lambda: get_warning_rejected_template(reminder_data, response_token),
        'warning_dismissed': lambda: get_warning_template(reminder_data, response_token, 'dismissed'),
        'critical_no_response': lambda: get_critical_no_response_template(reminder_data, kwargs.get('family_members', [])),
        'critical_emergency': lambda: get_critical_emergency_template(reminder_data, kwargs.get('family_members', [])),
        'followup_missed': lambda: get_followup_missed_template(reminder_data, response_token),
        'success_taken': lambda: get_success_taken_template(reminder_data)
    }

    template_func = templates.get(template_type, templates['normal'])
    return template_func()
