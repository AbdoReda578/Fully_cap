from flask import Flask, render_template, request, redirect, url_for, flash, session, g, jsonify
import requests
import json
from werkzeug.security import generate_password_hash, check_password_hash
import os
import uuid
import datetime
import smtplib
import threading
import math
from functools import wraps
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from datetime import datetime, timedelta
from email_templates import get_normal_template, get_warning_template, get_critical_template, get_template_by_type
from email_config import ACTIVE_CONFIG as EMAIL_CONFIG, ALERT_TIMING
from gmail_oauth_service import GmailOAuthService

SCOPES = ['https://www.googleapis.com/auth/calendar']


REMINDERS_FILE = 'reminders.json'
BARCODES_FILE = 'barcodes.json'
EMAIL_RESPONSES_FILE = 'email_responses.json'
ALERTS_FILE = 'alerts.json'
REMINDER_ACTIONS_FILE = 'reminder_actions.json'
LOCATIONS_FILE = 'locations.json'
API_TOKEN_SALT = os.getenv('MEDREMINDER_API_TOKEN_SALT', 'medreminder-mobile-api-token')
API_TOKEN_MAX_AGE = 60 * 60 * 24 * 30  # 30 days
INVITE_CODE_PREFIX = 'MEDFAM-'

USER_ROLE_PATIENT = 'patient'
USER_ROLE_FAMILY = 'family'
ALLOWED_USER_ROLES = {USER_ROLE_PATIENT, USER_ROLE_FAMILY}

# Email Configuration is now imported from email_config.py

app = Flask(__name__)
app.secret_key = os.getenv('MEDREMINDER_FLASK_SECRET_KEY', 'dev-only-change-me')
# Keep local-network web sessions working by default; enable secure cookies explicitly.
app.config['SESSION_COOKIE_SECURE'] = os.getenv('MEDREMINDER_SESSION_SECURE', '0') == '1'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'


def _apply_api_cors_headers(response):
    """Allow Flutter Web dev server to call API endpoints."""
    origin = request.headers.get('Origin')
    response.headers['Access-Control-Allow-Origin'] = origin if origin else '*'
    response.headers['Vary'] = 'Origin'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, X-Auth-Token'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
    response.headers['Access-Control-Max-Age'] = '3600'
    return response


@app.before_request
def _handle_api_preflight():
    if request.path.startswith('/api/') and request.method == 'OPTIONS':
        return _apply_api_cors_headers(app.make_default_options_response())
    return None


@app.after_request
def _add_api_cors(response):
    if request.path.startswith('/api/'):
        return _apply_api_cors_headers(response)
    return response

def get_calendar_service():
    try:
        flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
        creds = flow.run_local_server(port=3006)

        return build("calendar", "v3", credentials=creds)

    except Exception as e:
        print(f"❌ Failed to create calendar service: {e}")
        return None 



#data Storage


def load_reminders():
    if not os.path.exists(REMINDERS_FILE):
        return []
    with open(REMINDERS_FILE, 'r') as f:
        return json.load(f)
def save_reminder(reminder):
    reminders = load_reminders()
    reminder['id'] = str(uuid.uuid4())
    reminders.append(reminder)
    with open(REMINDERS_FILE, 'w') as f:
        json.dump(reminders, f, indent=2)


