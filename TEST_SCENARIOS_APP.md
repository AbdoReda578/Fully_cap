# Mobile App Test Scenarios and Test Cases (Flutter)

## 1) Scope
This document covers end-to-end manual QA for the Flutter mobile app:
- Patient and Family roles
- Auth/session persistence
- Reminder CRUD + reminder action flow
- Offline-first behavior
- Local notifications and due queue behavior
- Family linking and monitoring
- Settings/profile/theme/developer utilities
- Security and error handling

## 2) Test Environment Matrix
| Env ID | Device | OS | Build | Network |
| --- | --- | --- | --- | --- |
| APP-ENV-01 | Android phone | Android 11+ | Debug | Online |
| APP-ENV-02 | Android phone | Android 11+ | Debug | Offline |
| APP-ENV-03 | Android phone | Android 11+ | Release | Online |
| APP-ENV-04 | Android phone | Android 11+ | Release | Offline |
| APP-ENV-05 | iPhone | iOS 15+ | Debug | Online |
| APP-ENV-06 | iPhone | iOS 15+ | Release | Online |
| APP-ENV-07 | 2 devices same account | Mixed | Debug | Mixed |
| APP-ENV-08 | 2 devices same family | Mixed | Debug | Mixed |

## 3) Test Accounts
Use `accounts.md` seed users:
- Patient admin: `patient.owner@gmail.com / patient123`
- Family member: `family.guardian@gmail.com / family123`
- Secondary patient: `patient.parent@gmail.com / patient123`
- Patient admin B: `patient.solo@gmail.com / patient123`
- Family member B: `family.solo@gmail.com / family123`

## 4) Scenario Catalog
| Scenario ID | Scenario |
| --- | --- |
| APP-S01 | App launch, splash, startup stability |
| APP-S02 | Login/signup/logout + session restore |
| APP-S03 | Role-based navigation (patient vs family) |
| APP-S04 | Reminder create/edit/delete validations |
| APP-S05 | Notification recipient modes (self/single/multi/all) |
| APP-S06 | Due reminder queue (same-minute multiple reminders) |
| APP-S07 | Reminder actions (Taken/Snooze/Dismiss/No-response) |
| APP-S08 | Offline-first reminder sync and pending queue |
| APP-S09 | Offline action queue and later replay |
| APP-S10 | Local notifications in background/terminated/offline |
| APP-S11 | Reboot behavior and schedule restore |
| APP-S12 | Family setup/linking (invite code + QR) |
| APP-S13 | Family dashboard, patient list, map/history/alerts |
| APP-S14 | Permissions masking (location/events/alerts/geofence) |
| APP-S15 | Settings persistence (sound/vibration/theme/thresholds) |
| APP-S16 | Profile system, titles, easter eggs, badges |
| APP-S17 | Developer tools/config gating and password |
| APP-S18 | Security and failure handling |
| APP-S19 | Multi-device concurrency |
| APP-S20 | Non-functional smoke (performance/usability) |

## 5) Detailed Test Cases

### APP-S01: Launch and Startup
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-001 | Fresh install | Open app | Splash loads once; no crash |
| APP-TC-002 | Logged in user | Kill app, reopen | Session auto-restored |
| APP-TC-003 | Corrupted/empty local stores | Launch app | App handles safely; no white-screen/crash |

### APP-S02: Auth and Session
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-004 | None | Login with valid patient account | Login success, patient home shown |
| APP-TC-005 | None | Login with valid family account | Login success, family home shown |
| APP-TC-006 | None | Login invalid password | Error shown, no login |
| APP-TC-007 | Logged in | Force close and reopen | Still logged in |
| APP-TC-008 | Logged in | Logout | Token/session cleared, back to login |

### APP-S03: Role Navigation
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-009 | Patient login | Open tabs/menu | Patient-only features visible |
| APP-TC-010 | Family login | Open tabs/menu | Add Reminder hidden/blocked |
| APP-TC-011 | Family login | Try deep-link/open patient-only route | Access denied gracefully |

### APP-S04: Reminder CRUD
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-012 | Patient + family exists | Create reminder valid data | Reminder appears in list and local store |
| APP-TC-013 | Patient | Create with empty med name | Validation error |
| APP-TC-014 | Patient | Create with empty dose | Validation error |
| APP-TC-015 | Patient | Create with invalid time | Validation error |
| APP-TC-016 | Existing reminder | Edit reminder time/dose | Changes saved and schedule rebuilt |
| APP-TC-017 | Existing reminder | Delete reminder | Removed from list and schedule canceled |

### APP-S05: Notification Recipients
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-018 | Patient with family members | Set type self | No family recipients saved |
| APP-TC-019 | Patient with family members | Set type family_single + pick one | Exactly one recipient saved |
| APP-TC-020 | Patient with family members | Set type family_multiple + pick many | Selected recipients saved |
| APP-TC-021 | Patient with family members | Set type family_all | All current family members saved |
| APP-TC-022 | Patient with family members | family_single without selecting member | Validation error |

### APP-S06: Due Queue (Critical)
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-023 | Create 2 reminders same minute | Wait due time | Both reminders are shown (none dropped) |
| APP-TC-024 | Create 5 reminders same minute | Wait due time | Queue/order handles all 5 |
| APP-TC-025 | Multiple due + app open | Take first then continue | Next due reminder shown automatically |
| APP-TC-026 | Multiple due + app open | Dismiss first | Queue continues to remaining reminders |
| APP-TC-027 | Multiple due + app open | Snooze first | Snoozed one reappears later; queue continues now |

