# Web App Test Scenarios and Test Cases (Flask + Templates)

## 1) Scope
This document covers full manual QA for the web app:
- Auth/session and role routing
- Patient dashboard and reminder management
- Family setup, invite code, QR join
- Family hub permissions and controls
- Family monitoring dashboard (map/stats/events/alerts)
- Web reminder queue modal and action APIs
- API endpoint compatibility used by web pages
- Failure handling and local-network usage

## 2) Test Environment Matrix
| Env ID | Browser | Build/Mode | Network |
| --- | --- | --- | --- |
| WEB-ENV-01 | Chrome latest | Local dev | Online |
| WEB-ENV-02 | Edge latest | Local dev | Online |
| WEB-ENV-03 | Firefox latest | Local dev | Online |
| WEB-ENV-04 | Chrome mobile view | Local dev | Online |
| WEB-ENV-05 | Chrome latest | Local dev | Offline toggle |
| WEB-ENV-06 | LAN access from phone browser | Local dev | Same Wi-Fi |

## 3) Test Accounts
Use `accounts.md` users:
- `patient.owner@gmail.com / patient123`
- `family.guardian@gmail.com / family123`
- `patient.parent@gmail.com / patient123`
- `patient.solo@gmail.com / patient123`
- `family.solo@gmail.com / family123`

## 4) Scenario Catalog
| Scenario ID | Scenario |
| --- | --- |
| WEB-S01 | Landing, login, signup |
| WEB-S02 | Session and logout |
| WEB-S03 | Role-based routing and UI |
| WEB-S04 | Family setup create/join |
| WEB-S05 | Invite code and QR scan join |
| WEB-S06 | Family hub management (title/members/permissions) |
| WEB-S07 | Patient dashboard reminder list |
| WEB-S08 | Add reminder flow and validation |
| WEB-S09 | Edit reminder flow |
| WEB-S10 | Delete reminder flow |
| WEB-S11 | In-page notification queue behavior |
| WEB-S12 | Reminder actions API from web modal |
| WEB-S13 | Family dashboard monitoring |
| WEB-S14 | Alert center and mark-as-read |
| WEB-S15 | Error handling and resilience |
| WEB-S16 | Security and role enforcement |
| WEB-S17 | Cross-browser and responsive |
| WEB-S18 | Multi-user and concurrency |

## 5) Detailed Test Cases

### WEB-S01: Login and Signup
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-001 | None | Open `/` | Landing page renders correctly |
| WEB-TC-002 | None | Open `/login` | Login form renders |
| WEB-TC-003 | None | Login valid patient | Redirect to `/dashboard` patient view |
| WEB-TC-004 | None | Login valid family | Redirect to `/dashboard` family view |
| WEB-TC-005 | None | Login invalid credentials | Error flash shown |
| WEB-TC-006 | None | Signup patient account | Account created and routed to family setup |
| WEB-TC-007 | None | Signup family account | Account created and routed to family setup (join flow) |
| WEB-TC-008 | None | Signup with non-Gmail format | Validation blocks submission |

### WEB-S02: Session and Logout
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-009 | Logged in | Refresh protected pages | Session valid |
| WEB-TC-010 | Logged in | Click logout | Session cleared and redirect login |
| WEB-TC-011 | Logged out | Open `/dashboard` directly | Redirect to login |

### WEB-S03: Role-based UI
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-012 | Patient login | Inspect nav links | Add Reminder visible |
| WEB-TC-013 | Family login | Inspect nav links | Add Reminder hidden |
| WEB-TC-014 | Family login | Open `/add_reminder` | Blocked and redirected |

### WEB-S04: Family Setup (Create/Join)
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-015 | New patient without family | Create family with title | Family created; ID shown |
| WEB-TC-016 | New family role user | Open family setup | Create option hidden, join option shown |
| WEB-TC-017 | User not in family | Join using valid invite code | Join success |
| WEB-TC-018 | User not in family | Join with invalid code | Error flash shown |
| WEB-TC-019 | User already in family | Try join again | Blocked with warning |

### WEB-S05: QR Join
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-020 | User on family setup join form | Click "Scan QR Invite" | Camera scanner opens |
| WEB-TC-021 | Scanner active | Scan valid payload | Invite input auto-filled and form auto-submits |
| WEB-TC-022 | Scanner active | Stop scanner | Scanner stops cleanly |
| WEB-TC-023 | Scanner not available permission denied | Try scan | Graceful fallback to manual invite input |

### WEB-S06: Family Hub Management
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-024 | Patient admin in family | Open `/family` | Family identity, invite, members shown |
| WEB-TC-025 | Patient admin | Update family title | Title updates successfully |
| WEB-TC-026 | Patient admin | Update member permissions | Permission values persisted |
| WEB-TC-027 | Patient admin | Remove member | Member removed from family and user link cleared |
| WEB-TC-028 | Family role (non-admin) | Try admin actions | Blocked with proper message |
| WEB-TC-029 | Any member | Leave family | Family link removed, rerouted to setup |

### WEB-S07: Patient Dashboard
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-030 | Patient login with reminders | Open dashboard | Reminder cards shown |
| WEB-TC-031 | Patient login no reminders | Open dashboard | Empty state shown |
| WEB-TC-032 | Patient login | Stats cards values consistent with reminder list |

