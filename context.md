# AI-Based Geo-Biometric Attendance System — Project Context

> Purpose of this file: give any developer or AI assistant the full picture of the project so they can contribute without re-asking basics. Keep it updated as decisions change.

**Status:** Planning / architecture phase (no code written yet)
**Last updated:** 2026-12-04
**Scope:** Android-first **demo for a college project presentation** — not a real-world production deployment.

---

## 1. Project Aim

Build a **mobile app (Android first, iOS later)** and a **web admin panel** that records attendance for institutions and offices using **face recognition + geofencing**, designed to be as tamper-proof as realistically possible.

A user can only mark attendance when **all** of these are true:
1. They are an **admin-approved** member of the institution/office.
2. They are **physically inside the admin-defined geofence**.
3. They are within the allowed **time window** for check-in / check-out.
4. Their **face passes liveness detection** (a real person, not a photo/video/deepfake).
5. Their **face matches their own enrolled face** (1:1 verification).

"Foolproof" is the goal, but no system is truly foolproof. The strategy is **layered defense**, so cheating becomes expensive and detectable.

---

## 2. Core User Flows

### 2.1 Account creation (first app launch)
1. User opens the app and starts signup.
2. User **selects an institution/office** (created beforehand by an admin).
3. User fills **admin-configured fields** (e.g. name, employee ID, department). The admin decides which fields are collected.
4. User completes a **full face scan** (multi-pose enrollment with a liveness check).
5. Account goes to **"pending approval"**.

### 2.2 Approval
- Admin reviews the signup (details + enrollment photo) and **approves or rejects**.
- Only approved users can mark attendance. The user gets a push notification (FCM) on the decision.

### 2.3 Check-in
1. User is inside the geofence and opens the app.
2. App sends location (+ mock-location flag, optional integrity token) to the backend.
3. Backend validates the pipeline steps in order (see Section 6), then starts a liveness session.
4. User does the liveness face scan.
5. Backend verifies liveness, then matches the face against the user's enrolled face.
6. Attendance is recorded with scores and evidence. Borderline scores go to an admin review queue.

### 2.4 Check-out
- Same flow as check-in. The user must still be **inside the geofence** and within the check-out window.

---

## 3. Admin Capabilities

- Approve / reject users
- Configure which **details are requested** at signup (dynamic form builder)
- Draw and manage the **geofence** (polygon preferred over circle)
- Set **check-in time** and **check-out time** (shifts, grace periods, late / early-leave rules, holidays)
- **Analytics**: attendance rate, lateness trends, department comparison, heatmaps, anomaly flags (e.g. repeated low-confidence scans)
- Review queue for borderline / failed attempts, with manual override
- Exports (CSV / PDF)
- Audit log of every admin and system action

---

## 4. Threat Model (what we defend against)

| Attack | Defense | Demo status |
|---|---|---|
| Buddy punching (friend scans for you) | 1:1 face match against the logged-in user's own enrolled face + device binding | In scope |
| Photo / video / screen replay | AWS Face Liveness | In scope |
| Fake GPS | Mock-location detection, accuracy threshold, server-side geofence check | In scope |
| Virtual camera / deepfake injection | Liveness service designed to detect camera bypass | In scope |
| Rooted / emulated / modified app | Google Play Integrity (Android), Apple App Attest (iOS) | **Later** (hook left in the API) |
| Device clock tampering | **Server time only**, never device time | In scope |
| Account sharing | Device binding; new device requires admin re-approval | In scope |

---

## 5. Tech Stack (decided)