### APP-S07: Reminder Actions
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-028 | Due reminder | Tap Taken | Action stored locally immediately |
| APP-TC-029 | Due reminder | Tap Snooze 5 min | One-shot local schedule added + local state updated |
| APP-TC-030 | Due reminder | Tap Dismiss | Action stored locally; escalation logic evaluated |
| APP-TC-031 | Due reminder untouched | Wait no-response threshold | no_response action recorded and escalation triggered |
| APP-TC-032 | Repeated snooze | Exceed snooze threshold | snooze-threshold escalation triggered |

### APP-S08: Offline-first Reminder Sync
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-033 | Patient online | Login/restore session | Family/reminders fetched and cached locally |
| APP-TC-034 | Patient offline | Create reminder | Created locally + pending sync marked |
| APP-TC-035 | Patient offline | Edit reminder | Updated locally + pending sync marked |
| APP-TC-036 | Patient offline | Delete reminder | Deleted locally + pending sync marked |
| APP-TC-037 | Back online | Resume app or refresh | Pending reminder mutations are synced |

### APP-S09: Offline Action Queue
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-038 | Offline + due reminder | Tap Taken | Action stored in offline queue |
| APP-TC-039 | Offline + due reminder | Tap Snooze | Action queued + snooze schedule created |
| APP-TC-040 | Offline + due reminder | Tap Dismiss | Action queued |
| APP-TC-041 | Return online | Trigger sync | Queued actions sent in order; no duplicates |

### APP-S10: Local Notifications
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-042 | Notification permission granted | Put app in background | Notification fires on time |
| APP-TC-043 | Notification permission granted | Kill app (terminated) | Notification fires on time |
| APP-TC-044 | Device offline | Wait due time | Notification still fires |
| APP-TC-045 | Tap notification | Open action UI | Deep-link opens reminder action flow |

### APP-S11: Reboot Persistence
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-046 | Scheduled reminders exist (Android) | Reboot device | Notifications restored and still fire |
| APP-TC-047 | Scheduled reminders exist (iOS) | Reboot device | Notifications still present/fire |

### APP-S12: Family Linking
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-048 | Patient without family | Create family with title | Family created; invite code available |
| APP-TC-049 | Family user not linked | Join using invite code | Linked successfully |
| APP-TC-050 | Family user not linked | Join via scanned QR payload | Linked successfully |
| APP-TC-051 | User already in family | Try joining another family | Blocked with clear error |

### APP-S13: Family Dashboard
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-052 | Family login + linked patients | Open family dashboard | Patient cards/status render |
| APP-TC-053 | Family login | Open selected patient details | Map/stats/history load |
| APP-TC-054 | Family login + unread alerts | Open alerts | Alerts list shown and can mark read |

### APP-S14: Permission Masking
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-055 | Admin disables view_location | Family opens patient | Map hidden/masked |
| APP-TC-056 | Admin disables view_events | Family opens history | Events hidden/masked |
| APP-TC-057 | Admin disables receive_alerts | Family opens alerts | Alerts hidden/empty |

### APP-S15: Settings Persistence
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-058 | Logged in user | Change sound/vibration/theme | Saved immediately |
| APP-TC-059 | Settings changed | Restart app | Values preserved |
| APP-TC-060 | Set thresholds | Trigger action flows | Escalation uses configured values |

### APP-S16: Profile and Titles
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-061 | Profile screen available | Update display/profile data | Saved and restored |
| APP-TC-062 | Meet title unlock condition | Trigger condition | Unlock animation appears + title added |
| APP-TC-063 | 5 reminders same minute secret condition | Create and trigger | Secret title unlocked correctly |
| APP-TC-064 | Backend config secret input `_xotk` | Enter in config screen | Developer Aura title unlocks |

### APP-S17: Developer Tools and Hidden Config
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-065 | Release build | Open settings/tabs | Developer tools hidden |
| APP-TC-066 | Debug build | Open developer tools | Available |
| APP-TC-067 | Developer tools protected | Enter wrong password | Access denied |
| APP-TC-068 | Developer tools protected | Enter `_xotk` | Access granted + aura trigger logic |

### APP-S18: Security and Error Handling
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-069 | Release build with non-HTTPS base URL | Launch app | Blocked with clear error |
| APP-TC-070 | Token expired/revoked | Hit API | 401/403 leads to logout + friendly message |
| APP-TC-071 | Backend unreachable | Refresh data | Offline indicator shown; app still usable locally |
| APP-TC-072 | Trigger async runner failure | Run action | UI does not crash; error surfaced |

### APP-S19: Multi-device
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-073 | Same patient account on device A/B | Create reminder on A | B sees reminder after sync |
| APP-TC-074 | Device A offline, B online | A edits reminder | A local update works; sync later merges |
| APP-TC-075 | Family on device B monitoring patient A | Patient action happens | Family receives updated status/alerts after sync |

### APP-S20: Non-functional
| TC ID | Preconditions | Steps | Expected |
| --- | --- | --- | --- |
| APP-TC-076 | Normal data set | Navigate core flows | No jank beyond acceptable limit |
| APP-TC-077 | Large reminder list (100+) | Open home/profile/history | Stable rendering and scrolling |
| APP-TC-078 | App used for 24h | Background/resume repeatedly | No memory-related crash |

## 6) Exit Criteria
- 100% pass on P0/P1 cases:
  - APP-TC-023..027, 033..041, 042..047, 069..072, 073..075
- No crash in 24h smoke.
- No reminder loss in same-minute stress test.
- Offline reminder flow validated on at least one Android and one iOS device.

