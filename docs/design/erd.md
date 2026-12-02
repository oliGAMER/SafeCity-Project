# SafeCity Entity Relationship Diagram

Generated from the Django models on `develop` (2 Dec 2026, end of Sprint 2). It updates the Sprint 0 ERD to match the code. GitHub draws the diagram below; to edit it in draw.io, use **Arrange → Insert → Advanced → Mermaid** and paste the code block.

```mermaid
erDiagram
    ORGANIZATION ||--o{ USER : "has members"
    ORGANIZATION ||--o{ COOLING_CENTER : runs
    USER ||--o{ COOLING_CENTER : manages
    USER |o--o{ INCIDENT_REPORT : reports
    USER |o--o{ CHECK_IN : answers
    RISK_ZONE |o--o{ INCIDENT_REPORT : "contains the pin of"
    RISK_ZONE ||--o{ SEVERITY_CHANGE : "has history"
    RISK_ZONE ||--o{ CHECK_IN : prompts
    INCIDENT_REPORT ||--o{ DISPATCH_PING : "is sent as"
    COOLING_CENTER ||--o{ DISPATCH_PING : receives
    COOLING_CENTER |o--o{ INCIDENT_REPORT : accepts

    ORGANIZATION {
        bigint id PK
        varchar name
        varchar contact_info
        varchar verification_status "pending, verified, rejected"
    }
    USER {
        bigint id PK
        varchar username UK
        varchar email
        varchar phone "login by email or phone"
        varchar role "worker, volunteer, admin"
        varchar work_area "used for heat warnings"
        bigint organization_id FK "volunteers only"
    }
    COOLING_CENTER {
        bigint id PK
        varchar name
        bigint manager_id FK
        bigint organization_id FK
        varchar address
        decimal latitude
        decimal longitude
        int capacity
        int current_occupancy "never above capacity"
        varchar status "open, full, closed"
        varchar approval_status "pending, approved, rejected"
        text review_reason
        datetime reviewed_at
        varchar operating_hours
        text amenities
        text low_supplies "US-2.5"
        bool is_archived
    }
    RISK_ZONE {
        bigint id PK
        varchar name
        decimal center_latitude
        decimal center_longitude
        int radius_meters "100 to 25000"
        varchar current_severity "none, watch, warning, emergency"
        decimal latest_temperature
        int latest_humidity
        decimal latest_heat_index
        datetime weather_updated_at
        bool is_archived
    }
    SEVERITY_CHANGE {
        bigint id PK
        bigint zone_id FK
        varchar old_severity
        varchar new_severity
        decimal heat_index
        datetime changed_at
    }
    CHECK_IN {
        bigint id PK
        bigint user_id FK
        bigint zone_id FK
        varchar severity
        datetime prompted_at
        varchar response "ok, help, or empty"
        datetime responded_at
    }
    INCIDENT_REPORT {
        bigint id PK
        uuid public_id UK "the reporter's private link"
        bigint reporter_id FK "empty for guests"
        bigint risk_zone_id FK
        decimal latitude
        decimal longitude
        varchar victim_status "conscious, unconscious, needs_transport"
        varchar note
        varchar reporter_contact "optional callback number"
        varchar status "open, accepted, resolved, archived"
        bigint accepted_center_id FK
        varchar response_type "dispatch, on_site"
        datetime created_at
        datetime resolved_at
        varchar outcome "recovered, hospital, handed_over, not_found"
        duration response_time
    }
    DISPATCH_PING {
        bigint id PK
        bigint incident_id FK
        bigint center_id FK
        decimal distance_km
        varchar response "pending, accepted, declined, expired"
        datetime sent_at
        datetime responded_at
    }
    DISPATCH_SETTINGS {
        bigint id PK "one row only"
        varchar critical_supplies "default water, first_aid"
        varchar low_supply_rule "deprioritize or exclude"
        int anonymous_report_limit "default 20; 0 turns it off"
        int anonymous_report_window_minutes "default 10"
    }
```

## Entities

| Entity | Django model | App | What it is | Added |
|---|---|---|---|---|
| Organization | `accounts.Organization` | accounts | A group that runs cooling centers (an NGO, mosque, shop or office) | Sprint 1 |
| User | `accounts.User` | accounts | A worker, volunteer or admin | Sprint 1 |
| Cooling center | `cooling_points.CoolingCenter` | cooling_points | A place to rest in the shade, with live status and capacity | Sprint 1; status, occupancy and low supplies in Sprint 2 |
| Risk zone | `risk_zones.RiskZone` | risk_zones | A circle on the map with its latest weather and severity | Sprint 1; severity in Sprint 2 |
| Severity change | `risk_zones.SeverityChange` | risk_zones | One change of a zone's severity, kept as history | Sprint 2 (US-3.3) |
| Check-in | `risk_zones.CheckIn` | risk_zones | A heat check-in shown to a worker, and their answer | Sprint 2 (US-3.4) |
| Incident report | `incidents.IncidentReport` | incidents | An emergency reported by a worker or a guest | Sprint 2 (US-4.1) |
| Dispatch ping | `incidents.DispatchPing` | incidents | One request sent to one nearby center about a report | Sprint 2 (US-4.2) |
| Dispatch settings | `incidents.DispatchSettings` | incidents | Admin rules: critical supplies and the anonymous report limit (one row) | Sprint 2 |

## Relationships and rules

| Relationship | Cardinality | On delete |
|---|---|---|
| Organization → users | One organization has many members; a user has at most one | Protected |
| Organization → cooling centers | One organization runs many centers | Protected |
| User (manager) → cooling centers | A volunteer manages many centers; each center has one manager | Protected |
| User → incident reports | Optional: guests report without an account | Set to empty |
| User → check-ins | A worker gets many check-ins | Set to empty |
| Risk zone → incident reports | Optional: the zone the pin falls in | Protected |
| Risk zone → severity changes, check-ins | One zone has many | Protected |
| Incident report → dispatch pings | One report is sent to up to 3 centers at a time | Protected |
| Cooling center → dispatch pings | One center receives many | Protected |
| Cooling center → accepted reports | Optional: the center that accepted | Protected |

- **Nothing is deleted.** Centers, zones and reports are archived instead (`is_archived`, or `status = archived` for reports), so their history stays. That's why most relationships are protected.
- A center's occupancy can never exceed its capacity (database check constraint).
- A center is pinged at most once per report (unique constraint on incident and center).
- A report's `public_id` is random, so a reporter's status link can't be guessed.