| Layer | Choice | Notes |
|---|---|---|
| Mobile app | **Flutter (Dart)** | **Android first**; iOS port later |
| Admin web | **Next.js + TypeScript + Tailwind + shadcn/ui** | Hosted on **Vercel free tier**; charts with Recharts/Tremor; Leaflet or Mapbox for geofence drawing |
| Backend API | **FastAPI (Python)** | Chosen for low boilerplate, auto Swagger docs at `/docs` (easy testing), simple `pytest` tests, and a single language for later ML work |
| Face verification | **AWS Rekognition: Face Liveness + CompareFaces** | Region: Mumbai (`ap-south-1`) |
| Database | **PostgreSQL + PostGIS in Docker on EC2** | Not RDS. PostGIS for polygon geofences; `org_id` on every table |
| Cache / jobs | **Redis (Docker)** | Challenge nonces, rate limiting, short-lived session state |
| Object storage | **S3 (encrypted)** | Enrollment and liveness reference images |
| App auth | **JWT + refresh tokens** + device binding | Roles: super-admin, org admin, user |
| App-side AWS credentials | **Amazon Cognito** identity pool | Temporary credentials used only for the liveness video stream |
| Push notifications | **Firebase Cloud Messaging (FCM)** | The only Firebase piece used; backend sends via Firebase Admin SDK |
| Reverse proxy / HTTPS | **Caddy** (or Nginx + Let's Encrypt) | Required: Vercel admin and the Android app need an HTTPS API |
| Hosting (backend) | **Docker Compose on one EC2 instance** (Mumbai) | FastAPI + Redis + Postgres/PostGIS + Caddy |
| Monitoring | Sentry (optional) + CloudWatch | Plus an audit-log table |

### Flutter packages (starting set)
- `face_liveness_detector` — community plugin bridging AWS Amplify Face Liveness (see Risks)
- `geolocator` — location, with mock-location detection
- `camera`, `google_mlkit_face_detection` — enrollment capture and quality checks
- `dio` — API client; `flutter_secure_storage` — tokens
- `riverpod` or `bloc` — state management
- `firebase_messaging` — push (request notification permission on Android 13+)

---

## 6. Architecture

```
 ┌────────────────┐            ┌──────────────────────┐
 │  Flutter App   │            │ Next.js Admin        │
 │  (Android)     │            │ (Vercel, free tier)  │
 └───────┬────────┘            └──────────┬───────────┘
         │       HTTPS (domain + Caddy)   │  (CORS: allow Vercel URL)
         └──────────────┬─────────────────┘
        ┌───────────────▼────────────────────────────────┐
        │ EC2 (Mumbai) — Docker Compose                  │
        │  Caddy ─► FastAPI ─► Redis                     │
        │               └────► Postgres + PostGIS        │
        └───────┬───────────────────────┬────────────────┘
                │                       │
        ┌───────▼────────┐    ┌─────────▼────────────────┐    ┌──────────┐
        │ S3 (images)    │    │ AWS Rekognition          │    │ Firebase │
        └────────────────┘    │ Liveness · CompareFaces  │    │ FCM      │
                              └──────────────────────────┘    └──────────┘

 Flutter App ──(temp creds via Cognito)──► Rekognition streaming (liveness video only)
```

### Key design principles
1. **Server decides, phone captures.** The app never decides pass/fail. The backend verifies everything.
2. **1:1 verification, not 1:N search.** Compare only against the logged-in user's own enrolled face.
3. **Provider abstraction.** Define a `FaceVerificationProvider` interface (`start_liveness()`, `get_liveness_result()`, `match_face()`). AWS is the first implementation; open-source (InsightFace + MiniFASNet) can replace it later.
4. **Check pipeline as a list of steps:** geofence → time window → attestation → liveness → face match. The attestation step currently returns "pass" and is replaced by Play Integrity later.
5. **Server time only** for all attendance timestamps.
6. **No AWS long-term keys in the app.** Backend uses an IAM role; the app only gets temporary Cognito credentials.
7. **Multi-tenant by `org_id`** on every table.
8. **Borderline results go to human review** instead of hard-failing.

### Face liveness flow (AWS)
1. App asks backend to start a check.
2. Backend calls `CreateFaceLivenessSession` → returns `SessionId` to the app.
3. App streams a short selfie video directly to Rekognition via the AWS liveness component (temporary Cognito credentials).
4. App tells the backend it finished.
5. Backend calls `GetFaceLivenessSessionResults` → liveness score + reference image + audit images.
6. Backend checks the liveness threshold, then runs `CompareFaces` (reference image vs. enrolled face), then applies the match threshold.

### Core data model (planned tables)
`organizations`, `geofences`, `shift_rules`, `custom_fields` (admin-defined signup schema, stored as JSON), `users`, `face_enrollments`, `devices` (incl. FCM token), `attendance_events`, `review_queue`, `audit_logs`

---

## 7. Deployment Plan (demo scale)

- **EC2 instance** (Mumbai) runs everything via Docker Compose: FastAPI, Redis, Postgres/PostGIS, Caddy.
- **Domain + HTTPS** via Caddy. Enable **CORS** for the Vercel admin URL.
- **Admin panel** deployed on Vercel free tier, pointing at the API domain.
- **App** distributed as an **APK** (no Play Store needed for the demo).
- **IAM role** attached to the EC2 instance (no keys in files). Secrets (DB password, Firebase service-account key) go in a server-side `.env`, never in git.
- **AWS credits:** a new AWS account gets up to $200 in credits (Free plan up to 6 months). Verify that Face Liveness, Cognito, and EC2 are eligible on the Free plan's service list, and check the credit expiry date in the account's Settings portal. Create an **AWS Budgets alert first**. After the presentation, stop/delete EC2 and unused S3 data.

### Database container (Postgres + PostGIS)

```yaml
services:
  db:
    image: postgis/postgis:16-3.4
    restart: unless-stopped
    environment:
      POSTGRES_DB: attendance
      POSTGRES_USER: app
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data
    # no "ports:" — DB is reachable only from other containers

volumes:
  pgdata:
```
Enable once with `CREATE EXTENSION postgis;` (or in a migration).

### Database rules
- **Never expose port 5432**; keep it closed in the EC2 security group too. Use an SSH tunnel to inspect data.
- Use a **named volume** so data survives container restarts.
- **Back up:** nightly `pg_dump` to S3 plus an **EBS snapshot** before demo day; test a restore once.
- Give the instance enough **EBS disk** and **memory** for Docker images, Postgres, Redis, and logs.

---

## 8. Things to Note / Risks / Open Questions

### Known risks
- **Flutter + AWS Face Liveness is unofficial.** AWS officially provides the `FaceLivenessDetector` only in the Amplify SDKs for React, iOS, and Android. A community Flutter plugin exists but has an unverified publisher and unknown license. **Mitigation:** read its source, pin the version, or write our own platform-channel wrapper around the official native Amplify SDKs. **Do a one-screen spike first.**
- **AWS version policy:** AWS supports the previous major Face Liveness version only for a limited window (documented as 120 days) and may block older versions.
- **Device requirements:** Face Liveness has minimum device requirements. Test on low-end Android phones.
- **Vendor lock-in:** mitigated by the provider abstraction.
- **Cost:** Face Liveness is billed per check (about $0.015 per check per a third-party source — **verify on AWS's pricing page**). Repeated test runs add up.
- **Play Integrity limits:** the device check works on sideloaded APKs, but app-recognition expects distribution via Google Play (at least an internal testing track). Another reason it is deferred.
- **Open-source model licenses:** InsightFace pretrained weights are non-commercial research use only. Relevant only if we switch away from AWS and commercialize.

### Compliance
- Biometric data is sensitive. In India, the **DPDP Act 2023** applies: explicit consent, purpose limitation, secure storage, retention and deletion policy.
- Add a consent screen at signup, encrypt data at rest, restrict access to enrollment images.
- Define a deletion path when a user leaves.

### Edge cases to design for
- Identical twins, glasses/masks, poor lighting, appearance changes (re-enrollment flow)
- GPS drift indoors (use an accuracy threshold and a slightly buffered geofence)
- Dead GPS or failed face scan → manual attendance request with admin override and audit log
- Offline / poor network → reject (server must verify)
- New device → admin re-approval

### Open questions (not yet decided)
- Exact liveness and face-match confidence thresholds (tune with real testing; make configurable per organization)
- Auth implementation details (custom JWT in FastAPI vs. a provider)
- State management in Flutter (Riverpod vs. Bloc)
- Whether to add anomaly detection / adaptive thresholds as the "AI" component (see Section 11)
- Whether the iOS port happens, and whether the AWS liveness plugin supports iOS well

---

## 9. Demo Scope

**In scope:** signup with admin-defined fields, admin approval, geofence, time rules, liveness + face match, check-in/check-out, basic analytics, FCM notifications for approval.

**Deferred:** Play Integrity / App Attest (keep an optional `integrity_token` field in the API and a pass-through attestation step), iOS, Play Store release, managed database.

**Demo-day tips**
- Set the geofence around the presentation room with a generous radius; test GPS indoors beforehand.
- Test liveness on the exact phone and in the exact lighting you'll present with.
- Pre-create demo accounts, including one pending approval to approve live.
- Prepare a backup: a screen recording of the full flow, plus a fallback to run the backend on a laptop exposed via ngrok / Cloudflare tunnel if venue Wi-Fi blocks things.

---

## 10. Suggested Build Order

1. **Spike the riskiest part:** minimal FastAPI endpoints (`POST /liveness/session`, `GET /liveness/result`) + a bare Flutter screen doing one full AWS liveness check end to end.
2. Backend foundation: auth, organizations, admin setup, multi-tenancy, Docker Compose with Postgres/PostGIS and Redis.
3. Dynamic signup form + approval flow (+ FCM token registration).
4. Face enrollment + 1:1 verification.
5. Geofence (PostGIS) + time rules + mock-location check.
6. Admin analytics, review queue, exports, audit log.
7. Deploy: EC2, domain + HTTPS, Vercel admin, budget alert, backups.
8. Hardening: tests, photo/video/replay attempts, low-end device testing.
9. Later: Play Integrity, iOS.

---

## 11. Naming Note

"AI-Based" is defensible (face recognition and liveness are deep-learning models) but generic, since the project mostly *uses* AWS AI services rather than building models. To strengthen the AI claim: add an **anomaly detection** module in analytics, **adaptive thresholds** per organization, and benchmark an **open-source fallback** (InsightFace + MiniFASNet) against AWS. Alternative titles: *Geo-Biometric Attendance System* or *Secure Geo-Biometric Attendance System with Liveness Detection*.

---

## 12. Guidance for AI Assistants Working on This Project

- Treat the backend as the **single source of truth** for all attendance decisions.
- Never put AWS credentials, API keys, or secrets in the mobile app.
- Keep AWS-specific code behind the `FaceVerificationProvider` interface.
- Use server time; never trust client timestamps or client-reported pass/fail.
- Backend is **Python (FastAPI)**, admin web is **TypeScript (Next.js)**, mobile is **Dart (Flutter)**.
- Write **`pytest` tests** for all security-critical logic: geofence rejection, time-window rejection, expired/replayed liveness session, low liveness score, low match score, wrong-user match, unapproved user. These parts must be understood, not just generated.
- Flag anything that weakens the threat model (Section 4) before implementing it.
- Verify current pricing, SDK versions, plugin status, and licenses before depending on them. These change often.

---

## 13. Project Owner Context

- Solo student project (final-year B.E. CSE), built as a demo for a project presentation.
- Strong with Next.js on the web side, but **not strong in TypeScript and mostly vibe codes** (AI-assisted) — prefer simple, readable code, clear explanations, and tests over clever abstractions. Dart/Flutter and Python are both effectively new, so explain non-obvious steps.