### WEB-S08: Add Reminder
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-033 | Patient login | Add valid reminder | Reminder saved and appears in dashboard |
| WEB-TC-034 | Patient login | Submit empty medication | Validation error |
| WEB-TC-035 | Patient login | Submit empty dose | Validation error |
| WEB-TC-036 | Patient login | Invalid time format | Validation error |
| WEB-TC-037 | Patient login with family | family_single without selecting member | Validation error |
| WEB-TC-038 | Patient login with family | family_multiple with selections | Correct members saved |
| WEB-TC-039 | Patient login with barcode scanner | Scan known barcode | Form auto-filled |

### WEB-S09: Edit Reminder
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-040 | Patient with existing reminder | Click Edit from dashboard | Edit page opens with prefilled data |
| WEB-TC-041 | Edit page open | Change time and save | Redirect dashboard; values updated |
| WEB-TC-042 | Edit page open | Submit invalid fields | Error shown; no data corruption |
| WEB-TC-043 | Family role user | Open `/edit_reminder/<id>` | Blocked and redirected |

### WEB-S10: Delete Reminder
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-044 | Patient reminder exists | Delete reminder | Removed from dashboard and storage |
| WEB-TC-045 | Delete invalid/foreign reminder id | Submit delete | "not found/unauthorized" feedback |

### WEB-S11: Reminder Queue Modal (Critical)
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-046 | 2 reminders same minute | Wait due minute | Modal queue contains both reminders |
| WEB-TC-047 | 5 reminders same minute | Wait due minute | None dropped; processed sequentially |
| WEB-TC-048 | Queue active | Take first item | Next item shown automatically |
| WEB-TC-049 | Queue active | Snooze first item | Item leaves queue then returns after 5 min |
| WEB-TC-050 | Queue active | Dismiss first item | Queue continues to next |
| WEB-TC-051 | Queue active untouched | Wait no-response window | no_response action recorded |

### WEB-S12: Reminder Action API
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-052 | Logged-in patient | POST `/api/reminders/<id>/action` taken | 200 success and event returned |
| WEB-TC-053 | Logged-in patient | POST action snooze repeatedly | snooze events recorded |
| WEB-TC-054 | Exceed snooze threshold | POST snooze until threshold+1 | Escalation object returned |
| WEB-TC-055 | Logged-in family | POST action | 403 blocked |
| WEB-TC-056 | Not logged in | POST action | 401 blocked |

### WEB-S13: Family Monitoring Dashboard
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-057 | Family login with linked patients | Open dashboard | Patient selector and cards visible |
| WEB-TC-058 | Family login | Switch selected patient | Data updates to selected patient |
| WEB-TC-059 | Permissions allow location | Open dashboard | Map renders with path/marker |
| WEB-TC-060 | Permissions deny location | Open dashboard | Map hidden; lock message shown |
| WEB-TC-061 | Permissions deny events | Open dashboard | Event list hidden; lock message shown |

### WEB-S14: Alerts
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-062 | Family with unread alerts | Open dashboard alerts section | Alerts visible |
| WEB-TC-063 | Click mark-as-read | Submit form | Alert removed from unread list |
| WEB-TC-064 | Alerts disabled by permission | Open dashboard | Empty/masked alerts section |

### WEB-S15: Error Handling
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-065 | Break backend dependency (simulate) | Load dashboard/action | User sees graceful feedback; page does not hard-crash |
| WEB-TC-066 | Invalid query params | Open dashboard with bad params | Safe fallback to defaults |
| WEB-TC-067 | Missing family object edge | Open family route | Redirect to setup with warning |

### WEB-S16: Security and Access Enforcement
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-068 | Family role | Call patient-only routes (`/add_reminder`, delete, edit) | Denied |
| WEB-TC-069 | Non-admin member | Update family title/permissions via POST | Denied |
| WEB-TC-070 | Invalid invite code | Join family endpoint | Denied with clear message |
| WEB-TC-071 | Session hijack attempt (stale cookie) | Access protected route | Not authorized/redirect login |

### WEB-S17: Browser/Responsive
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-072 | Chrome, Edge, Firefox | Run login->dashboard->family flows | No major visual or JS break |
| WEB-TC-073 | Mobile viewport | Open dashboard/family/add pages | Layout remains usable |
| WEB-TC-074 | Small viewport + queue modal | Trigger reminder | Modal controls remain accessible |

### WEB-S18: Multi-user Concurrency
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| WEB-TC-075 | Patient on browser A, family on browser B | Patient edits reminder | Family view updates after refresh/poll cycle |
| WEB-TC-076 | Two patient sessions same account | A edits, B deletes same reminder | No server crash; deterministic result |
| WEB-TC-077 | Family member removed while active session | Continue actions | Access reduced on next request consistently |

## 6) Exit Criteria
- 100% pass for P0/P1:
  - WEB-TC-046..051, 052..056, 057..061, 068..071, 075..077
- No dropped reminders in same-minute queue tests.
- Role-based access checks confirmed on both UI and backend routes.