def load_reminder_actions():
    if not os.path.exists(REMINDER_ACTIONS_FILE):
        return []
    with open(REMINDER_ACTIONS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_reminder_actions(actions):
    with open(REMINDER_ACTIONS_FILE, 'w', encoding='utf-8') as f:
        json.dump(actions, f, indent=2, ensure_ascii=False)


def append_reminder_action(action_event):
    actions = load_reminder_actions()
    actions.append(action_event)
    save_reminder_actions(actions)


def get_users_data():
    if not os.path.exists('users.json'):
        return {'users': []}
    with open('users.json', 'r', encoding='utf-8') as f:
        data = json.load(f)

    changed = False
    users = data.get('users')
    if not isinstance(users, list):
        data['users'] = []
        users = data['users']
        changed = True

    for user in users:
        if ensure_user_defaults(user):
            changed = True

    if changed:
        save_users_data(data)

    return data
def save_users_data(data):
    with open('users.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def load_barcodes():
    if not os.path.exists(BARCODES_FILE):
        return {'barcodes': []}
    with open(BARCODES_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_medication_by_barcode(barcode):
    barcodes_data = load_barcodes()
    for item in barcodes_data.get('barcodes', []):
        if item.get('barcode') == barcode:
            return {
                'med_name': item.get('med_name'),
                'dose': item.get('dose'),
                'time': item.get('time'),
                'description': item.get('description', '')
            }
    return None

def load_email_responses():
    if not os.path.exists(EMAIL_RESPONSES_FILE):
        return {'responses': []}
    with open(EMAIL_RESPONSES_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)



def save_email_response(response_data):
    responses = load_email_responses()
    response_data['id'] = str(uuid.uuid4())
    response_data['timestamp'] = datetime.now().isoformat()
    responses['responses'].append(response_data)
    with open(EMAIL_RESPONSES_FILE, 'w', encoding='utf-8') as f:
        json.dump(responses, f, indent=2, ensure_ascii=False)


def load_alerts():
    if not os.path.exists(ALERTS_FILE):
        return {'alerts': []}
    with open(ALERTS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_alerts(data):
    with open(ALERTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def create_alert_event(alert_type, title, message, recipients, reminder_id=None, created_by=None):
    """Create an in-app alert event for recipients (polled by mobile/web clients)."""
    recipients = [normalize_email(e) for e in (recipients or []) if normalize_email(e)]
    if not recipients:
        return None

    event = {
        'id': str(uuid.uuid4()),
        'type': alert_type,
        'title': title,
        'message': message,
        'reminder_id': reminder_id,
        'created_by': created_by,
        'created_at': datetime.now().isoformat(),
        'recipients': recipients,
        'read_by': []
    }

    data = load_alerts()
    data.setdefault('alerts', []).append(event)
    save_alerts(data)
    return event


def get_alerts_for_user(user_email, unread_only=True, limit=50):
    user_norm = normalize_email(user_email)
    data = load_alerts()
    alerts = data.get('alerts', [])

    def is_recipient(alert):
        recipients = alert.get('recipients', [])
        return user_norm in [normalize_email(r) for r in recipients]

    def is_unread(alert):
        read_by = alert.get('read_by', [])
        return user_norm not in [normalize_email(r) for r in read_by]

    filtered = [a for a in alerts if is_recipient(a)]
    if unread_only:
        filtered = [a for a in filtered if is_unread(a)]

    filtered.sort(key=lambda a: a.get('created_at', ''), reverse=True)
    return filtered[:limit]


def mark_alert_read_for_user(alert_id, user_email):
    user_norm = normalize_email(user_email)
    data = load_alerts()
    changed = False
    for alert in data.get('alerts', []):
        if alert.get('id') == alert_id:
            alert.setdefault('read_by', [])
            read_norm = [normalize_email(r) for r in alert.get('read_by', []) if normalize_email(r)]
            if user_norm not in read_norm:
                alert['read_by'].append(user_email)
                changed = True
            break
    if changed:
        save_alerts(data)
    return changed


def normalize_role(value, fallback=USER_ROLE_PATIENT):
    role = (value or '').strip().lower()
    if role in ALLOWED_USER_ROLES:
        return role
    return fallback


def default_family_permissions():
    return {
        'view_location': True,
        'view_events': True,
        'receive_alerts': True,
        'manage_geofence': False,
    }


def normalize_member_permissions(raw):
    base = default_family_permissions()
    if not isinstance(raw, dict):
        return base

    normalized = {}
    for key, default_value in base.items():
        normalized[key] = parse_bool(raw.get(key), default_value)
    return normalized


def ensure_user_defaults(user):
    changed = False

    if normalize_email(user.get('email')) != user.get('email'):
        user['email'] = normalize_email(user.get('email'))
        changed = True

    role = normalize_role(user.get('role'), USER_ROLE_PATIENT)
    if user.get('role') != role:
        user['role'] = role
        changed = True

    if 'last_seen_at' not in user:
        user['last_seen_at'] = None
        changed = True

    if 'safe_zone' not in user or not isinstance(user.get('safe_zone'), dict):
        user['safe_zone'] = None
        changed = True

    return changed


def ensure_family_defaults(family_obj):
    changed = False

    family_id = (family_obj.get('family_id') or '').strip().upper()
    if family_obj.get('family_id') != family_id:
        family_obj['family_id'] = family_id
        changed = True

    if not family_obj.get('name'):
        family_obj['name'] = f"Family {family_id}" if family_id else 'Family'
        changed = True

    if not family_obj.get('title'):
        family_obj['title'] = family_obj.get('name') or (
            f"Family {family_id}" if family_id else 'Family'
        )
        changed = True

    members = family_obj.get('members')
    if not isinstance(members, list):
        members = []
        family_obj['members'] = members
        changed = True

    if not family_obj.get('admin') and members:
        family_obj['admin'] = normalize_email(members[0].get('email'))
        changed = True

    for member in members:
        member_email = normalize_email(member.get('email'))
        if member.get('email') != member_email:
            member['email'] = member_email
            changed = True

        default_role = 'admin' if member_email == normalize_email(family_obj.get('admin')) else 'member'
        if member.get('role') != default_role:
            member['role'] = default_role
            changed = True

        normalized_permissions = normalize_member_permissions(member.get('permissions'))
        if member.get('permissions') != normalized_permissions:
            member['permissions'] = normalized_permissions
            changed = True

        if 'joined_at' not in member:
            member['joined_at'] = None
            changed = True

    return changed


def load_locations():
    if not os.path.exists(LOCATIONS_FILE):
        return {'locations': []}
    with open(LOCATIONS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_locations(data):
    with open(LOCATIONS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def append_location_point(patient_email, lat, lng, timestamp_iso=None, source='mobile'):
    patient_email = normalize_email(patient_email)
    if not patient_email:
        return None

    point = {
        'id': str(uuid.uuid4()),
        'patient_email': patient_email,
        'lat': float(lat),
        'lng': float(lng),
        'timestamp': timestamp_iso or datetime.now().isoformat(),
        'source': source,
    }

    data = load_locations()
    data.setdefault('locations', []).append(point)

    # Keep only the latest 5000 points to avoid unbounded file growth.
    if len(data['locations']) > 5000:
        data['locations'] = data['locations'][-5000:]

    save_locations(data)
    return point


def get_locations_for_patient(patient_email, limit=100):
    patient_norm = normalize_email(patient_email)
    if not patient_norm:
        return []

    data = load_locations()
    points = [
        p for p in data.get('locations', [])
        if normalize_email(p.get('patient_email')) == patient_norm
    ]
    points.sort(key=lambda p: p.get('timestamp', ''))
    if limit and len(points) > limit:
        return points[-limit:]
    return points


def parse_invite_code(invite_code):
    code = (invite_code or '').strip().upper()
    if not code:
        return ''
    if code.startswith(INVITE_CODE_PREFIX):
        code = code[len(INVITE_CODE_PREFIX):]
    if '|' in code:
        code = code.split('|', 1)[0].strip()
    return code


def get_family_patient_emails_for_user(user):
    if not user:
        return []

    family_id = user.get('family_id')
    if not family_id:
        return []

    family_obj = get_family_by_id(family_id)
    if not family_obj:
        return []

    users_data = get_users_data()
    emails = []
    for member in family_obj.get('members', []):
        member_email = normalize_email(member.get('email'))
        if not member_email:
            continue
        member_user = get_user_by_email(member_email, users_data)
        member_role = normalize_role(
            member_user.get('role') if member_user else None,
            USER_ROLE_PATIENT,
        )
        if member_role == USER_ROLE_PATIENT:
            emails.append(member_email)

    # Deduplicate while preserving order.
    seen = set()
    out = []
    for email in emails:
        if email not in seen:
            seen.add(email)
            out.append(email)
    return out


def get_family_member_permissions(family_obj, member_email):
    if not family_obj:
        return default_family_permissions()

    member_norm = normalize_email(member_email)
    if not member_norm:
        return default_family_permissions()

    member = next(
        (
            item for item in family_obj.get('members', [])
            if normalize_email(item.get('email')) == member_norm
        ),
        None,
    )
    if not member:
        return default_family_permissions()
    return normalize_member_permissions(member.get('permissions'))


def get_viewer_permissions(viewer_user, viewer_email):
    role = normalize_role(
        viewer_user.get('role') if isinstance(viewer_user, dict) else None,
        USER_ROLE_PATIENT,
    )
    if role != USER_ROLE_FAMILY:
        return {
            'view_location': True,
            'view_events': True,
            'receive_alerts': True,
            'manage_geofence': True,
        }

    family_obj = get_family_by_id(viewer_user.get('family_id'))
    return get_family_member_permissions(family_obj, viewer_email)


def _parse_iso_or_none(value):
    raw = (value or '').strip()
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace('Z', '+00:00'))
    except Exception:
        return None


def _within_days(dt_obj, days):
    if not dt_obj:
        return False
    now = datetime.now(dt_obj.tzinfo) if dt_obj.tzinfo else datetime.now()
    return (now - dt_obj).total_seconds() <= (days * 24 * 3600)


def _haversine_meters(lat1, lng1, lat2, lng2):
    earth_radius = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return earth_radius * c


def _compute_outside_safe_zone_minutes(points, safe_zone):
    if not points or not isinstance(safe_zone, dict):
        return 0

    try:
        center_lat = float(safe_zone.get('lat'))
        center_lng = float(safe_zone.get('lng'))
        radius_m = float(safe_zone.get('radius_m') or 0)
    except (TypeError, ValueError):
        return 0

    if radius_m <= 0:
        return 0

    def is_outside(point):
        try:
            lat = float(point.get('lat'))
            lng = float(point.get('lng'))
        except (TypeError, ValueError):
            return False
        return _haversine_meters(lat, lng, center_lat, center_lng) > radius_m

    parsed = []
    for item in points:
        ts = _parse_iso_or_none(item.get('timestamp'))
        if ts:
            parsed.append((item, ts))

    if len(parsed) < 2:
        return 0

    parsed.sort(key=lambda x: x[1])
    total_minutes = 0.0
    for idx in range(len(parsed) - 1):
        point, ts = parsed[idx]
        _, next_ts = parsed[idx + 1]
        if not is_outside(point):
            continue
        delta_minutes = max(0.0, min((next_ts - ts).total_seconds() / 60.0, 30.0))
        total_minutes += delta_minutes

    return int(round(total_minutes))


def _patient_owned_reminder_ids(patient_email):
    patient_norm = normalize_email(patient_email)
    reminders = load_reminders()
    ids = set()
    reminder_by_id = {}
    for reminder in reminders:
        reminder_id = reminder.get('id')
        if not reminder_id:
            continue
        reminder_by_id[reminder_id] = reminder
        if normalize_email(reminder.get('user_email')) == patient_norm:
            ids.add(reminder_id)
    return ids, reminder_by_id


def _collect_patient_alerts(patient_email, reminder_by_id):
    patient_norm = normalize_email(patient_email)
    data = load_alerts()
    items = []
    for alert in data.get('alerts', []):
        reminder_id = alert.get('reminder_id')
        reminder = reminder_by_id.get(reminder_id)
        reminder_owner = normalize_email(reminder.get('user_email')) if reminder else ''
        created_by = normalize_email(alert.get('created_by'))
        if reminder_owner == patient_norm or created_by == patient_norm:
            items.append(alert)
    items.sort(key=lambda x: x.get('created_at', ''), reverse=True)
    return items


def _collect_patient_actions(patient_email, patient_reminder_ids):
    patient_norm = normalize_email(patient_email)
    actions = load_reminder_actions()
    items = []
    for action in actions:
        reminder_id = action.get('reminder_id')
        actor_email = normalize_email(action.get('actor_email'))
        if reminder_id in patient_reminder_ids or actor_email == patient_norm:
            items.append(action)
    items.sort(key=lambda x: x.get('occurred_at', ''), reverse=True)
    return items


def _build_patient_timeline(patient_user, limit=80):
    patient_email = normalize_email(patient_user.get('email'))
    reminder_ids, reminder_by_id = _patient_owned_reminder_ids(patient_email)
    alerts = _collect_patient_alerts(patient_email, reminder_by_id)
    actions = _collect_patient_actions(patient_email, reminder_ids)
    locations = get_locations_for_patient(patient_email, limit=120)

    timeline = []
    action_titles = {
        'taken': 'Medication Taken',
        'snooze': 'Reminder Snoozed',
        'dismiss': 'Reminder Dismissed',
        'no_response': 'No Response',
    }
    action_severity = {
        'taken': 'info',
        'snooze': 'warning',
        'dismiss': 'warning',
        'no_response': 'critical',
    }

    for action in actions:
        atype = (action.get('action') or '').strip().lower()
        timeline.append({
            'id': action.get('id') or str(uuid.uuid4()),
            'type': f"action_{atype or 'unknown'}",
            'title': action_titles.get(atype, 'Reminder Action'),
            'message': f"{patient_email} - {atype or 'action'}",
            'timestamp': action.get('occurred_at') or datetime.now().isoformat(),
            'severity': action_severity.get(atype, 'info'),
            'metadata': action.get('metadata') if isinstance(action.get('metadata'), dict) else {},
        })

    for alert in alerts:
        timeline.append({
            'id': alert.get('id') or str(uuid.uuid4()),
            'type': f"alert_{(alert.get('type') or 'alert')}",
            'title': alert.get('title') or 'Alert',
            'message': alert.get('message') or '',
            'timestamp': alert.get('created_at') or datetime.now().isoformat(),
            'severity': 'critical' if 'critical' in (alert.get('type') or '').lower() else 'warning',
            'metadata': {
                'reminder_id': alert.get('reminder_id'),
                'created_by': alert.get('created_by'),
            },
        })

    for location in locations:
        timeline.append({
            'id': location.get('id') or str(uuid.uuid4()),
            'type': 'location_update',
            'title': 'Location Update',
            'message': f"Lat {location.get('lat')} , Lng {location.get('lng')}",
            'timestamp': location.get('timestamp') or datetime.now().isoformat(),
            'severity': 'info',
            'lat': location.get('lat'),
            'lng': location.get('lng'),
        })

    timeline.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
    return timeline[:limit]


def _build_patient_dashboard_payload(patient_user):
    patient_email = normalize_email(patient_user.get('email'))
    timeline = _build_patient_timeline(patient_user, limit=120)
    locations = [item for item in timeline if item.get('type') == 'location_update']

    latest_location = locations[0] if locations else None
    latest_location_point = None
    if latest_location:
        latest_location_point = {
            'lat': latest_location.get('lat'),
            'lng': latest_location.get('lng'),
            'timestamp': latest_location.get('timestamp'),
        }

    path = []
    for item in reversed(locations[:60]):
        lat = item.get('lat')
        lng = item.get('lng')
        timestamp = item.get('timestamp')
        if lat is None or lng is None:
            continue
        path.append({
            'lat': lat,
            'lng': lng,
            'timestamp': timestamp,
        })

    last_seen = patient_user.get('last_seen_at')
    last_seen_dt = _parse_iso_or_none(last_seen)
    is_online = False
    if last_seen_dt:
        now = datetime.now(last_seen_dt.tzinfo) if last_seen_dt.tzinfo else datetime.now()
        is_online = (now - last_seen_dt).total_seconds() <= 120

    actions = [item for item in timeline if (item.get('type') or '').startswith('action_')]
    alerts = [item for item in timeline if (item.get('type') or '').startswith('alert_')]

    def count_since(items, days):
        count = 0
        for item in items:
            if _within_days(_parse_iso_or_none(item.get('timestamp')), days):
                count += 1
        return count

    safe_zone = patient_user.get('safe_zone')
    raw_points = get_locations_for_patient(patient_email, limit=240)
    time_outside = _compute_outside_safe_zone_minutes(raw_points, safe_zone)

    action_taken = [a for a in actions if (a.get('type') or '').startswith('action_taken')]
    latest_movement = latest_location_point['timestamp'] if latest_location_point else None

    last_update_candidates = [
        last_seen,
        latest_movement,
        timeline[0].get('timestamp') if timeline else None,
    ]
    last_update_candidates = [x for x in last_update_candidates if x]
    last_update = max(last_update_candidates) if last_update_candidates else None

    return {
        'patient_email': patient_email,
        'is_online': is_online,
        'last_seen_at': last_seen,
        'last_update_at': last_update,
        'safe_zone': safe_zone,
        'last_location': latest_location_point,
        'path': path,
        'stats': {
            'taken_today': count_since(action_taken, 1),
            'taken_week': count_since(action_taken, 7),
            'alerts_today': count_since(alerts, 1),
            'alerts_week': count_since(alerts, 7),
            'last_movement_at': latest_movement,
            'time_outside_safe_zone_minutes': time_outside,
        },
        'recent_events': timeline[:30],
    }

def send_email_async(to_email, subject, html_content, response_token=None):
    """Send email asynchronously to avoid blocking the main thread"""
    def send_email():
        try:
            # Check if using OAuth or traditional SMTP
            if EMAIL_CONFIG.get('USE_OAUTH'):
                # Use Gmail OAuth service
                # GmailOAuthService prints Unicode status icons that can fail on
                # some Windows terminal encodings, so we guard print() in-thread.
                import builtins

                original_print = builtins.print

                def safe_print(*args, **kwargs):
                    try:
                        original_print(*args, **kwargs)
                    except UnicodeEncodeError:
                        sanitized = " ".join(str(a) for a in args)
                        original_print(sanitized.encode('ascii', errors='ignore').decode('ascii'))

                builtins.print = safe_print
                try:
                    gmail_service = GmailOAuthService(EMAIL_CONFIG)
                    success = gmail_service.send_email(to_email, subject, html_content)
                finally:
                    builtins.print = original_print

                if not success:
                    raise Exception("Gmail OAuth sending failed")
            else:
                # Use traditional SMTP
                msg = MIMEMultipart('alternative')
                msg['From'] = EMAIL_CONFIG['EMAIL_ADDRESS']
                msg['To'] = to_email
                msg['Subject'] = subject

                # Add HTML content
                html_part = MIMEText(html_content, 'html')
                msg.attach(html_part)

                # Connect to SMTP server
                server = smtplib.SMTP(EMAIL_CONFIG['SMTP_SERVER'], EMAIL_CONFIG['SMTP_PORT'])
                if EMAIL_CONFIG['USE_TLS']:
                    server.starttls()
                server.login(EMAIL_CONFIG['EMAIL_ADDRESS'], EMAIL_CONFIG['EMAIL_PASSWORD'])

                # Send email
                text = msg.as_string()
                server.sendmail(EMAIL_CONFIG['EMAIL_ADDRESS'], to_email, text)
                server.quit()

                print(f" Email sent successfully to {to_email}")

        except Exception as e:
            print(f" Failed to send email to {to_email}: {str(e)}")

    # Run email sending in a separate thread
    email_thread = threading.Thread(target=send_email)
    email_thread.daemon = True
    email_thread.start()
def get_family_data():
    if not os.path.exists('families.json'):
        return {'families': []}
    with open('families.json', 'r', encoding='utf-8') as f:
        data = json.load(f)

    changed = False
    families = data.get('families')
    if not isinstance(families, list):
        data['families'] = []
        families = data['families']
        changed = True

    for family in families:
        if ensure_family_defaults(family):
            changed = True

    if changed:
        save_family_data(data)

    return data
def save_family_data(data):
    with open('families.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
def verify_password(stored, provided):
    return check_password_hash(stored, provided)


def get_token_serializer():
    return URLSafeTimedSerializer(app.secret_key)


def create_api_token(email):
    return get_token_serializer().dumps({'email': email}, salt=API_TOKEN_SALT)


def decode_api_token(token):
    try:
        payload = get_token_serializer().loads(
            token,
            salt=API_TOKEN_SALT,
            max_age=API_TOKEN_MAX_AGE
        )
        return payload.get('email')
    except (BadSignature, SignatureExpired):
        return None


def normalize_email(value):
    return (value or '').strip().lower()


def is_valid_gmail(email):
    return normalize_email(email).endswith('@gmail.com')


def get_user_by_email(email, users_data=None):
    if not email:
        return None
    users_data = users_data or get_users_data()
    target_email = normalize_email(email)
    return next(
        (u for u in users_data.get('users', []) if normalize_email(u.get('email')) == target_email),
        None
    )


def get_family_by_id(family_id, family_data=None):
    if not family_id:
        return None
    family_data = family_data or get_family_data()
    return next(
        (f for f in family_data.get('families', []) if f.get('family_id') == family_id),
        None
    )


def serialize_user(user):
    if not user:
        return None
    return {
        'email': user.get('email'),
        'age': user.get('age'),
        'family_id': user.get('family_id'),
        'role': normalize_role(user.get('role'), USER_ROLE_PATIENT),
        'last_seen_at': user.get('last_seen_at'),
        'safe_zone': user.get('safe_zone'),
    }


def serialize_family(family_obj, current_email=None):
    if not family_obj:
        return None

    members = []
    for member in family_obj.get('members', []):
        member_email = member.get('email')
        default_role = 'admin' if normalize_email(member_email) == normalize_email(family_obj.get('admin')) else 'member'
        members.append({
            'email': member_email,
            'age': member.get('age'),
            'role': member.get('role', default_role),
            'joined_at': member.get('joined_at'),
            'permissions': normalize_member_permissions(member.get('permissions')),
        })

    return {
        'family_id': family_obj.get('family_id'),
        'name': family_obj.get('name', f"Family {family_obj.get('family_id')}"),
        'title': family_obj.get('title') or family_obj.get('name', f"Family {family_obj.get('family_id')}"),
        'admin': family_obj.get('admin'),
        'created_at': family_obj.get('created_at'),
        'members': members,
        'member_count': len(members),
        'is_admin': normalize_email(current_email) == normalize_email(family_obj.get('admin'))
    }


def api_error(message, status=400, **extra):
    payload = {'success': False, 'message': message}
    payload.update(extra)
    return jsonify(payload), status


def api_ok(status=200, **extra):
    payload = {'success': True}
    payload.update(extra)
    return jsonify(payload), status


def get_json_payload():
    return request.get_json(silent=True) or {}


def parse_bool(value, default=False):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {'1', 'true', 'yes', 'on'}
    if isinstance(value, (int, float)):
        return value != 0
    return default


def normalize_hhmm_time(value):
    raw = (value or '').strip()
    if not raw:
        return None
    try:
        dt = datetime.strptime(raw, "%H:%M")
        return dt.strftime("%H:%M")
    except ValueError:
        return None


def normalize_reminder_times(raw_times, fallback='08:00'):
    values = raw_times
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, list):
        values = []

    times = []
    seen = set()
    for item in values:
        normalized = normalize_hhmm_time(item)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        times.append(normalized)

    if times:
        return times

    fallback_time = normalize_hhmm_time(fallback) or '08:00'
    return [fallback_time]


def reminder_times_for(reminder):
    if not isinstance(reminder, dict):
        return ['08:00']
    return normalize_reminder_times(
        reminder.get('times'),
        fallback=reminder.get('time') or '08:00',
    )


def reminder_visible_to_user(reminder, user_email):
    if normalize_email(reminder.get('user_email')) == normalize_email(user_email):
        return True

    selected_members = reminder.get('selected_family_members', [])
    if isinstance(selected_members, list):
        if normalize_email(user_email) in [normalize_email(x) for x in selected_members]:
            return True

    if normalize_email(reminder.get('family_member_email')) == normalize_email(user_email):
        return True

    return False


def get_family_member_emails(user_email, include_self=False, require_receive_alerts=False):
    """Get family member emails for a user."""
    users_data = get_users_data()
    user = get_user_by_email(user_email, users_data)
    if not user:
        return []

    family_id = user.get('family_id')
    if not family_id:
        return []

    family_obj = get_family_by_id(family_id)
    if not family_obj:
        return []

    emails = []
    for member in family_obj.get('members', []):
        email = member.get('email')
        if not email:
            continue
        if require_receive_alerts:
            permissions = normalize_member_permissions(member.get('permissions'))
            if not permissions.get('receive_alerts', True):
                continue
        emails.append(email)

    if not include_self:
        emails = [e for e in emails if normalize_email(e) != normalize_email(user_email)]

    # Deduplicate while keeping order
    seen = set()
    unique = []
    for email in emails:
        norm = normalize_email(email)
        if norm and norm not in seen:
            seen.add(norm)
            unique.append(email)
    return unique


def _reminder_action_alert_payload(reminder, action, actor_email, metadata):
    med_name = reminder.get('med_name') or 'Medication'
    actor_label = actor_email or 'A family member'
    action_lower = (action or '').strip().lower()

    if action_lower == 'taken':
        return (
            'success_taken',
            'Dose Taken',
            f"{actor_label} marked {med_name} as taken.",
        )
    if action_lower == 'snooze':
        snooze_count = 0
        try:
            snooze_count = int((metadata or {}).get('snooze_count') or 0)
        except (TypeError, ValueError):
            snooze_count = 0
        if snooze_count > 0:
            return (
                'warning_snooze',
                'Reminder Snoozed',
                f"{actor_label} snoozed {med_name} ({snooze_count} times).",
            )
        return (
            'warning_snooze',
            'Reminder Snoozed',
            f"{actor_label} snoozed {med_name}.",
        )
    if action_lower == 'dismiss':
        return (
            'warning_dismissed',
            'Reminder Dismissed',
            f"{actor_label} dismissed {med_name}.",
        )
    if action_lower == 'no_response':
        return (
            'critical_no_response',
            'No Response',
            f"No response recorded for {med_name}.",
        )
    return (None, None, None)


def _send_reminder_action_alert(reminder, action, actor_email, metadata=None):
    actor_norm = normalize_email(actor_email)
    owner_email = normalize_email(reminder.get('user_email') or actor_email)
    notification_type = (reminder.get('notification_type') or 'self').strip().lower()

    selected_members = reminder.get('selected_family_members', [])
    if isinstance(selected_members, str):
        selected_members = [selected_members]
    if not isinstance(selected_members, list):
        selected_members = []

    selected_norm = [
        normalize_email(x) for x in selected_members
        if normalize_email(x)
    ]
    legacy_single = normalize_email(reminder.get('family_member_email'))
    if legacy_single and legacy_single not in selected_norm:
        selected_norm.append(legacy_single)
    family_alertable = [
        normalize_email(x)
        for x in get_family_member_emails(
            owner_email,
            include_self=True,
            require_receive_alerts=True,
        )
        if normalize_email(x)
    ]

    if selected_norm:
        recipients = [x for x in selected_norm if x in family_alertable]
        if owner_email:
            recipients.append(owner_email)
    else:
        if notification_type == 'self':
            return None
        recipients = list(family_alertable)

    deduped = []
    seen = set()
    for recipient in recipients:
        norm = normalize_email(recipient)
        if not norm or norm == actor_norm or norm in seen:
            continue
        seen.add(norm)
        deduped.append(norm)

    alert_type, title, message = _reminder_action_alert_payload(
        reminder,
        action,
        actor_email,
        metadata or {},
    )
    if not alert_type or not deduped:
        return None

    return create_alert_event(
        alert_type,
        title,
        message,
        deduped,
        reminder_id=reminder.get('id'),
        created_by=actor_email,
    )


def build_app_escalation_email(reminder_data, reason, actor_email, snooze_count=0, delay_minutes=30):
    med_name = reminder_data.get('med_name', 'Medication')
    dose = reminder_data.get('dose', 'N/A')
    time_val = reminder_data.get('time', 'N/A')

    if reason == 'snooze_threshold':
        title = "Medication Alert: Multiple Snoozes"
        reason_text = (
            f"The reminder for <strong>{med_name}</strong> was snoozed "
            f"<strong>{snooze_count}</strong> times by {actor_email}."
        )
        color = "#f59e0b"
    elif reason == 'dismissed':
        title = "Medication Warning: Reminder Dismissed"
        reason_text = (
            f"The reminder for <strong>{med_name}</strong> was <strong>dismissed</strong> by {actor_email}. "
            f"Please check and follow up if needed."
        )
        color = "#f59e0b"
    else:
        title = "Critical Medication Alert: No Response"
        reason_text = (
            f"No response was recorded for <strong>{med_name}</strong> for {delay_minutes} minutes. "
            f"Please check on {actor_email} immediately."
        )
        color = "#ef4444"

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
      <meta charset="UTF-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1.0" />
      <title>{title}</title>
    </head>
    <body style="font-family: Arial, sans-serif; background:#f8fafc; margin:0; padding:24px;">
      <div style="max-width:600px; margin:0 auto; background:#ffffff; border-radius:16px; overflow:hidden; border:1px solid #e2e8f0;">
        <div style="padding:20px; background:{color}; color:#fff;">
          <h2 style="margin:0;">{title}</h2>
        </div>
        <div style="padding:20px;">
          <p style="font-size:16px; color:#334155;">{reason_text}</p>
          <div style="background:#f1f5f9; border-radius:12px; padding:14px; margin-top:12px;">
            <p style="margin:4px 0;"><strong>Medication:</strong> {med_name}</p>
            <p style="margin:4px 0;"><strong>Dose:</strong> {dose}</p>
            <p style="margin:4px 0;"><strong>Time:</strong> {time_val}</p>
          </div>
          <p style="margin-top:16px; color:#64748b;">
            This alert was generated automatically by MedReminder mobile app.
          </p>
        </div>
      </div>
    </body>
    </html>
    """


def require_api_auth(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        token = None

        if auth_header.startswith('Bearer '):
            token = auth_header.split(' ', 1)[1].strip()

        if not token:
            token = request.headers.get('X-Auth-Token') or request.args.get('token')

        if not token:
            return api_error('Authentication required.', status=401, error='unauthorized')

        email = decode_api_token(token)
        if not email:
            return api_error('Invalid or expired token.', status=401, error='invalid_token')

        users_data = get_users_data()
        user = get_user_by_email(email, users_data)
        if not user:
            return api_error('User not found.', status=404, error='user_not_found')

        role = normalize_role(user.get('role'), USER_ROLE_PATIENT)
        if user.get('role') != role:
            user['role'] = role

        user['last_seen_at'] = datetime.now().isoformat()
        save_users_data(users_data)

        g.api_user = user
        g.api_user_email = user.get('email')
        g.api_users_data = users_data
        g.api_user_role = role
        return func(*args, **kwargs)

    return wrapper


def require_patient_role(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        role = normalize_role(getattr(g, 'api_user_role', None), USER_ROLE_PATIENT)
        if role != USER_ROLE_PATIENT:
            return api_error('This action is allowed for patient users only.', 403, error='forbidden_role')
        return func(*args, **kwargs)

    return wrapper


@app.route('/api/v1/auth/signup', methods=['POST'])
def api_signup():
    data = get_json_payload()
    email = normalize_email(data.get('email'))
    password = (data.get('password') or '').strip()
    age = data.get('age')
    role = normalize_role(data.get('role'), USER_ROLE_PATIENT)

    if not email or not is_valid_gmail(email):
        return api_error('Please enter a valid Gmail address. Only Gmail accounts are supported.', 400)

    if not password:
        return api_error('Password is required.', 400)

    users_data = get_users_data()
    if get_user_by_email(email, users_data):
        return api_error('Email already exists.', 409)

    new_user = {
        'email': email,
        'password': generate_password_hash(password),
        'age': str(age) if age is not None else '',
        'family_id': None,
        'role': role,
        'last_seen_at': datetime.now().isoformat(),
        'safe_zone': None,
    }

    users_data.setdefault('users', []).append(new_user)
    save_users_data(users_data)

    token = create_api_token(email)
    return api_ok(status=201, token=token, user=serialize_user(new_user))


@app.route('/api/v1/auth/login', methods=['POST'])
def api_login():
    data = get_json_payload()
    email = normalize_email(data.get('email'))
    password = (data.get('password') or '').strip()

    if not email or not is_valid_gmail(email):
        return api_error('Please enter a valid Gmail address. Only Gmail accounts are supported.', 400)

    if not password:
        return api_error('Password is required.', 400)

    users_data = get_users_data()
    user = get_user_by_email(email, users_data)

    if not user or not verify_password(user.get('password'), password):
        return api_error('Invalid email or password.', 401)

    token = create_api_token(user.get('email'))
    return api_ok(token=token, user=serialize_user(user))


@app.route('/api/v1/auth/me', methods=['GET'])
@require_api_auth
def api_me():
    current_user = g.api_user
    family_obj = None
    family_id = current_user.get('family_id')

    if family_id:
        family_obj = get_family_by_id(family_id)
        if not family_obj:
            # Auto-heal invalid family references.
            current_user['family_id'] = None
            save_users_data(g.api_users_data)

    return api_ok(
        user=serialize_user(current_user),
        family=serialize_family(family_obj, g.api_user_email)
    )


@app.route('/api/v1/family', methods=['GET'])
@require_api_auth
def api_get_family():
    current_user = g.api_user
    family_id = current_user.get('family_id')

    if not family_id:
        return api_ok(family=None)

    family_data = get_family_data()
    family_obj = get_family_by_id(family_id, family_data)

    if not family_obj:
        current_user['family_id'] = None
        save_users_data(g.api_users_data)
        return api_ok(family=None, message='Family not found. User family reference was cleared.')

    return api_ok(family=serialize_family(family_obj, g.api_user_email))


@app.route('/api/v1/family/members', methods=['GET'])
@require_api_auth
def api_get_family_members():
    current_user = g.api_user
    family_id = current_user.get('family_id')

    if not family_id:
        return api_ok(family_members=[], family_id=None, total_members=0)

    family_obj = get_family_by_id(family_id)
    if not family_obj:
        return api_ok(family_members=[], family_id=family_id, total_members=0, message='Family not found')

    current_email = g.api_user_email
    members = [
        m.get('email')
        for m in family_obj.get('members', [])
        if normalize_email(m.get('email')) != normalize_email(current_email)
    ]

    members = [m for m in members if m]
    return api_ok(family_members=members, family_id=family_id, total_members=len(members))


@app.route('/api/v1/family/create', methods=['POST'])
@require_api_auth
@require_patient_role
def api_create_family():
    current_user = g.api_user
    if current_user.get('family_id'):
        return api_error('You are already part of a family.', 409)

    data = get_json_payload()
    family_name = (data.get('family_name') or '').strip()
    family_title = (data.get('family_title') or family_name or '').strip()
    family_id = generate_family_id()
    now_iso = datetime.now().isoformat()
    current_email = g.api_user_email

    family_data = get_family_data()
    families = family_data.get('families', [])

    new_family = {
        'family_id': family_id,
        'name': family_name if family_name else f"{current_email.split('@')[0]}'s Family",
        'title': family_title if family_title else (
            family_name if family_name else f"{current_email.split('@')[0]}'s Family"
        ),
        'admin': current_email,
        'created_at': now_iso,
        'members': [{
            'email': current_email,
            'age': current_user.get('age'),
            'role': 'admin',
            'joined_at': now_iso,
            'permissions': {
                'view_location': True,
                'view_events': True,
                'receive_alerts': True,
                'manage_geofence': True,
            },
        }]
    }

    families.append(new_family)
    family_data['families'] = families

    current_user['family_id'] = family_id
    save_family_data(family_data)
    save_users_data(g.api_users_data)

    return api_ok(status=201, family=serialize_family(new_family, current_email))


@app.route('/api/v1/family/join', methods=['POST'])
@require_api_auth
def api_join_family():
    current_user = g.api_user
    if current_user.get('family_id'):
        return api_error('You are already part of a family. Leave your current family first.', 409)

    data = get_json_payload()
    family_id = (data.get('family_id') or '').strip().upper()
    invite_code = (data.get('invite_code') or '').strip()
    if not family_id and invite_code:
        family_id = parse_invite_code(invite_code)

    if not family_id:
        return api_error('Family ID is required.', 400)

    family_data = get_family_data()
    family_obj = get_family_by_id(family_id, family_data)
    if not family_obj:
        return api_error(f'Family with ID "{family_id}" not found.', 404)

    current_email = g.api_user_email
    existing_member = next(
        (m for m in family_obj.get('members', []) if normalize_email(m.get('email')) == normalize_email(current_email)),
        None
    )
    if existing_member:
        current_user['family_id'] = family_id
        save_users_data(g.api_users_data)
        return api_ok(family=serialize_family(family_obj, current_email), message='Already in this family.')

    family_obj.setdefault('members', []).append({
        'email': current_email,
        'age': current_user.get('age'),
        'role': 'member',
        'joined_at': datetime.now().isoformat(),
        'permissions': default_family_permissions(),
    })
    current_user['family_id'] = family_id

    save_family_data(family_data)
    save_users_data(g.api_users_data)

    return api_ok(family=serialize_family(family_obj, current_email))


@app.route('/api/v1/family/add-member', methods=['POST'])
@require_api_auth
@require_patient_role
def api_add_family_member():
    current_user = g.api_user
    current_email = g.api_user_email
    family_id = current_user.get('family_id')
    if not family_id:
        return api_error('You are not part of a family.', 400)

    data = get_json_payload()
    member_email = normalize_email(data.get('member_email'))

    if not member_email:
        return api_error('Member email is required.', 400)

    if member_email == normalize_email(current_email):
        return api_error('You cannot add yourself as a family member.', 400)

    users_data = g.api_users_data
    target_user = get_user_by_email(member_email, users_data)
    if not target_user:
        return api_error(f'No user found with email: {member_email}', 404)

    if target_user.get('family_id'):
        if target_user.get('family_id') == family_id:
            return api_error(f'{member_email} is already in your family.', 409)
        return api_error(f'{member_email} is already part of another family.', 409)

    family_data = get_family_data()
    family_obj = get_family_by_id(family_id, family_data)
    if not family_obj:
        return api_error('Family not found.', 404)

    family_obj.setdefault('members', []).append({
        'email': target_user.get('email'),
        'age': target_user.get('age'),
        'role': 'member',
        'joined_at': datetime.now().isoformat(),
        'permissions': default_family_permissions(),
    })
    target_user['family_id'] = family_id

    save_family_data(family_data)
    save_users_data(users_data)

    return api_ok(family=serialize_family(family_obj, current_email))


@app.route('/api/v1/family/leave', methods=['POST'])
@require_api_auth
def api_leave_family():
    current_user = g.api_user
    current_email = g.api_user_email
    family_id = current_user.get('family_id')

    if not family_id:
        return api_error('You are not part of a family.', 400)

    family_data = get_family_data()
    families = family_data.get('families', [])
    target_family = get_family_by_id(family_id, family_data)

    if target_family:
        target_family['members'] = [
            m for m in target_family.get('members', [])
            if normalize_email(m.get('email')) != normalize_email(current_email)
        ]

        # Reassign admin if needed.
        if normalize_email(target_family.get('admin')) == normalize_email(current_email):
            if target_family['members']:
                target_family['admin'] = target_family['members'][0].get('email')
                target_family['members'][0]['role'] = 'admin'
            else:
                families = [f for f in families if f.get('family_id') != family_id]
                family_data['families'] = families
        elif not target_family['members']:
            families = [f for f in families if f.get('family_id') != family_id]
            family_data['families'] = families

    current_user['family_id'] = None
    save_family_data(family_data)
    save_users_data(g.api_users_data)

    return api_ok(message='You have left the family successfully.')


@app.route('/api/v1/family/invite-code', methods=['GET'])
@require_api_auth
@require_patient_role
def api_get_family_invite_code():
    current_user = g.api_user
    family_id = current_user.get('family_id')
    if not family_id:
        return api_error('Create or join a family first.', 400)

    patient_email = g.api_user_email
    invite_code = f"{INVITE_CODE_PREFIX}{family_id}"
    invite_payload = f"{INVITE_CODE_PREFIX}{family_id}|{patient_email}"
    return api_ok(
        invite_code=invite_code,
        invite_payload=invite_payload,
        family_id=family_id,
        patient_email=patient_email,
    )


@app.route('/api/v1/family/title', methods=['PATCH'])
@require_api_auth
@require_patient_role
def api_update_family_title():
    current_user = g.api_user
    current_email = g.api_user_email
    family_id = current_user.get('family_id')

    if not family_id:
        return api_error('You are not part of a family.', 400)

    family_data = get_family_data()
    family_obj = get_family_by_id(family_id, family_data)
    if not family_obj:
        return api_error('Family not found.', 404)

    if normalize_email(family_obj.get('admin')) != normalize_email(current_email):
        return api_error('Only family admin can update family title.', 403)

    data = get_json_payload()
    title = (data.get('title') or '').strip()
    if not title:
        return api_error('Family title is required.', 400)
    if len(title) > 64:
        return api_error('Family title is too long (max 64 chars).', 400)

    family_obj['title'] = title
    save_family_data(family_data)
    return api_ok(family=serialize_family(family_obj, current_email))


@app.route('/api/v1/family/members/<member_email>', methods=['DELETE'])
@require_api_auth
@require_patient_role
def api_remove_family_member(member_email):
    target_email = normalize_email(member_email)
    current_user = g.api_user
    current_email = g.api_user_email
    family_id = current_user.get('family_id')

    if not target_email:
        return api_error('Member email is required.', 400)
    if not family_id:
        return api_error('You are not part of a family.', 400)
    if target_email == normalize_email(current_email):
        return api_error('Use leave family to remove yourself.', 400)

    family_data = get_family_data()
    family_obj = get_family_by_id(family_id, family_data)
    if not family_obj:
        return api_error('Family not found.', 404)

    if normalize_email(family_obj.get('admin')) != normalize_email(current_email):
        return api_error('Only family admin can remove members.', 403)

    before_count = len(family_obj.get('members', []))
    family_obj['members'] = [
        m for m in family_obj.get('members', [])
        if normalize_email(m.get('email')) != target_email
    ]
    if len(family_obj['members']) == before_count:
        return api_error('Member not found in this family.', 404)

    users_data = get_users_data()
    user = get_user_by_email(target_email, users_data)
    if user and user.get('family_id') == family_id:
        user['family_id'] = None
        save_users_data(users_data)

    save_family_data(family_data)
    return api_ok(family=serialize_family(family_obj, current_email))


@app.route('/api/v1/family/members/<member_email>/permissions', methods=['PATCH'])
@require_api_auth
@require_patient_role
def api_update_family_member_permissions(member_email):
    target_email = normalize_email(member_email)
    current_user = g.api_user
    current_email = g.api_user_email
    family_id = current_user.get('family_id')

    if not target_email:
        return api_error('Member email is required.', 400)
    if not family_id:
        return api_error('You are not part of a family.', 400)

    family_data = get_family_data()
    family_obj = get_family_by_id(family_id, family_data)
    if not family_obj:
        return api_error('Family not found.', 404)

    if normalize_email(family_obj.get('admin')) != normalize_email(current_email):
        return api_error('Only family admin can update permissions.', 403)

    member = next(
        (m for m in family_obj.get('members', []) if normalize_email(m.get('email')) == target_email),
        None,
    )
    if not member:
        return api_error('Member not found in this family.', 404)

    data = get_json_payload()
    member['permissions'] = normalize_member_permissions(data.get('permissions'))
    save_family_data(family_data)
    return api_ok(family=serialize_family(family_obj, current_email))


@app.route('/api/v1/care/patients', methods=['GET'])
@require_api_auth
def api_list_care_patients():
    current_user = g.api_user
    current_email = g.api_user_email
    role = normalize_role(current_user.get('role'), USER_ROLE_PATIENT)
    permissions = get_viewer_permissions(current_user, current_email)

    users_data = get_users_data()
    patient_emails = []
    if role == USER_ROLE_FAMILY:
        patient_emails = get_family_patient_emails_for_user(current_user)
    else:
        patient_emails = [normalize_email(current_email)]

    patients = []
    for patient_email in patient_emails:
        patient_user = get_user_by_email(patient_email, users_data)
        if not patient_user:
            continue
        dashboard = _build_patient_dashboard_payload(patient_user)
        patients.append({
            'patient_email': patient_email,
            'display_name': patient_email.split('@')[0],
            'is_online': dashboard.get('is_online', False),
            'last_update_at': dashboard.get('last_update_at'),
            'last_seen_at': dashboard.get('last_seen_at'),
            'last_location': (
                dashboard.get('last_location')
                if permissions.get('view_location', True)
                else None
            ),
            'permissions': permissions,
        })

    return api_ok(patients=patients, total=len(patients))


def _resolve_viewable_patient(viewer_user, viewer_email, patient_email):
    viewer_role = normalize_role(viewer_user.get('role'), USER_ROLE_PATIENT)
    target_email = normalize_email(patient_email)
    if not target_email:
        return None, None, api_error('Patient email is required.', 400)

    users_data = get_users_data()
    patient_user = get_user_by_email(target_email, users_data)
    if not patient_user:
        return None, None, api_error('Patient not found.', 404)

    patient_role = normalize_role(patient_user.get('role'), USER_ROLE_PATIENT)
    if patient_role != USER_ROLE_PATIENT:
        return None, None, api_error('Target user is not a patient.', 400)

    if viewer_role == USER_ROLE_PATIENT:
        if normalize_email(viewer_email) != target_email:
            return None, None, api_error('Patients can only view their own data.', 403)
        return patient_user, get_viewer_permissions(viewer_user, viewer_email), None

    # Family viewer: must be in same family and target must be one of family patients.
    viewable = get_family_patient_emails_for_user(viewer_user)
    if target_email not in viewable:
        return None, None, api_error('Patient is not in your care circle.', 403)
    return patient_user, get_viewer_permissions(viewer_user, viewer_email), None


@app.route('/api/v1/care/patients/<patient_email>/dashboard', methods=['GET'])
@require_api_auth
def api_get_care_patient_dashboard(patient_email):
    patient_user, permissions, error = _resolve_viewable_patient(
        g.api_user,
        g.api_user_email,
        patient_email,
    )
    if error:
        return error

    dashboard = _build_patient_dashboard_payload(patient_user)
    if not permissions.get('view_location', True):
        dashboard['safe_zone'] = None
        dashboard['last_location'] = None
        dashboard['path'] = []
        dashboard.setdefault('stats', {})['time_outside_safe_zone_minutes'] = 0
    if not permissions.get('view_events', True):
        dashboard['recent_events'] = []
        dashboard.setdefault('stats', {})['alerts_today'] = 0
        dashboard.setdefault('stats', {})['alerts_week'] = 0
    dashboard['permissions'] = permissions
    return api_ok(patient=dashboard)


@app.route('/api/v1/care/patients/<patient_email>/history', methods=['GET'])
@require_api_auth
def api_get_care_patient_history(patient_email):
    patient_user, permissions, error = _resolve_viewable_patient(
        g.api_user,
        g.api_user_email,
        patient_email,
    )
    if error:
        return error

    try:
        limit = int(request.args.get('limit') or 120)
    except (TypeError, ValueError):
        limit = 120
    limit = max(20, min(limit, 500))

    if not permissions.get('view_events', True):
        return api_ok(
            patient_email=normalize_email(patient_email),
            events=[],
            total=0,
            permissions=permissions,
        )

    events = _build_patient_timeline(patient_user, limit=limit)
    return api_ok(
        patient_email=normalize_email(patient_email),
        events=events,
        total=len(events),
        permissions=permissions,
    )


@app.route('/api/v1/care/location', methods=['POST'])
@require_api_auth
@require_patient_role
def api_post_care_location():
    data = get_json_payload()
    lat = data.get('lat')
    lng = data.get('lng')
    timestamp = (data.get('timestamp') or '').strip() or None

    try:
        lat = float(lat)
        lng = float(lng)
    except (TypeError, ValueError):
        return api_error('lat and lng are required numeric values.', 400)

    if lat < -90 or lat > 90 or lng < -180 or lng > 180:
        return api_error('Invalid latitude/longitude range.', 400)

    point = append_location_point(
        g.api_user_email,
        lat,
        lng,
        timestamp_iso=timestamp,
        source='mobile',
    )
    return api_ok(status=201, location=point)


@app.route('/api/v1/care/geofence', methods=['PATCH'])
@require_api_auth
@require_patient_role
def api_update_geofence():
    data = get_json_payload()
    safe_zone = data.get('safe_zone')

    if safe_zone is None:
        g.api_user['safe_zone'] = None
        save_users_data(g.api_users_data)
        return api_ok(safe_zone=None)

    if not isinstance(safe_zone, dict):
        return api_error('safe_zone must be an object.', 400)

    try:
        lat = float(safe_zone.get('lat'))
        lng = float(safe_zone.get('lng'))
        radius_m = float(safe_zone.get('radius_m'))
    except (TypeError, ValueError):
        return api_error('safe_zone requires numeric lat/lng/radius_m.', 400)

    if lat < -90 or lat > 90 or lng < -180 or lng > 180 or radius_m <= 0:
        return api_error('Invalid safe_zone values.', 400)

    g.api_user['safe_zone'] = {
        'lat': lat,
        'lng': lng,
        'radius_m': radius_m,
    }
    save_users_data(g.api_users_data)
    return api_ok(safe_zone=g.api_user['safe_zone'])


@app.route('/api/v1/barcode/<barcode>', methods=['GET'])
@require_api_auth
def api_get_barcode_info(barcode):
    medication = get_medication_by_barcode(barcode)
    if not medication:
        return api_error('Barcode not found.', 404)
    return api_ok(medication=medication)


@app.route('/api/v1/reminders', methods=['GET'])
@require_api_auth
def api_list_reminders():
    if normalize_role(g.api_user.get('role'), USER_ROLE_PATIENT) != USER_ROLE_PATIENT:
        return api_ok(reminders=[], total=0)

    current_email = g.api_user_email
    reminders = load_reminders()
    user_reminders = [r for r in reminders if reminder_visible_to_user(r, current_email)]
    user_reminders.sort(
        key=lambda item: (
            (reminder_times_for(item)[0] if reminder_times_for(item) else '99:99'),
            item.get('created_at', ''),
        )
    )
    return api_ok(reminders=user_reminders, total=len(user_reminders))


@app.route('/api/v1/reminders/check-now', methods=['GET'])
@require_api_auth
def api_check_reminders_now():
    current_email = g.api_user_email
    reminders = load_reminders()
    current_time = datetime.now().strftime("%H:%M")

    current_reminders = []
    for reminder in reminders:
        reminder_times = reminder_times_for(reminder)
        if reminder_visible_to_user(reminder, current_email) and current_time in reminder_times:
            current_reminders.append({
                'id': reminder.get('id'),
                'med_name': reminder.get('med_name'),
                'dose': reminder.get('dose'),
                'time': current_time,
                'times': reminder_times,
                'for_user': current_email
            })

    return api_ok(reminders=current_reminders, current_time=current_time)


@app.route('/api/v1/reminders', methods=['POST'])
@require_api_auth
@require_patient_role
def api_create_reminder():
    current_email = g.api_user_email
    current_user = g.api_user
    data = get_json_payload()

    med_name = (data.get('med_name') or data.get('medName') or 'Paracetamol').strip()
    dose = (data.get('dose') or '1 pill').strip()
    time_val_input = (data.get('time') or '08:00').strip()
    times = normalize_reminder_times(data.get('times'), fallback=time_val_input or '08:00')
    time_val = times[0]
    notification_type = (data.get('notification_type') or 'self').strip()
    email_notifications = parse_bool(data.get('email_notifications'), False)
    calendar_sync = parse_bool(data.get('calendar_sync'), False)

    if not med_name:
        return api_error('Medication name is required.', 400)
    if not dose:
        return api_error('Dose is required.', 400)

    family_members = []
    family_id = current_user.get('family_id')
    family_obj = get_family_by_id(family_id) if family_id else None
    if family_obj:
        family_members = [
            m.get('email')
            for m in family_obj.get('members', [])
            if normalize_email(m.get('email')) != normalize_email(current_email)
        ]
        family_members = [m for m in family_members if m]

    selected_family_members = []
    if notification_type == 'family_single':
        single_member = normalize_email(data.get('single_family_member') or '')
        if single_member and single_member in [normalize_email(m) for m in family_members]:
            selected_family_members = [next(m for m in family_members if normalize_email(m) == single_member)]
        else:
            return api_error('Please select one valid family member.', 400)
    elif notification_type == 'family_multiple':
        raw_members = data.get('selected_family_members', [])
        if isinstance(raw_members, str):
            raw_members = [raw_members]
        normalized_targets = {normalize_email(m) for m in raw_members}
        selected_family_members = [m for m in family_members if normalize_email(m) in normalized_targets]
        if not selected_family_members:
            return api_error('Please select at least one valid family member.', 400)
    elif notification_type == 'family_all':
        selected_family_members = family_members
    else:
        notification_type = 'self'

    reminder = {
        'user_email': current_email,
        'med_name': med_name,
        'dose': dose,
        'time': time_val,
        'times': times,
        'notification_type': notification_type,
        'selected_family_members': selected_family_members,
        'email_notifications': email_notifications,
        'created_at': datetime.now().isoformat()
    }
    save_reminder(reminder)

    email_queued = 0
    if email_notifications:
        try:
            for family_email in selected_family_members:
                send_medication_reminder_email(family_email, reminder, reminder.get('id'))
                email_queued += 1

            if selected_family_members and notification_type != 'self':
                send_medication_reminder_email(current_email, reminder, reminder.get('id'))
                email_queued += 1
        except Exception as e:
            print(f"Failed to send email notifications: {e}")

    calendar_event_created = False
    calendar_error = None
    if calendar_sync:
        try:
            now_date = datetime.now().date()
            time_obj = datetime.strptime(time_val, "%H:%M")
            start_datetime = datetime.combine(now_date, time_obj.time())
            end_datetime = start_datetime + timedelta(minutes=10)

            event = {
                'summary': f'Medication: {med_name}',
                'description': f'Dose: {dose}',
                'start': {'dateTime': start_datetime.isoformat() + "+03:00", 'timeZone': 'Africa/Cairo'},
                'end': {'dateTime': end_datetime.isoformat() + "+03:00", 'timeZone': 'Africa/Cairo'},
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'email', 'minutes': 10},
                        {'method': 'popup', 'minutes': 5},
                    ],
                },
            }
            service = get_calendar_service()
            if service:
                service.events().insert(calendarId='primary', body=event).execute()
                calendar_event_created = True
            else:
                calendar_error = 'Google Calendar service is unavailable.'
        except Exception as e:
            calendar_error = str(e)
            print(f"Failed to create calendar event: {e}")

    return api_ok(
        status=201,
        reminder=reminder,
        email_notifications_queued=email_queued,
        calendar_event_created=calendar_event_created,
        calendar_error=calendar_error
    )


@app.route('/api/v1/reminders/<reminder_id>', methods=['PATCH'])
@require_api_auth
@require_patient_role
def api_update_reminder(reminder_id):
    if not reminder_id:
        return api_error('Reminder ID is required.', 400)

    current_email = g.api_user_email
    reminders = load_reminders()
    reminder = next((r for r in reminders if r.get('id') == reminder_id), None)

    if not reminder:
        return api_error('Reminder not found.', 404)

    # For now, only reminder owner can edit reminder definition.
    if normalize_email(reminder.get('user_email')) != normalize_email(current_email):
        return api_error('Only reminder owner can edit this reminder.', 403)

    data = get_json_payload()
    existing_times = reminder_times_for(reminder)

    med_name = (data.get('med_name') or reminder.get('med_name') or '').strip()
    dose = (data.get('dose') or reminder.get('dose') or '').strip()
    time_val_input = (
        data.get('time')
        or reminder.get('time')
        or existing_times[0]
        or '08:00'
    ).strip()
    times = normalize_reminder_times(
        data.get('times') if 'times' in data else reminder.get('times'),
        fallback=time_val_input,
    )
    time_val = times[0]
    notification_type = (
        data.get('notification_type') or reminder.get('notification_type') or 'self'
    ).strip()
    email_notifications = parse_bool(
        data.get('email_notifications'),
        reminder.get('email_notifications', False),
    )
    calendar_sync = parse_bool(
        data.get('calendar_sync'),
        reminder.get('calendar_sync', False),
    )

    if not med_name:
        return api_error('Medication name is required.', 400)
    if not dose:
        return api_error('Dose is required.', 400)

    # Rebuild selected family members based on current family state.
    family_members = get_family_member_emails(current_email, include_self=False)
    selected_family_members = []

    if notification_type == 'family_single':
        single_member = normalize_email(data.get('single_family_member') or '')
        if single_member and single_member in [normalize_email(m) for m in family_members]:
            selected_family_members = [
                next(m for m in family_members if normalize_email(m) == single_member)
            ]
        else:
            return api_error('Please select one valid family member.', 400)
    elif notification_type == 'family_multiple':
        raw_members = data.get('selected_family_members', [])
        if isinstance(raw_members, str):
            raw_members = [raw_members]
        normalized_targets = {normalize_email(m) for m in raw_members}
        selected_family_members = [
            m for m in family_members if normalize_email(m) in normalized_targets
        ]
        if not selected_family_members:
            return api_error('Please select at least one valid family member.', 400)
    elif notification_type == 'family_all':
        selected_family_members = family_members
    else:
        notification_type = 'self'
        selected_family_members = []

    reminder['med_name'] = med_name
    reminder['dose'] = dose
    reminder['time'] = time_val
    reminder['times'] = times
    reminder['notification_type'] = notification_type
    reminder['selected_family_members'] = selected_family_members
    reminder['email_notifications'] = email_notifications
    reminder['calendar_sync'] = calendar_sync
    reminder['updated_at'] = datetime.now().isoformat()

    with open(REMINDERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(reminders, f, indent=2, ensure_ascii=False)

    return api_ok(message='Reminder updated successfully.', reminder=reminder)


@app.route('/api/v1/reminders/<reminder_id>', methods=['DELETE'])
@require_api_auth
@require_patient_role
def api_delete_reminder(reminder_id):
    if not reminder_id:
        return api_error('Reminder ID is required.', 400)

    current_email = g.api_user_email
    reminders = load_reminders()
    reminder_to_delete = next(
        (
            r for r in reminders
            if r.get('id') == reminder_id and reminder_visible_to_user(r, current_email)
        ),
        None
    )

    if not reminder_to_delete:
        return api_error('Reminder not found or unauthorized.', 404)

    reminders.remove(reminder_to_delete)
    with open(REMINDERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(reminders, f, indent=2, ensure_ascii=False)

    return api_ok(message='Reminder deleted successfully.', reminder_id=reminder_id)


@app.route('/api/v1/reminders/<reminder_id>/actions', methods=['POST'])
@require_api_auth
def api_record_reminder_action(reminder_id):
    """Record client-side reminder actions (offline-first mobile sync)."""
    if not reminder_id:
        return api_error('Reminder ID is required.', 400)

    data = get_json_payload()
    action = (data.get('action') or '').strip().lower()
    if action not in {'taken', 'snooze', 'dismiss', 'no_response'}:
        return api_error('Invalid action.', 400)

    actor_email = g.api_user_email

    reminders = load_reminders()
    reminder = next((r for r in reminders if r.get('id') == reminder_id), None)
    if not reminder:
        return api_error('Reminder not found.', 404)
    if not reminder_visible_to_user(reminder, actor_email):
        return api_error('Not authorized for this reminder.', 403)

    occurred_at = (data.get('occurred_at') or '').strip()
    if occurred_at:
        try:
            # Accept common ISO forms. (Keep as string in the stored event.)
            datetime.fromisoformat(occurred_at.replace('Z', '+00:00'))
        except Exception:
            occurred_at = ''

    metadata = data.get('metadata') if isinstance(data.get('metadata'), dict) else {}

    action_event = {
        'id': str(uuid.uuid4()),
        'reminder_id': reminder_id,
        'action': action,
        'actor_email': actor_email,
        'occurred_at': occurred_at or datetime.now().isoformat(),
        'metadata': metadata,
    }

    append_reminder_action(action_event)
    action_alert = _send_reminder_action_alert(
        reminder,
        action=action,
        actor_email=actor_email,
        metadata=metadata,
    )
    return api_ok(event=action_event, action_alert=action_alert)


def _send_reminder_escalation(reminder, reason, actor_email, snooze_count=0, delay_minutes=30):
    owner_email = reminder.get('user_email') or actor_email
    owner_norm = normalize_email(owner_email)
    selected_members = reminder.get('selected_family_members', [])
    if not isinstance(selected_members, list):
        selected_members = []

    actor_norm = normalize_email(actor_email)
    selected_norm = [normalize_email(x) for x in selected_members if normalize_email(x)]

    family_members = get_family_member_emails(
        owner_email,
        include_self=False,
        require_receive_alerts=True,
    )
    family_members_norm = [normalize_email(x) for x in family_members if normalize_email(x)]

    if reason in {'snooze_threshold', 'dismissed'}:
        recipients_norm = [x for x in selected_norm if x != actor_norm]
        if not recipients_norm:
            recipients_norm = [x for x in family_members_norm if x != actor_norm]
    else:
        recipients_norm = [x for x in family_members_norm if x != actor_norm]

    recipients_norm = [x for x in dict.fromkeys(recipients_norm) if x]

    if owner_norm and owner_norm != actor_norm and owner_norm not in recipients_norm:
        recipients_norm.insert(0, owner_norm)

    if not recipients_norm:
        return {
            'ok': False,
            'message': 'No family members available for escalation.',
            'recipients': [],
            'recipients_count': 0,
        }

    html_content = build_app_escalation_email(
        reminder,
        reason=reason,
        actor_email=actor_email,
        snooze_count=snooze_count,
        delay_minutes=delay_minutes
    )

    if reason == 'snooze_threshold':
        subject = f"Warning: Snoozed {snooze_count} times - {reminder.get('med_name', 'Medication')}"
    elif reason == 'dismissed':
        subject = f"Warning: Reminder dismissed - {reminder.get('med_name', 'Medication')}"
    else:
        subject = f"CRITICAL: No response for {delay_minutes} minutes - {reminder.get('med_name', 'Medication')}"

    for recipient in recipients_norm:
        send_email_async(recipient, subject, html_content)

    if reason == 'snooze_threshold':
        alert_title = "Multiple Snoozes"
        alert_message = f"{actor_email} snoozed {reminder.get('med_name', 'Medication')} {snooze_count} times."
    elif reason == 'dismissed':
        alert_title = "Reminder Dismissed"
        alert_message = f"{actor_email} dismissed the reminder for {reminder.get('med_name', 'Medication')}."
    else:
        alert_title = "Critical: No Response"
        alert_message = f"No response for {reminder.get('med_name', 'Medication')} for {delay_minutes} minutes."

    create_alert_event(
        reason,
        alert_title,
        alert_message,
        recipients_norm,
        reminder_id=reminder.get('id'),
        created_by=actor_email
    )

    return {
        'ok': True,
        'message': 'Escalation alert sent.',
        'recipients': recipients_norm,
        'recipients_count': len(recipients_norm),
    }


@app.route('/api/v1/reminders/<reminder_id>/escalate', methods=['POST'])
@require_api_auth
@require_patient_role
def api_escalate_reminder(reminder_id):
    """Escalate reminder alerts to family members from mobile app actions."""
    data = get_json_payload()
    reason = (data.get('reason') or '').strip().lower()
    if reason not in {'snooze_threshold', 'no_response', 'dismissed'}:
        return api_error('Invalid escalation reason.', 400)

    try:
        snooze_count = int(data.get('snooze_count') or 0)
    except (TypeError, ValueError):
        snooze_count = 0

    try:
        delay_minutes = int(data.get('delay_minutes') or 30)
    except (TypeError, ValueError):
        delay_minutes = 30

    actor_email = g.api_user_email
    reminders = load_reminders()
    reminder = next((r for r in reminders if r.get('id') == reminder_id), None)

    if not reminder:
        return api_error('Reminder not found.', 404)

    if not reminder_visible_to_user(reminder, actor_email):
        return api_error('Not authorized for this reminder.', 403)

    result = _send_reminder_escalation(
        reminder=reminder,
        reason=reason,
        actor_email=actor_email,
        snooze_count=snooze_count,
        delay_minutes=delay_minutes,
    )
    if not result.get('ok'):
        return api_error(result.get('message') or 'Escalation failed.', 400)

    return api_ok(
        message=result.get('message') or 'Escalation alert sent.',
        reason=reason,
        recipients=result.get('recipients', []),
        recipients_count=result.get('recipients_count', 0),
        snooze_count=snooze_count
    )


@app.route('/api/v1/alerts', methods=['GET'])
@require_api_auth
def api_get_alerts():
    permissions = get_viewer_permissions(g.api_user, g.api_user_email)
    if not permissions.get('receive_alerts', True):
        return api_ok(alerts=[], total=0, permissions=permissions)

    unread_only = parse_bool(request.args.get('unread_only'), True)
    alerts = get_alerts_for_user(g.api_user_email, unread_only=unread_only, limit=50)
    return api_ok(alerts=alerts, total=len(alerts), permissions=permissions)


@app.route('/api/v1/alerts/<alert_id>/read', methods=['POST'])
@require_api_auth
def api_mark_alert_read(alert_id):
    if not alert_id:
        return api_error('Alert ID is required.', 400)
    changed = mark_alert_read_for_user(alert_id, g.api_user_email)
    return api_ok(read=changed, alert_id=alert_id)


@app.route('/api/v1/email/status', methods=['GET'])
@require_api_auth
def api_email_status():
    try:
        if EMAIL_CONFIG.get('USE_OAUTH'):
            configured = (
                EMAIL_CONFIG.get('EMAIL_ADDRESS') and
                EMAIL_CONFIG.get('EMAIL_ADDRESS') != 'REPLACE_WITH_EMAIL_ADDRESS' and
                EMAIL_CONFIG.get('CLIENT_ID') and
                EMAIL_CONFIG.get('CLIENT_ID') != 'REPLACE_WITH_CLIENT_ID' and
                EMAIL_CONFIG.get('CLIENT_SECRET') and
                EMAIL_CONFIG.get('CLIENT_SECRET') != 'REPLACE_WITH_CLIENT_SECRET' and
                EMAIL_CONFIG.get('REFRESH_TOKEN') and
                EMAIL_CONFIG.get('REFRESH_TOKEN') != 'REPLACE_WITH_REFRESH_TOKEN'
            )
            provider = 'Gmail OAuth 2.0'
            smtp_server = 'OAuth 2.0 (Secure)'
        else:
            configured = (
                EMAIL_CONFIG.get('EMAIL_ADDRESS') and
                EMAIL_CONFIG.get('EMAIL_ADDRESS') not in [
                    'your-email@gmail.com',
                    'your-email@outlook.com',
                    'REPLACE_WITH_EMAIL_ADDRESS',
                    'REPLACE_WITH_OUTLOOK_EMAIL',
                    'REPLACE_WITH_YAHOO_EMAIL',
                    'REPLACE_WITH_SMTP_EMAIL'
                ] and
                EMAIL_CONFIG.get('EMAIL_PASSWORD') and
                EMAIL_CONFIG.get('EMAIL_PASSWORD') not in [
                    'your-app-password',
                    'your-password',
                    'REPLACE_WITH_APP_PASSWORD',
                    'REPLACE_WITH_OUTLOOK_PASSWORD',
                    'REPLACE_WITH_YAHOO_APP_PASSWORD',
                    'REPLACE_WITH_SMTP_PASSWORD'
                ]
            )

            provider = 'Unknown'
            if EMAIL_CONFIG.get('SMTP_SERVER'):
                if 'gmail' in EMAIL_CONFIG['SMTP_SERVER']:
                    provider = 'Gmail'
                elif 'outlook' in EMAIL_CONFIG['SMTP_SERVER']:
                    provider = 'Outlook'
                elif 'yahoo' in EMAIL_CONFIG['SMTP_SERVER']:
                    provider = 'Yahoo'
                else:
                    provider = 'Custom SMTP'
            smtp_server = EMAIL_CONFIG.get('SMTP_SERVER', 'Not set')

        return api_ok(
            configured=configured,
            provider=provider,
            smtp_server=smtp_server,
            email_address=EMAIL_CONFIG.get('EMAIL_ADDRESS', 'Not set'),
            oauth_enabled=EMAIL_CONFIG.get('USE_OAUTH', False)
        )
    except Exception as e:
        print(f"Error checking email status: {e}")
        return api_error('Failed to check email configuration.', 500)


@app.route('/api/v1/email/test-gmail-oauth', methods=['POST'])
@require_api_auth
def api_test_gmail_oauth():
    try:
        if not EMAIL_CONFIG.get('USE_OAUTH'):
            return api_error('OAuth is not enabled.', 400)

        gmail_service = GmailOAuthService(EMAIL_CONFIG)
        access_token = gmail_service.get_access_token()

        if access_token:
            return api_ok(
                message='Gmail OAuth connection successful.',
                email=EMAIL_CONFIG.get('EMAIL_ADDRESS')
            )

        return api_error('Failed to get access token. Check OAuth credentials.', 400)
    except Exception as e:
        print(f"Error testing Gmail OAuth: {e}")
        return api_error('Gmail OAuth test failed.', 500, details=str(e))


@app.route('/api/v1/email/test', methods=['POST'])
@require_api_auth
def api_test_email():
    try:
        data = get_json_payload()
        recipients = data.get('recipients', [])
        test_type = data.get('test_type', 'manual_test')
        template_type = data.get('template_type', 'normal')

        if not recipients or not isinstance(recipients, list):
            return api_error('At least one recipient is required.', 400)

        recipients = [normalize_email(r) for r in recipients if normalize_email(r)]
        if not recipients:
            return api_error('At least one valid recipient is required.', 400)

        user_email = g.api_user_email
        test_reminder = {
            'med_name': 'Test Medication (Aspirin)',
            'dose': '1 pill (100mg)',
            'time': datetime.now().strftime('%H:%M'),
            'user_email': user_email,
            'for_user': user_email
        }

        template_subjects = {
            'normal': 'Test: Medication Reminder',
            'warning_snooze': 'Test: Multiple Snoozes Warning',
            'warning_rejected': 'Test: Medication Rejected Warning',
            'warning_dismissed': 'Test: Reminder Dismissed Warning',
            'critical_no_response': 'Test: Critical No Response Alert',
            'critical_emergency': 'Test: Emergency Alert',
            'followup_missed': 'Test: Missed Dose Follow-up',
            'success_taken': 'Test: Medication Taken Confirmation'
        }
        subject = template_subjects.get(template_type, 'Test Email - MedReminder')

        sent_count = 0
        failed_recipients = []

        for recipient in recipients:
            try:
                response_token = None
                if template_type not in ['critical_no_response', 'critical_emergency', 'success_taken']:
                    response_token = str(uuid.uuid4())
                    save_email_response({
                        'token': response_token,
                        'reminder_id': 'test_' + str(uuid.uuid4()),
                        'recipient_email': recipient,
                        'reminder': test_reminder,
                        'type': 'test',
                        'created_at': datetime.now().isoformat(),
                        'responded': False,
                        'test_type': test_type,
                        'template_type': template_type
                    })

                html_content = get_template_by_type(
                    template_type,
                    test_reminder,
                    response_token,
                    family_members=recipients,
                    snooze_count=4
                )

                send_email_async(recipient, subject, html_content, response_token)
                sent_count += 1
            except Exception as send_error:
                failed_recipients.append(f"{recipient}: {str(send_error)}")

        if sent_count == 0:
            return api_error('Failed to send test emails.', 500, failed_recipients=failed_recipients)

        return api_ok(
            message=f'Test emails queued for {sent_count} recipient(s).',
            sent_count=sent_count,
            template_type=template_type,
            failed_recipients=failed_recipients
        )
    except Exception as e:
        print(f"Error sending test emails: {e}")
        return api_error('Internal server error while sending test emails.', 500)





#index


def get_session_user_context():
    email = normalize_email(session.get('user_email'))
    if not email:
        return None, None
    users_data = get_users_data()
    user = get_user_by_email(email, users_data)
    return user, users_data

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/logout')
def logout_web():
    session.pop('user_email', None)
    flash('Logged out successfully.', 'success')
    return redirect(url_for('login'))




#login

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = normalize_email(request.form.get('email'))
        password = request.form.get('password') or ''

        # Validate Gmail address
        if not is_valid_gmail(email):
            flash('Please enter a valid Gmail address. Only Gmail accounts are supported.', 'danger')
            return render_template('login.html')

        user = get_user_by_email(email)
        if user and verify_password(user.get('password'), password):
            session['user_email'] = email
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid email or password!', 'danger')
    return render_template('login.html')


#Dashboard

@app.route('/dashboard')
def dashboard():
    current_user, _ = get_session_user_context()
    if not current_user:
        return redirect(url_for('login'))

    email = normalize_email(current_user.get('email'))
    role = normalize_role(current_user.get('role'), USER_ROLE_PATIENT)
    family_id = current_user.get('family_id')
    family_obj = get_family_by_id(family_id) if family_id else None
    family_serialized = serialize_family(family_obj, email) if family_obj else None

    if role == USER_ROLE_FAMILY:
        linked_patients = get_family_patient_emails_for_user(current_user)
        selected_patient = normalize_email(request.args.get('patient'))
        if not selected_patient or selected_patient not in linked_patients:
            selected_patient = linked_patients[0] if linked_patients else ''

        family_dashboard = None
        care_history = []
        if selected_patient:
            patient_user, permissions, error = _resolve_viewable_patient(
                current_user,
                email,
                selected_patient,
            )
            if error is None and patient_user:
                family_dashboard = _build_patient_dashboard_payload(patient_user)
                if not permissions.get('view_location', True):
                    family_dashboard['safe_zone'] = None
                    family_dashboard['last_location'] = None
                    family_dashboard['path'] = []
                    family_dashboard.setdefault('stats', {})['time_outside_safe_zone_minutes'] = 0
                if not permissions.get('view_events', True):
                    family_dashboard['recent_events'] = []
                    family_dashboard.setdefault('stats', {})['alerts_today'] = 0
                    family_dashboard.setdefault('stats', {})['alerts_week'] = 0
                family_dashboard['permissions'] = permissions
                care_history = (
                    _build_patient_timeline(patient_user, limit=180)
                    if permissions.get('view_events', True)
                    else []
                )

        viewer_permissions = get_viewer_permissions(current_user, email)
        care_alerts = (
            get_alerts_for_user(email, unread_only=True, limit=30)
            if viewer_permissions.get('receive_alerts', True)
            else []
        )

        return render_template(
            'dashboard.html',
            user=current_user,
            role=role,
            is_family=True,
            reminders=[],
            family_members_emails=[],
            family=family_serialized,
            linked_patients=linked_patients,
            selected_patient=selected_patient,
            family_dashboard=family_dashboard,
            care_history=care_history[:40],
            care_alerts=care_alerts,
        )

    reminders = load_reminders()
    user_reminders = [
        r for r in reminders
        if normalize_email(r.get('user_email')) == email and not parse_bool(r.get('is_deleted'), False)
    ]
    user_reminders.sort(key=lambda item: (item.get('time', ''), item.get('created_at', '')))

    family_members_emails = []
    if family_obj:
        members = [
            m for m in family_obj.get('members', [])
            if normalize_email(m.get('email')) != email
        ]
        family_members_emails = [m.get('email') for m in members if m.get('email')]

    return render_template(
        'dashboard.html',
        user=current_user,
        role=role,
        is_family=False,
        reminders=user_reminders,
        family_members_emails=family_members_emails,
        family=family_serialized,
        linked_patients=[],
        selected_patient='',
        family_dashboard=None,
        care_history=[],
        care_alerts=[],
    )



#Signup

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = normalize_email(request.form.get('email'))
        password = request.form.get('password') or ''
        age = (request.form.get('age') or '').strip()
        role = normalize_role(request.form.get('role'), USER_ROLE_PATIENT)

        # Validate Gmail address
        if not is_valid_gmail(email):
            flash('Please enter a valid Gmail address. Only Gmail accounts are supported.', 'danger')
            return render_template('signup.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('signup.html')

        try:
            age_num = int(age)
            if age_num < 1 or age_num > 120:
                raise ValueError
        except (TypeError, ValueError):
            flash('Please enter a valid age between 1 and 120.', 'danger')
            return render_template('signup.html')

        users_data = get_users_data()
        users = users_data.get('users', [])

        if any(normalize_email(u.get('email')) == email for u in users):
            flash('Email already exists!', 'danger')
            return render_template('signup.html')

        hashed_password = generate_password_hash(password)

        users.append({
            'email': email,
            'password': hashed_password,
            'age': age,
            'family_id': None,
            'role': role,
            'last_seen_at': None,
            'safe_zone': None,
        })
        users_data['users'] = users

        try:
            save_users_data(users_data)
            if role == USER_ROLE_FAMILY:
                flash('Family account created! Join a care circle using invite code.', 'success')
            else:
                flash('Patient account created successfully! Please set up your family.', 'success')

            # Log the user in and redirect to family setup
            session['user_email'] = email
            return redirect(url_for('family_setup'))
        except Exception as e:
            print(f"Error saving data: {e}")
            flash('An error occurred while saving your data.', 'danger')

    return render_template('signup.html')


@app.route('/family-setup')
def family_setup():
    """Family setup page for new users"""
    current_user, _ = get_session_user_context()
    if not current_user:
        return redirect(url_for('login'))

    if current_user and current_user.get('family_id'):
        flash('You are already part of a family!', 'info')
        return redirect(url_for('dashboard'))

    role = normalize_role(current_user.get('role'), USER_ROLE_PATIENT)
    allow_create = role == USER_ROLE_PATIENT
    return render_template('family-setup.html', allow_create=allow_create, role=role)


def generate_family_id():
    """Generate a unique family ID"""
    import random
    import string

    while True:
        # Generate a 8-character family ID (letters and numbers)
        family_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

        # Check if it already exists
        family_data = get_family_data()
        existing_ids = [f.get('family_id') for f in family_data.get('families', [])]

        if family_id not in existing_ids:
            return family_id


@app.route('/create-family', methods=['POST'])
def create_family():
    """Create a new family"""
    current_user, users_data = get_session_user_context()
    if not current_user:
        return redirect(url_for('login'))

    email = normalize_email(current_user.get('email'))
    role = normalize_role(current_user.get('role'), USER_ROLE_PATIENT)
    if role != USER_ROLE_PATIENT:
        flash('Family members cannot create a new family. Please join via invite code.', 'danger')
        return redirect(url_for('family_setup'))

    family_name = request.form.get('family_name', '').strip()
    family_title = request.form.get('family_title', '').strip()

    if current_user.get('family_id'):
        flash('You are already part of a family!', 'warning')
        return redirect(url_for('dashboard'))

    try:
        # Generate unique family ID
        family_id = generate_family_id()

        # Update user with family_id
        current_user['family_id'] = family_id
        save_users_data(users_data)

        # Create family in families.json
        family_data = get_family_data()
        families = family_data.get('families', [])

        new_family = {
            'family_id': family_id,
            'name': family_name if family_name else f"{email.split('@')[0]}'s Family",
            'title': family_title if family_title else (
                family_name if family_name else f"{email.split('@')[0]}'s Family"
            ),
            'admin': email,
            'created_at': datetime.now().isoformat(),
            'members': [{
                'email': email,
                'age': current_user.get('age'),
                'role': 'admin',
                'joined_at': datetime.now().isoformat(),
                'permissions': {
                    'view_location': True,
                    'view_events': True,
                    'receive_alerts': True,
                    'manage_geofence': True,
                },
            }]
        }

        families.append(new_family)
        family_data['families'] = families
        save_family_data(family_data)

        flash(f'Family created successfully! Your Family ID is: {family_id}', 'success')
        return redirect(url_for('family'))

    except Exception as e:
        print(f"Error creating family: {e}")
        flash('An error occurred while creating your family.', 'danger')
        return redirect(url_for('family_setup'))


@app.route('/join-family', methods=['POST'])
def join_family():
    """Join an existing family"""
    current_user, users_data = get_session_user_context()
    if not current_user:
        return redirect(url_for('login'))

    email = normalize_email(current_user.get('email'))
    raw_family_id = request.form.get('family_id', '').strip().upper()
    raw_invite_code = request.form.get('invite_code', '').strip()
    family_id = raw_family_id or parse_invite_code(raw_invite_code)

    if not family_id:
        flash('Please enter a valid Family ID or Invite Code!', 'danger')
        return redirect(url_for('family_setup'))

    if current_user.get('family_id'):
        flash('You are already part of a family! Leave your current family first.', 'warning')
        return redirect(url_for('dashboard'))

    try:
        # Find the family
        family_data = get_family_data()
        families = family_data.get('families', [])
        target_family = next((f for f in families if f.get('family_id') == family_id), None)

        if not target_family:
            flash(f'Family with ID "{family_id}" not found!', 'danger')
            return redirect(url_for('family_setup'))

        # Check if user is already a member
        existing_member = next((m for m in target_family.get('members', []) if m.get('email') == email), None)
        if existing_member:
            flash('You are already a member of this family!', 'warning')
            return redirect(url_for('family_setup'))

        # Add user to family
        target_family['members'].append({
            'email': email,
            'age': current_user.get('age'),
            'role': 'member',
            'joined_at': datetime.now().isoformat(),
            'permissions': default_family_permissions(),
        })

        # Update user with family_id
        current_user['family_id'] = family_id

        # Save both files
        save_family_data(family_data)
        save_users_data(users_data)

        family_name = target_family.get('name', f'Family {family_id}')
        flash(f'Successfully joined "{family_name}"!', 'success')
        return redirect(url_for('family'))

    except Exception as e:
        print(f"Error joining family: {e}")
        flash('An error occurred while joining the family.', 'danger')
        return redirect(url_for('family_setup'))


@app.route('/add-family-member', methods=['POST'])
def add_family_member():
    """Add a family member by email"""
    current_user, users_data = get_session_user_context()
    if not current_user:
        return redirect(url_for('login'))

    email = normalize_email(current_user.get('email'))
    if normalize_role(current_user.get('role'), USER_ROLE_PATIENT) != USER_ROLE_PATIENT:
        flash('Family members cannot add other members.', 'danger')
        return redirect(url_for('family'))

    member_email = request.form.get('member_email', '').strip().lower()

    if not is_valid_gmail(member_email):
        flash('Please enter a valid email address!', 'danger')
        return redirect(url_for('family'))

    if member_email == email:
        flash('You cannot add yourself as a family member!', 'warning')
        return redirect(url_for('family'))

    try:
        if not current_user.get('family_id'):
            flash('You are not part of a family!', 'danger')
            return redirect(url_for('family_setup'))

        family_id = current_user.get('family_id')

        # Check if the member email exists in users
        target_user = next((u for u in users_data.get('users', []) if u.get('email') == member_email), None)
        if not target_user:
            flash(f'No user found with email: {member_email}', 'danger')
            return redirect(url_for('family'))

        # Check if user already has a family
        if target_user.get('family_id'):
            if target_user.get('family_id') == family_id:
                flash(f'{member_email} is already in your family!', 'warning')
            else:
                flash(f'{member_email} is already part of another family!', 'warning')
            return redirect(url_for('family'))

        # Add user to family
        family_data = get_family_data()
        families = family_data.get('families', [])
        target_family = next((f for f in families if f.get('family_id') == family_id), None)

        if not target_family:
            flash('Family not found!', 'danger')
            return redirect(url_for('family'))

        if normalize_email(target_family.get('admin')) != email:
            flash('Only family admin can add members.', 'danger')
            return redirect(url_for('family'))

        # Add member to family
        target_family['members'].append({
            'email': member_email,
            'age': target_user.get('age'),
            'role': 'member',
            'joined_at': datetime.now().isoformat(),
            'permissions': default_family_permissions(),
        })

        # Update user's family_id
        target_user['family_id'] = family_id

        # Save both files
        save_family_data(family_data)
        save_users_data(users_data)

        flash(f'Successfully added {member_email} to your family!', 'success')
        return redirect(url_for('family'))

    except Exception as e:
        print(f"Error adding family member: {e}")
        flash('An error occurred while adding the family member.', 'danger')
        return redirect(url_for('family'))


@app.route('/exit-family', methods=['GET'])
def exit_family():
    """Leave the current family"""
    current_user, users_data = get_session_user_context()
    if not current_user:
        return redirect(url_for('login'))

    email = normalize_email(current_user.get('email'))

    try:
        if not current_user.get('family_id'):
            flash('You are not part of a family!', 'warning')
            return redirect(url_for('dashboard'))

        family_id = current_user.get('family_id')

        # Remove user from family
        family_data = get_family_data()
        families = family_data.get('families', [])
        target_family = next((f for f in families if f.get('family_id') == family_id), None)

        if target_family:
            # Remove user from family members
            target_family['members'] = [
                m for m in target_family.get('members', [])
                if normalize_email(m.get('email')) != email
            ]

            # If family is empty, remove it entirely
            if len(target_family['members']) == 0:
                families = [f for f in families if f.get('family_id') != family_id]
                family_data['families'] = families
            elif normalize_email(target_family.get('admin')) == email:
                new_admin = target_family['members'][0]
                target_family['admin'] = normalize_email(new_admin.get('email'))
                new_admin['role'] = 'admin'
                new_admin['permissions'] = {
                    'view_location': True,
                    'view_events': True,
                    'receive_alerts': True,
                    'manage_geofence': True,
                }

        # Remove family_id from user
        current_user['family_id'] = None

        # Save both files
        save_family_data(family_data)
        save_users_data(users_data)

        flash('You have successfully left your family. You can create a new family or join another one.', 'success')
        return redirect(url_for('family_setup'))

    except Exception as e:
        print(f"Error leaving family: {e}")
        flash('An error occurred while leaving the family.', 'danger')
        return redirect(url_for('family'))





#family


@app.route('/family')
def family():
    if request.args:
        return redirect(url_for('family'))
    current, data = get_session_user_context()
    if not current:
        return redirect(url_for('login'))
    email = normalize_email(current.get('email'))
    role = normalize_role(current.get('role'), USER_ROLE_PATIENT)
    family_id = current.get('family_id')

    # If user doesn't have a family, redirect to family setup
    if not family_id:
        return redirect(url_for('family_setup'))

    family_data = get_family_data()
    family_obj = get_family_by_id(family_id, family_data)

    # If family doesn't exist, redirect to family setup
    if not family_obj:
        flash('Your family no longer exists. Please create a new family or join another one.', 'warning')
        # Clear the invalid family_id from user
        current['family_id'] = None
        save_users_data(data)
        return redirect(url_for('family_setup'))

    family_view = serialize_family(family_obj, email)
    members = family_view.get('members', [])
    invite_code = f"{INVITE_CODE_PREFIX}{family_id}"
    invite_payload = f"{INVITE_CODE_PREFIX}{family_id}|{email}"
    can_edit = role == USER_ROLE_PATIENT and family_view.get('is_admin') is True

    linked_patients = get_family_patient_emails_for_user(current) if role == USER_ROLE_FAMILY else []

    return render_template(
        'family.html',
        user=current,
        role=role,
        family=family_view,
        family_members=members,
        family_id=family_id,
        family_title=family_view.get('title') or family_view.get('name'),
        invite_code=invite_code,
        invite_payload=invite_payload,
        can_edit_family=can_edit,
        linked_patients=linked_patients,
    )


@app.route('/update-family-title', methods=['POST'])
def update_family_title_web():
    current_user, _ = get_session_user_context()
    if not current_user:
        return redirect(url_for('login'))

    current_email = normalize_email(current_user.get('email'))
    if normalize_role(current_user.get('role'), USER_ROLE_PATIENT) != USER_ROLE_PATIENT:
        flash('Only patient admin can update family title.', 'danger')
        return redirect(url_for('family'))

    family_id = current_user.get('family_id')
    if not family_id:
        flash('You are not part of a family.', 'warning')
        return redirect(url_for('family_setup'))

    family_data = get_family_data()
    family_obj = get_family_by_id(family_id, family_data)
    if not family_obj:
        flash('Family not found.', 'danger')
        return redirect(url_for('family_setup'))

    if normalize_email(family_obj.get('admin')) != current_email:
        flash('Only family admin can update family title.', 'danger')
        return redirect(url_for('family'))

    title = (request.form.get('family_title') or '').strip()
    if not title:
        flash('Family title is required.', 'danger')
        return redirect(url_for('family'))
    if len(title) > 64:
        flash('Family title must be 64 characters or less.', 'danger')
        return redirect(url_for('family'))

    family_obj['title'] = title
    save_family_data(family_data)
    flash('Family title updated.', 'success')
    return redirect(url_for('family'))


@app.route('/remove-family-member', methods=['POST'])
def remove_family_member_web():
    current_user, users_data = get_session_user_context()
    if not current_user:
        return redirect(url_for('login'))

    current_email = normalize_email(current_user.get('email'))
    if normalize_role(current_user.get('role'), USER_ROLE_PATIENT) != USER_ROLE_PATIENT:
        flash('Only patient admin can remove members.', 'danger')
        return redirect(url_for('family'))

    family_id = current_user.get('family_id')
    member_email = normalize_email(request.form.get('member_email'))
    if not family_id or not member_email:
        flash('Invalid family/member data.', 'danger')
        return redirect(url_for('family'))

    family_data = get_family_data()
    family_obj = get_family_by_id(family_id, family_data)
    if not family_obj:
        flash('Family not found.', 'danger')
        return redirect(url_for('family_setup'))

    if normalize_email(family_obj.get('admin')) != current_email:
        flash('Only family admin can remove members.', 'danger')
        return redirect(url_for('family'))
    if member_email == current_email:
        flash('Use leave family to remove yourself.', 'warning')
        return redirect(url_for('family'))

    before = len(family_obj.get('members', []))
    family_obj['members'] = [
        m for m in family_obj.get('members', [])
        if normalize_email(m.get('email')) != member_email
    ]
    if len(family_obj['members']) == before:
        flash('Member not found in this family.', 'warning')
        return redirect(url_for('family'))

    target = get_user_by_email(member_email, users_data)
    if target and target.get('family_id') == family_id:
        target['family_id'] = None
        save_users_data(users_data)

    save_family_data(family_data)
    flash('Family member removed.', 'success')
    return redirect(url_for('family'))


@app.route('/update-family-member-permissions', methods=['POST'])
def update_family_member_permissions_web():
    current_user, _ = get_session_user_context()
    if not current_user:
        return redirect(url_for('login'))

    current_email = normalize_email(current_user.get('email'))
    if normalize_role(current_user.get('role'), USER_ROLE_PATIENT) != USER_ROLE_PATIENT:
        flash('Only patient admin can update permissions.', 'danger')
        return redirect(url_for('family'))

    family_id = current_user.get('family_id')
    member_email = normalize_email(request.form.get('member_email'))
    if not family_id or not member_email:
        flash('Invalid family/member data.', 'danger')
        return redirect(url_for('family'))

    family_data = get_family_data()
    family_obj = get_family_by_id(family_id, family_data)
    if not family_obj:
        flash('Family not found.', 'danger')
        return redirect(url_for('family_setup'))

    if normalize_email(family_obj.get('admin')) != current_email:
        flash('Only family admin can update permissions.', 'danger')
        return redirect(url_for('family'))

    member = next(
        (
            m for m in family_obj.get('members', [])
            if normalize_email(m.get('email')) == member_email
        ),
        None,
    )
    if not member:
        flash('Member not found in this family.', 'warning')
        return redirect(url_for('family'))

    payload = {
        'view_location': request.form.get('view_location') == 'on',
        'view_events': request.form.get('view_events') == 'on',
        'receive_alerts': request.form.get('receive_alerts') == 'on',
        'manage_geofence': request.form.get('manage_geofence') == 'on',
    }
    member['permissions'] = normalize_member_permissions(payload)
    save_family_data(family_data)
    flash('Permissions updated.', 'success')
    return redirect(url_for('family'))


@app.route('/mark-alert-read/<alert_id>', methods=['POST'])
def mark_alert_read_web(alert_id):
    current_user, _ = get_session_user_context()
    if not current_user:
        return redirect(url_for('login'))

    email = normalize_email(current_user.get('email'))
    mark_alert_read_for_user(alert_id, email)
    redirect_target = request.form.get('next') or request.referrer or url_for('dashboard')
    return redirect(redirect_target)


def _get_family_members_for_reminder(user_email, user_family_id):
    family_members = []
    family_obj = get_family_by_id(user_family_id) if user_family_id else None
    if family_obj:
        family_members = [
            normalize_email(m.get('email'))
            for m in family_obj.get('members', [])
            if normalize_email(m.get('email')) and normalize_email(m.get('email')) != user_email
        ]
    return family_members


def _resolve_reminder_targets(form_data, family_members):
    notification_type = (form_data.get('notification_type') or 'self').strip()

    selected_family_members = []
    single_family_member = ''

    if notification_type == 'family_single':
        single_member = normalize_email(form_data.get('single_family_member'))
        if single_member and single_member in family_members:
            selected_family_members = [single_member]
            single_family_member = single_member
        else:
            return None, None, None, 'Please select one valid family member.'
    elif notification_type == 'family_multiple':
        selected = [normalize_email(x) for x in form_data.getlist('selected_family_members')]
        selected_family_members = [x for x in selected if x in family_members]
        if not selected_family_members:
            return None, None, None, 'Please select at least one valid family member.'
    elif notification_type == 'family_all':
        selected_family_members = list(family_members)
    else:
        notification_type = 'self'
        selected_family_members = []

    return notification_type, selected_family_members, single_family_member, None


def _render_reminder_form(
    *,
    user_email,
    family_members,
    med_name,
    dose,
    time_val,
    notification_type='self',
    selected_family_members=None,
    single_family_member='',
    email_notifications=True,
    is_edit=False,
    form_action=None,
    reminder_id='',
):
    selected_family_members = selected_family_members or []
    return render_template(
        'add_reminder.html',
        email=user_email,
        medName=med_name,
        dose=dose,
        time_val=time_val,
        family_members=family_members,
        selected_notification_type=notification_type,
        selected_family_members=selected_family_members,
        selected_single_family_member=single_family_member,
        email_notifications_enabled=email_notifications,
        is_edit=is_edit,
        form_action=form_action or url_for('add_reminder'),
        reminder_id=reminder_id,
    )


@app.route('/add_reminder', methods=['GET', 'POST'])
def add_reminder():
    current_user, _ = get_session_user_context()
    if not current_user:
        return redirect(url_for('login'))

    user_email = normalize_email(current_user.get('email'))
    if normalize_role(current_user.get('role'), USER_ROLE_PATIENT) != USER_ROLE_PATIENT:
        flash('Family members cannot create reminders.', 'danger')
        return redirect(url_for('dashboard'))

    family_members = _get_family_members_for_reminder(user_email, current_user.get('family_id'))

    if request.method == 'POST':
        med_name = (request.form.get('medName') or '').strip()
        dose = (request.form.get('dose') or '').strip()
        time_val = (request.form.get('time') or '').strip()
        notification_type = (request.form.get('notification_type') or 'self').strip()
        email_notifications = request.form.get('email_notifications') == 'on'
        selected_members_raw = [normalize_email(x) for x in request.form.getlist('selected_family_members')]
        single_member_raw = normalize_email(request.form.get('single_family_member'))

        if not med_name:
            flash('Medication name is required.', 'danger')
            return _render_reminder_form(
                user_email=user_email,
                family_members=family_members,
                med_name='',
                dose=dose,
                time_val=time_val or '08:00',
                notification_type=notification_type,
                selected_family_members=selected_members_raw,
                single_family_member=single_member_raw,
                email_notifications=email_notifications,
            )
        if not dose:
            flash('Dose is required.', 'danger')
            return _render_reminder_form(
                user_email=user_email,
                family_members=family_members,
                med_name=med_name,
                dose='',
                time_val=time_val or '08:00',
                notification_type=notification_type,
                selected_family_members=selected_members_raw,
                single_family_member=single_member_raw,
                email_notifications=email_notifications,
            )
        try:
            datetime.strptime(time_val, "%H:%M")
        except ValueError:
            flash('Time must be in HH:MM format.', 'danger')
            return _render_reminder_form(
                user_email=user_email,
                family_members=family_members,
                med_name=med_name,
                dose=dose,
                time_val='08:00',
                notification_type=notification_type,
                selected_family_members=selected_members_raw,
                single_family_member=single_member_raw,
                email_notifications=email_notifications,
            )

        notification_type, selected_family_members, single_family_member, target_error = _resolve_reminder_targets(
            request.form,
            family_members,
        )
        if target_error:
            flash(target_error, 'danger')
            return _render_reminder_form(
                user_email=user_email,
                family_members=family_members,
                med_name=med_name,
                dose=dose,
                time_val=time_val,
                notification_type=(request.form.get('notification_type') or 'self').strip(),
                selected_family_members=selected_members_raw,
                single_family_member=single_member_raw,
                email_notifications=email_notifications,
            )

        now_date = datetime.now().date()
        time_obj = datetime.strptime(time_val, "%H:%M")
        start_datetime = datetime.combine(now_date, time_obj.time())
        end_datetime = start_datetime + timedelta(minutes=10)

        start_time = start_datetime.isoformat() + "+03:00"
        end_time = end_datetime.isoformat() + "+03:00"

        reminder = {
            'id': str(uuid.uuid4()),
            'user_email': user_email,
            'med_name': med_name,
            'dose': dose,
            'time': time_val,
            'notification_type': notification_type,
            'selected_family_members': selected_family_members,
            'single_family_member': single_family_member,
            'family_member_email': single_family_member,
            'email_notifications': email_notifications,
            'calendar_sync': False,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
        }
        reminders = load_reminders()
        reminders.append(reminder)
        with open(REMINDERS_FILE, 'w', encoding='utf-8') as f:
            json.dump(reminders, f, indent=2, ensure_ascii=False)

        # Send email notifications if enabled
        if email_notifications:
            try:
                # Send to selected family members
                for family_email in selected_family_members:
                    send_medication_reminder_email(family_email, reminder, reminder.get('id'))

                # Also send to the user if they selected family members
                if selected_family_members and notification_type != 'self':
                    send_medication_reminder_email(user_email, reminder, reminder.get('id'))

            except Exception as e:
                print(f"Failed to send email notifications: {e}")
                flash('Reminder created but email notifications failed.', 'warning')

        try:
            service = get_calendar_service()
            event = {
                'summary': f'تناول دواء {med_name}',
                'description': f'جرعة {dose}',
                'start': {'dateTime': start_time, 'timeZone': 'Africa/Cairo'},
                'end': {'dateTime': end_time, 'timeZone': 'Africa/Cairo'},
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'email', 'minutes': 10},
                        {'method': 'popup', 'minutes': 5},
                    ],
                },
            }
            service.events().insert(calendarId='primary', body=event).execute()
        except Exception as e:
            print("Failed to create calendar event:", e)
            flash('Failed to add event to Google Calendar.', 'danger')

        success_message = 'Reminder created successfully!'
        if email_notifications and selected_family_members:
            success_message += f' Email notifications sent to {len(selected_family_members)} family member(s).'

        flash(success_message, 'success')
        return redirect(url_for('dashboard'))

    return _render_reminder_form(
        user_email=user_email,
        family_members=family_members,
        med_name='Paracetamol',
        dose='1 pill',
        time_val='08:00',
        notification_type='self',
        selected_family_members=[],
        single_family_member='',
        email_notifications=True,
    )











@app.route('/edit_reminder/<reminder_id>', methods=['GET', 'POST'])
def edit_reminder(reminder_id):
    current_user, _ = get_session_user_context()
    if not current_user:
        return redirect(url_for('login'))

    user_email = normalize_email(current_user.get('email'))
    if normalize_role(current_user.get('role'), USER_ROLE_PATIENT) != USER_ROLE_PATIENT:
        flash('Family members cannot edit reminders.', 'danger')
        return redirect(url_for('dashboard'))

    reminders = load_reminders()
    reminder = next(
        (
            r for r in reminders
            if r.get('id') == reminder_id and normalize_email(r.get('user_email')) == user_email
        ),
        None,
    )
    if not reminder:
        flash('Reminder not found.', 'danger')
        return redirect(url_for('dashboard'))

    family_members = _get_family_members_for_reminder(user_email, current_user.get('family_id'))

    if request.method == 'POST':
        med_name = (request.form.get('medName') or '').strip()
        dose = (request.form.get('dose') or '').strip()
        time_val = (request.form.get('time') or '').strip()
        email_notifications = request.form.get('email_notifications') == 'on'
        notification_type = (request.form.get('notification_type') or 'self').strip()
        selected_members_raw = [normalize_email(x) for x in request.form.getlist('selected_family_members')]
        single_member_raw = normalize_email(request.form.get('single_family_member'))

        if not med_name:
            flash('Medication name is required.', 'danger')
            return _render_reminder_form(
                user_email=user_email,
                family_members=family_members,
                med_name='',
                dose=dose,
                time_val=time_val or reminder.get('time') or '08:00',
                notification_type=notification_type,
                selected_family_members=selected_members_raw,
                single_family_member=single_member_raw,
                email_notifications=email_notifications,
                is_edit=True,
                form_action=url_for('edit_reminder', reminder_id=reminder_id),
                reminder_id=reminder_id,
            )
        if not dose:
            flash('Dose is required.', 'danger')
            return _render_reminder_form(
                user_email=user_email,
                family_members=family_members,
                med_name=med_name,
                dose='',
                time_val=time_val or reminder.get('time') or '08:00',
                notification_type=notification_type,
                selected_family_members=selected_members_raw,
                single_family_member=single_member_raw,
                email_notifications=email_notifications,
                is_edit=True,
                form_action=url_for('edit_reminder', reminder_id=reminder_id),
                reminder_id=reminder_id,
            )
        try:
            datetime.strptime(time_val, "%H:%M")
        except ValueError:
            flash('Time must be in HH:MM format.', 'danger')
            return _render_reminder_form(
                user_email=user_email,
                family_members=family_members,
                med_name=med_name,
                dose=dose,
                time_val=reminder.get('time') or '08:00',
                notification_type=notification_type,
                selected_family_members=selected_members_raw,
                single_family_member=single_member_raw,
                email_notifications=email_notifications,
                is_edit=True,
                form_action=url_for('edit_reminder', reminder_id=reminder_id),
                reminder_id=reminder_id,
            )

        notification_type, selected_family_members, single_family_member, target_error = _resolve_reminder_targets(
            request.form,
            family_members,
        )
        if target_error:
            flash(target_error, 'danger')
            return _render_reminder_form(
                user_email=user_email,
                family_members=family_members,
                med_name=med_name,
                dose=dose,
                time_val=time_val,
                notification_type=(request.form.get('notification_type') or 'self').strip(),
                selected_family_members=selected_members_raw,
                single_family_member=single_member_raw,
                email_notifications=email_notifications,
                is_edit=True,
                form_action=url_for('edit_reminder', reminder_id=reminder_id),
                reminder_id=reminder_id,
            )

        reminder['med_name'] = med_name
        reminder['dose'] = dose
        reminder['time'] = time_val
        reminder['notification_type'] = notification_type
        reminder['selected_family_members'] = selected_family_members
        reminder['single_family_member'] = single_family_member
        reminder['family_member_email'] = single_family_member
        reminder['email_notifications'] = email_notifications
        reminder['updated_at'] = datetime.now().isoformat()

        with open(REMINDERS_FILE, 'w', encoding='utf-8') as f:
            json.dump(reminders, f, indent=2, ensure_ascii=False)

        flash('Reminder updated successfully!', 'success')
        return redirect(url_for('dashboard'))

    return _render_reminder_form(
        user_email=user_email,
        family_members=family_members,
        med_name=(reminder.get('med_name') or '').strip(),
        dose=(reminder.get('dose') or '').strip(),
        time_val=(reminder.get('time') or '08:00').strip(),
        notification_type=(reminder.get('notification_type') or 'self').strip(),
        selected_family_members=[
            normalize_email(x)
            for x in (reminder.get('selected_family_members') or [])
            if normalize_email(x)
        ],
        single_family_member=normalize_email(
            reminder.get('single_family_member') or reminder.get('family_member_email') or ''
        ),
        email_notifications=parse_bool(reminder.get('email_notifications'), False),
        is_edit=True,
        form_action=url_for('edit_reminder', reminder_id=reminder_id),
        reminder_id=reminder_id,
    )


@app.route('/delete_reminder', methods=['POST'])
def delete_reminder():
    current_user, _ = get_session_user_context()
    if not current_user:
        return redirect(url_for('login'))

    email = normalize_email(current_user.get('email'))
    if normalize_role(current_user.get('role'), USER_ROLE_PATIENT) != USER_ROLE_PATIENT:
        flash('Family members cannot delete reminders.', 'danger')
        return redirect(url_for('dashboard'))

    reminder_id = request.form.get('reminder_id')
    if not reminder_id:
        flash('Invalid reminder ID!', 'danger')
        return redirect(url_for('dashboard'))

    reminders = load_reminders()

    reminder_to_delete = None
    for r in reminders:
        if r.get('id') == reminder_id and normalize_email(r.get('user_email')) == email:
            reminder_to_delete = r
            break

    if reminder_to_delete:
        reminders.remove(reminder_to_delete)
        with open(REMINDERS_FILE, 'w', encoding='utf-8') as f:
            json.dump(reminders, f, indent=2, ensure_ascii=False)
        flash('Reminder deleted successfully!', 'success')
    else:
        flash('Reminder not found or unauthorized!', 'danger')

    return redirect(url_for('dashboard'))


@app.route('/api/barcode/<barcode>', methods=['GET'])
def get_barcode_info(barcode):
    """API endpoint to get medication information by barcode"""
    medication = get_medication_by_barcode(barcode)
    if medication:
        return json.dumps(medication), 200, {'Content-Type': 'application/json'}
    else:
        return json.dumps({'error': 'Barcode not found'}), 404, {'Content-Type': 'application/json'}


@app.route('/api/check-reminders', methods=['GET'])
def check_reminders():
    """API endpoint to check for current medication reminders"""
    current_user, _ = get_session_user_context()
    if not current_user:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401

    user_email = normalize_email(current_user.get('email'))

    reminders = load_reminders()
    current_time = datetime.now().strftime("%H:%M")

    # Return all reminders due at this exact minute.
    current_reminders = []
    for reminder in reminders:
        reminder_times = reminder_times_for(reminder)
        if reminder_visible_to_user(reminder, user_email) and current_time in reminder_times:
            current_reminders.append({
                'id': reminder.get('id'),
                'med_name': reminder.get('med_name'),
                'dose': reminder.get('dose'),
                'time': current_time,
                'times': reminder_times,
                'for_user': user_email,
                'notification_type': reminder.get('notification_type') or 'self',
                'dedupe_key': f"{reminder.get('id')}:{current_time}",
            })

    return jsonify({
        'success': True,
        'current_time': current_time,
        'reminders': current_reminders,
    }), 200


def _count_recent_snoozes(reminder_id, actor_email, within_hours=24):
    actor_norm = normalize_email(actor_email)
    now = datetime.now()
    count = 0

    for action in load_reminder_actions():
        if action.get('reminder_id') != reminder_id:
            continue
        if (action.get('action') or '').strip().lower() != 'snooze':
            continue
        if normalize_email(action.get('actor_email')) != actor_norm:
            continue

        occurred_raw = (action.get('occurred_at') or '').strip()
        occurred_dt = _parse_iso_or_none(occurred_raw)
        if occurred_dt is None:
            # Legacy rows without timestamp parsing still count.
            count += 1
            continue

        local_now = now
        if occurred_dt.tzinfo:
            local_now = datetime.now(occurred_dt.tzinfo)
        hours = (local_now - occurred_dt).total_seconds() / 3600.0
        if hours <= within_hours:
            count += 1

    return count


@app.route('/api/reminders/<reminder_id>/action', methods=['POST'])
def record_reminder_action_web(reminder_id):
    current_user, _ = get_session_user_context()
    if not current_user:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401

    payload = request.get_json(silent=True) or {}
    action = (payload.get('action') or '').strip().lower()
    if action not in {'taken', 'snooze', 'dismiss', 'no_response'}:
        return jsonify({'success': False, 'error': 'Invalid action.'}), 400

    actor_email = normalize_email(current_user.get('email'))
    reminders = load_reminders()
    reminder = next((r for r in reminders if r.get('id') == reminder_id), None)
    if not reminder:
        return jsonify({'success': False, 'error': 'Reminder not found.'}), 404

    if not reminder_visible_to_user(reminder, actor_email):
        return jsonify({'success': False, 'error': 'Not authorized for this reminder.'}), 403

    metadata = payload.get('metadata')
    if not isinstance(metadata, dict):
        metadata = {}
    metadata.setdefault('source', 'web_dashboard')

    occurred_at_raw = (payload.get('occurred_at') or '').strip()
    occurred_at = occurred_at_raw if _parse_iso_or_none(occurred_at_raw) else datetime.now().isoformat()

    event = {
        'id': str(uuid.uuid4()),
        'reminder_id': reminder_id,
        'action': action,
        'actor_email': actor_email,
        'occurred_at': occurred_at,
        'metadata': metadata,
    }
    append_reminder_action(event)
    action_alert = _send_reminder_action_alert(
        reminder,
        action=action,
        actor_email=actor_email,
        metadata=metadata,
    )

    escalation = None
    if action == 'dismiss':
        escalation = _send_reminder_escalation(
            reminder=reminder,
            reason='dismissed',
            actor_email=actor_email,
            snooze_count=0,
            delay_minutes=0,
        )
    elif action == 'no_response':
        escalation = _send_reminder_escalation(
            reminder=reminder,
            reason='no_response',
            actor_email=actor_email,
            snooze_count=0,
            delay_minutes=int(metadata.get('delay_minutes') or ALERT_TIMING.get('CRITICAL_ALERT_DELAY', 300) // 60),
        )
    elif action == 'snooze':
        snooze_count = _count_recent_snoozes(reminder_id, actor_email, within_hours=24)
        metadata['snooze_count'] = snooze_count
        max_snooze = int(ALERT_TIMING.get('MAX_SNOOZE_COUNT', 3))
        # Send one escalation when crossing threshold.
        if snooze_count == max_snooze + 1:
            escalation = _send_reminder_escalation(
                reminder=reminder,
                reason='snooze_threshold',
                actor_email=actor_email,
                snooze_count=snooze_count,
                delay_minutes=0,
            )

    return jsonify({
        'success': True,
        'event': event,
        'action_alert': action_alert,
        'escalation': escalation,
    }), 200


@app.route('/test-notification')
def test_notification():
    """Test page for notification system"""
    if 'user_email' not in session:
        return redirect(url_for('login'))
    return render_template('test-notification.html')


@app.route('/api/family-members', methods=['GET'])
def get_family_members_api():
    """API endpoint to get family members for current user - same logic as family route"""
    if 'user_email' not in session:
        return json.dumps({'error': 'Not authenticated'}), 401, {'Content-Type': 'application/json'}

    try:
        # Use the same logic as the family route
        email = session.get('user_email')
        data = get_users_data()
        current = next((u for u in data.get('users', []) if u.get('email') == email), None)

        if not current:
            return json.dumps({'error': 'User not found'}), 404, {'Content-Type': 'application/json'}

        family_id = current.get('family_id')
        if not family_id:
            return json.dumps({
                'family_members': [],
                'family_id': None,
                'total_members': 0,
                'message': 'No family_id assigned to user'
            }), 200, {'Content-Type': 'application/json'}

        # Use the same function as family route
        family_data = get_family_data()
        family_obj = next((f for f in family_data.get('families', []) if f.get('family_id') == family_id), None)

        if not family_obj:
            return json.dumps({
                'family_members': [],
                'family_id': family_id,
                'total_members': 0,
                'message': f'Family not found with ID: {family_id}'
            }), 200, {'Content-Type': 'application/json'}

        # Get members excluding current user - same as family route
        members = [m for m in family_obj.get('members', []) if m.get('email') != email]

        # Extract just the email addresses for the test system
        family_members_emails = [member.get('email') for member in members if member.get('email')]

        return json.dumps({
            'family_members': family_members_emails,
            'family_id': family_id,
            'total_members': len(family_members_emails)
        }), 200, {'Content-Type': 'application/json'}

    except Exception as e:
        print(f"Error getting family members: {e}")
        import traceback
        traceback.print_exc()
        return json.dumps({
            'error': 'Internal server error',
            'details': str(e)
        }), 500, {'Content-Type': 'application/json'}


@app.route('/api/test-email', methods=['POST'])
def test_email_api():
    """API endpoint to send test emails"""
    if 'user_email' not in session:
        return json.dumps({'error': 'Not authenticated'}), 401, {'Content-Type': 'application/json'}

    try:
        data = request.get_json()
        recipients = data.get('recipients', [])
        test_type = data.get('test_type', 'manual_test')
        template_type = data.get('template_type', 'normal')

        if not recipients:
            return json.dumps({'error': 'No recipients specified'}), 400, {'Content-Type': 'application/json'}

        user_email = session['user_email']

        # Create test reminder data based on template type
        test_reminder = {
            'med_name': 'Test Medication (Aspirin)',
            'dose': '1 pill (100mg)',
            'time': datetime.now().strftime('%H:%M'),
            'user_email': user_email,
            'for_user': user_email
        }

        # Get template-specific subject
        template_subjects = {
            'normal': '💊 Test: Medication Reminder',
            'warning_snooze': '⚠️ Test: Multiple Snoozes Warning',
            'warning_rejected': '⚠️ Test: Medication Rejected Warning',
            'warning_dismissed': '⚠️ Test: Reminder Dismissed Warning',
            'critical_no_response': '🚨 Test: Critical No Response Alert',
            'critical_emergency': '🚨 Test: Emergency Alert',
            'followup_missed': '📋 Test: Missed Dose Follow-up',
            'success_taken': '✅ Test: Medication Taken Confirmation'
        }

        subject = template_subjects.get(template_type, '🧪 Test Email - MedReminder')

        # Send test emails to each recipient
        sent_count = 0
        failed_recipients = []

        for recipient in recipients:
            try:
                print(f"📧 Preparing test email for {recipient} with template: {template_type}")

                # Generate test response token (only for interactive templates)
                response_token = None
                if template_type not in ['critical_no_response', 'critical_emergency', 'success_taken']:
                    response_token = str(uuid.uuid4())

                    # Create test response tracking
                    test_response = {
                        'token': response_token,
                        'reminder_id': 'test_' + str(uuid.uuid4()),
                        'recipient_email': recipient,
                        'reminder': test_reminder,
                        'type': 'test',
                        'created_at': datetime.now().isoformat(),
                        'responded': False,
                        'test_type': test_type,
                        'template_type': template_type
                    }

                    save_email_response(test_response)

                # Get template based on type
                template_kwargs = {
                    'family_members': recipients,
                    'snooze_count': 4  # For testing multiple snooze warning
                }

                print(f"🎨 Generating {template_type} template...")
                html_content = get_template_by_type(template_type, test_reminder, response_token, **template_kwargs)

                print(f"📤 Sending test email to {recipient}...")
                # Send test email
                send_email_async(recipient, subject, html_content, response_token)
                sent_count += 1
                print(f"✅ Test email queued for {recipient}")

            except Exception as e:
                print(f"❌ Failed to send test email to {recipient}: {e}")
                failed_recipients.append(f"{recipient}: {str(e)}")

        if sent_count > 0:
            response_data = {
                'success': True,
                'message': f'Test emails sent to {sent_count} recipient(s)',
                'sent_count': sent_count,
                'template_type': template_type
            }
            if failed_recipients:
                response_data['partial_failure'] = True
                response_data['failed_recipients'] = failed_recipients

            return json.dumps(response_data), 200, {'Content-Type': 'application/json'}
        else:
            error_details = f"Failed to send any test emails. Errors: {'; '.join(failed_recipients)}" if failed_recipients else "Failed to send any test emails"
            return json.dumps({
                'error': error_details,
                'template_type': template_type,
                'failed_recipients': failed_recipients
            }), 500, {'Content-Type': 'application/json'}

    except Exception as e:
        print(f"Error sending test emails: {e}")
        return json.dumps({'error': 'Internal server error'}), 500, {'Content-Type': 'application/json'}


@app.route('/api/email-status', methods=['GET'])
def check_email_status():
    """API endpoint to check email configuration status"""
    try:
        # Check if using OAuth or traditional SMTP
        if EMAIL_CONFIG.get('USE_OAUTH'):
            # Check OAuth configuration
            configured = (
                EMAIL_CONFIG.get('EMAIL_ADDRESS') and
                EMAIL_CONFIG.get('EMAIL_ADDRESS') != 'REPLACE_WITH_EMAIL_ADDRESS' and
                EMAIL_CONFIG.get('CLIENT_ID') and
                EMAIL_CONFIG.get('CLIENT_ID') != 'REPLACE_WITH_CLIENT_ID' and
                EMAIL_CONFIG.get('CLIENT_SECRET') and
                EMAIL_CONFIG.get('CLIENT_SECRET') != 'REPLACE_WITH_CLIENT_SECRET' and
                EMAIL_CONFIG.get('REFRESH_TOKEN') and
                EMAIL_CONFIG.get('REFRESH_TOKEN') != 'REPLACE_WITH_REFRESH_TOKEN'
            )
            provider = 'Gmail OAuth 2.0'
            smtp_server = 'OAuth 2.0 (Secure)'
        else:
            # Check traditional SMTP configuration
            configured = (
                EMAIL_CONFIG.get('EMAIL_ADDRESS') and
                EMAIL_CONFIG.get('EMAIL_ADDRESS') not in [
                    'your-email@gmail.com',
                    'your-email@outlook.com',
                    'REPLACE_WITH_EMAIL_ADDRESS',
                    'REPLACE_WITH_OUTLOOK_EMAIL',
                    'REPLACE_WITH_YAHOO_EMAIL',
                    'REPLACE_WITH_SMTP_EMAIL'
                ] and
                EMAIL_CONFIG.get('EMAIL_PASSWORD') and
                EMAIL_CONFIG.get('EMAIL_PASSWORD') not in [
                    'your-app-password',
                    'your-password',
                    'REPLACE_WITH_APP_PASSWORD',
                    'REPLACE_WITH_OUTLOOK_PASSWORD',
                    'REPLACE_WITH_YAHOO_APP_PASSWORD',
                    'REPLACE_WITH_SMTP_PASSWORD'
                ]
            )

            # Determine provider
            provider = 'Unknown'
            if EMAIL_CONFIG.get('SMTP_SERVER'):
                if 'gmail' in EMAIL_CONFIG['SMTP_SERVER']:
                    provider = 'Gmail'
                elif 'outlook' in EMAIL_CONFIG['SMTP_SERVER']:
                    provider = 'Outlook'
                elif 'yahoo' in EMAIL_CONFIG['SMTP_SERVER']:
                    provider = 'Yahoo'
                else:
                    provider = 'Custom SMTP'
            smtp_server = EMAIL_CONFIG.get('SMTP_SERVER', 'Not set')

        return json.dumps({
            'configured': configured,
            'provider': provider,
            'smtp_server': smtp_server,
            'email_address': EMAIL_CONFIG.get('EMAIL_ADDRESS', 'Not set'),
            'oauth_enabled': EMAIL_CONFIG.get('USE_OAUTH', False)
        }), 200, {'Content-Type': 'application/json'}

    except Exception as e:
        print(f"Error checking email status: {e}")
        return json.dumps({
            'configured': False,
            'error': 'Failed to check email configuration'
        }), 500, {'Content-Type': 'application/json'}


@app.route('/api/test-gmail-oauth', methods=['POST'])
def test_gmail_oauth():
    """Test Gmail OAuth connection"""
    if 'user_email' not in session:
        return json.dumps({'error': 'Not authenticated'}), 401, {'Content-Type': 'application/json'}

    try:
        if not EMAIL_CONFIG.get('USE_OAUTH'):
            return json.dumps({'error': 'OAuth not enabled'}), 400, {'Content-Type': 'application/json'}

        # Test Gmail OAuth service
        gmail_service = GmailOAuthService(EMAIL_CONFIG)
        access_token = gmail_service.get_access_token()

        if access_token:
            return json.dumps({
                'success': True,
                'message': 'Gmail OAuth connection successful!',
                'email': EMAIL_CONFIG.get('EMAIL_ADDRESS')
            }), 200, {'Content-Type': 'application/json'}
        else:
            return json.dumps({
                'error': 'Failed to get access token',
                'message': 'Check your OAuth credentials'
            }), 400, {'Content-Type': 'application/json'}

    except Exception as e:
        print(f"Error testing Gmail OAuth: {e}")
        return json.dumps({
            'error': 'Gmail OAuth test failed',
            'message': str(e)
        }), 500, {'Content-Type': 'application/json'}


@app.route('/email-response/<token>/<action>')
def handle_email_response(token, action):
    """Handle email response actions (accept, snooze, reject)"""
    try:
        # Load existing responses to find the reminder
        responses = load_email_responses()

        # Find the response token
        reminder_data = None
        for response in responses['responses']:
            if response.get('token') == token:
                reminder_data = response
                break

        if not reminder_data:
            return render_template('email_response.html',
                                 status='error',
                                 message='Invalid or expired response token.')

        # Check if already responded
        if reminder_data.get('responded'):
            return render_template('email_response.html',
                                 status='info',
                                 message='You have already responded to this reminder.')

        # Process the action
        response_messages = {
            'accept': 'Medication marked as taken.',
            'snooze': 'Reminder snoozed for 5 minutes.',
            'reject': 'Reminder skipped. Please ensure you take your medication when appropriate.'
        }

        # Update the response
        reminder_data['responded'] = True
        reminder_data['action'] = action
        reminder_data['response_time'] = datetime.now().isoformat()

        # Save updated responses
        with open(EMAIL_RESPONSES_FILE, 'w', encoding='utf-8') as f:
            json.dump(responses, f, indent=2, ensure_ascii=False)

        # Handle snooze logic
        if action == 'snooze':
            snooze_count = reminder_data.get('snooze_count', 0) + 1
            reminder_data['snooze_count'] = snooze_count

            # If snoozed more than max allowed times, send warning
            if snooze_count > ALERT_TIMING['MAX_SNOOZE_COUNT']:
                send_warning_email(reminder_data, 'multiple_snooze', snooze_count)
            else:
                # Schedule another reminder
                schedule_snooze_reminder(reminder_data)

        # Handle reject logic
        elif action == 'reject':
            send_warning_email(reminder_data, 'dismissed')

        return render_template('email_response.html',
                             status='success',
                             message=response_messages.get(action, 'Response recorded.'),
                             action=action,
                             reminder=reminder_data)

    except Exception as e:
        print(f"Error handling email response: {e}")
        return render_template('email_response.html',
                             status='error',
                             message='An error occurred while processing your response.')


def send_warning_email(reminder_data, warning_type, snooze_count=0):
    """Send warning email for multiple snoozes or dismissals"""
    try:
        response_token = str(uuid.uuid4())

        # Create new response tracking
        warning_response = {
            'token': response_token,
            'reminder_id': reminder_data.get('reminder_id'),
            'type': 'warning',
            'warning_type': warning_type,
            'snooze_count': snooze_count,
            'created_at': datetime.now().isoformat(),
            'responded': False
        }

        save_email_response(warning_response)

        # Get warning email template
        html_content = get_warning_template(
            reminder_data.get('reminder', {}),
            response_token,
            warning_type,
            snooze_count
        )

        subject = f"⚠️ Medication Warning - {reminder_data.get('reminder', {}).get('med_name', 'Medication')}"

        # Send to the original recipient
        recipient_email = reminder_data.get('recipient_email')
        if recipient_email:
            send_email_async(recipient_email, subject, html_content, response_token)

    except Exception as e:
        print(f"Error sending warning email: {e}")


def schedule_snooze_reminder(reminder_data):
    """Schedule a reminder to be sent again in 5 minutes"""
    # This would typically use a task queue like Celery
    # For now, we'll use a simple threading approach
    def send_snooze_reminder():
        import time
        time.sleep(ALERT_TIMING['SNOOZE_DURATION'])  # Wait for configured snooze duration

        # Check if user has responded in the meantime
        responses = load_email_responses()
        current_reminder = None
        for response in responses['responses']:
            if response.get('token') == reminder_data.get('token'):
                current_reminder = response
                break

        if current_reminder and not current_reminder.get('final_response'):
            # Send another reminder
            send_medication_reminder_email(
                current_reminder.get('recipient_email'),
                current_reminder.get('reminder', {}),
                current_reminder.get('reminder_id')
            )

    # Run in background thread
    snooze_thread = threading.Thread(target=send_snooze_reminder)
    snooze_thread.daemon = True
    snooze_thread.start()


def send_medication_reminder_email(recipient_email, reminder_data, reminder_id):
    """Send medication reminder email to recipient"""
    try:
        # Generate unique response token
        response_token = str(uuid.uuid4())

        # Create response tracking
        email_response = {
            'token': response_token,
            'reminder_id': reminder_id,
            'recipient_email': recipient_email,
            'reminder': reminder_data,
            'type': 'normal',
            'created_at': datetime.now().isoformat(),
            'responded': False,
            'snooze_count': 0
        }

        save_email_response(email_response)

        # Get email template
        html_content = get_normal_template(reminder_data, response_token)
        subject = f"💊 Medication Reminder: {reminder_data.get('med_name', 'Medication')}"

        # Send email
        send_email_async(recipient_email, subject, html_content, response_token)

        # Schedule critical alert if no response in 5 minutes
        schedule_critical_alert(email_response)

        print(f"📧 Medication reminder email sent to {recipient_email}")

    except Exception as e:
        print(f"Error sending medication reminder email: {e}")


def schedule_critical_alert(email_response):
    """Schedule critical alert if no response within 5 minutes"""
    def send_critical_alert():
        import time
        time.sleep(ALERT_TIMING['CRITICAL_ALERT_DELAY'])  # Wait for configured critical alert delay

        # Check if user has responded
        responses = load_email_responses()
        current_response = None
        for response in responses['responses']:
            if response.get('token') == email_response.get('token'):
                current_response = response
                break

        if current_response and not current_response.get('responded'):
            # Send critical alert to all family members
            reminder_data = current_response.get('reminder', {})
            family_members = reminder_data.get('selected_family_members', [])

            if family_members:
                html_content = get_critical_template(reminder_data, family_members)
                subject = f"🚨 URGENT: Medication Alert - {reminder_data.get('med_name', 'Medication')}"

                # Send to all family members
                for family_email in family_members:
                    send_email_async(family_email, subject, html_content)

                # Also send to the original user
                user_email = reminder_data.get('user_email')
                if user_email and user_email not in family_members:
                    send_email_async(user_email, subject, html_content)

                print(f"🚨 Critical alert sent for medication: {reminder_data.get('med_name')}")

    # Run in background thread
    alert_thread = threading.Thread(target=send_critical_alert)
    alert_thread.daemon = True
    alert_thread.start()


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=3006)
