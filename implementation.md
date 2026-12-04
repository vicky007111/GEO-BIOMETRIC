# Implementation Tracker

**Status**: Phase 1 AWS Face Liveness Spike Completed (Code Ready)
**Last Updated**: 2026-12-04  
**Scope**: Android-first demo for college project presentation

---

## Build Order (from context.md Section 10)

### ✅ Phase 0: Project Setup
- [x] Create project structure
- [x] Create README.md
- [x] Create agents.md
- [x] Create implementation.md
- [x] Initialize git repository
- [x] Create root .gitignore
- [x] Create root package.json (npm workspaces)
- [x] Create docker-compose.yml (Postgres + Redis)
- [x] Create apps/api/.env.example
- [x] Create apps/api/requirements.txt
- [x] Create apps/mobile/pubspec.yaml
- [x] Create apps/admin/package.json

### ✅ Phase 1: Spike AWS Face Liveness (HIGHEST PRIORITY — Riskiest Part)
**Goal**: Minimal FastAPI + Flutter doing one full AWS liveness check end-to-end

#### Backend (FastAPI)
- [x] FastAPI app factory with CORS (`apps/api/main.py`)
- [x] Settings via pydantic-settings (.env) (`apps/api/core/config.py`)
- [x] AWS Rekognition provider interface & implementation (`apps/api/services/face_verification/aws_provider.py`)
- [x] `POST /api/v1/liveness/session` → `CreateFaceLivenessSession`
- [x] `GET /api/v1/liveness/session/{sessionId}/result` → `GetFaceLivenessSessionResults`
- [x] Response models: `LivenessSessionResponse`, `LivenessResultResponse` (`apps/api/schemas/liveness.py`)
- [x] Basic error handling (session not found, expired, AWS errors)
- [x] Unit tests for liveness endpoints (`apps/api/tests/test_liveness.py`)

#### Mobile (Flutter)
- [x] Flutter project structure with Riverpod
- [x] `pubspec.yaml` configured with Riverpod, Dio, Secure Storage, ML Kit
- [x] Dio API client with base URL & interceptors (`apps/mobile/lib/core/api_client.dart`)
- [x] Liveness feature screen (`apps/mobile/lib/features/liveness/liveness_screen.dart`):
  - [x] Button to start session
  - [x] Call backend → get `session_id`
  - [x] State management & progress states via Riverpod
  - [x] Call backend for result (`GET /session/{id}/result`)
  - [x] Display pass/fail + score + reference image base64
- [ ] Test on physical Android device with AWS credentials configured

#### Integration Test
- [x] Endpoint & schema integration logic implemented with Provider abstraction
- [ ] Live AWS end-to-end scan on physical device (Pending user AWS account integration)

**Risk Mitigation**: If `face_liveness_detector` plugin is unusable → write platform channel wrapper around official AWS Amplify Android SDK.

---

### ⬜ Phase 2: Backend Foundation
- [ ] SQLAlchemy async models (organizations, users, geofences, shift_rules, custom_fields, face_enrollments, devices, attendance_events, review_queue, audit_logs)
- [ ] Alembic migrations
- [ ] JWT auth (access + refresh tokens, device binding)
- [ ] Role-based access (super_admin, org_admin, user)
- [ ] Organization-scoped dependencies
- [ ] Redis for challenge nonces, rate limiting
- [ ] Docker Compose for local dev (Postgres + Redis only, API runs native)
- [ ] Health check endpoint

### ⬜ Phase 3: Dynamic Signup + Approval Flow
- [ ] Admin: Custom field builder (JSON schema)
- [ ] User: Signup with dynamic fields
- [ ] Face enrollment (multi-pose + liveness)
- [ ] Pending approval state
- [ ] Admin approval/rejection UI
- [ ] FCM token registration + push notifications

### ⬜ Phase 4: Face Enrollment + 1:1 Verification
- [ ] Enrollment: capture multiple poses, quality checks (ML Kit), store in S3
- [ ] Provider interface: `compare_faces(source, target) → FaceMatchResult`
- [ ] AWS implementation: `CompareFaces` API
- [ ] Configurable thresholds per organization
- [ ] Re-enrollment flow

### ⬜ Phase 5: Geofence + Time Rules + Mock Location
- [ ] PostGIS polygon geofences (admin draws on map)
- [ ] Server-side point-in-polygon check
- [ ] Shift rules (check-in/out windows, grace periods, holidays)
- [ ] Mock location detection (geolocator plugin)
- [ ] Accuracy threshold + buffered geofence

### ⬜ Phase 6: Admin Analytics + Review Queue + Exports
- [ ] Attendance rate, lateness trends, department comparison
- [ ] Heatmaps (geofence check-in locations)
- [ ] Anomaly flags (repeated low-confidence scans)
- [ ] Review queue for borderline/failed attempts
- [ ] Manual override with audit log
- [ ] CSV/PDF exports

### ⬜ Phase 7: Deployment
- [ ] EC2 instance (Mumbai) with Docker Compose
- [ ] Caddy + HTTPS + domain
- [ ] CORS for Vercel admin URL
- [ ] Vercel admin deployment
- [ ] AWS Budgets alert
- [ ] Nightly pg_dump to S3 + EBS snapshot
- [ ] APK build for demo

### ⬜ Phase 8: Hardening
- [ ] Comprehensive test suite (all security-critical paths)
- [ ] Photo/video/replay attack testing
- [ ] Low-end Android device testing
- [ ] GPS indoor drift handling
- [ ] Offline/poor network handling

### ⬜ Phase 9: Deferred (Post-Demo)
- [ ] Play Integrity / App Attest
- [ ] iOS port
- [ ] Play Store release
- [ ] Managed database (RDS)
- [ ] Open-source fallback (InsightFace + MiniFASNet) benchmark
- [ ] Anomaly detection / adaptive thresholds (AI component)

---

## Current Sprint: Phase 1 AWS Face Liveness Spike Completed

### Completed Actions
1. Initialized monorepo structure and root configs (.gitignore, docker-compose.yml, package.json, requirements.txt, pubspec.yaml).
2. Built FastAPI Face Liveness endpoints (`POST /api/v1/liveness/session`, `GET /api/v1/liveness/session/{id}/result`).
3. Built provider abstraction `FaceVerificationProvider` & `AWSRekognitionProvider`.
4. Created Pytest suite `apps/api/tests/test_liveness.py`.
5. Created Flutter `LivenessScreen` (`apps/mobile/lib/features/liveness/liveness_screen.dart`) with Riverpod state management & `ApiClient`.

### Next Action (Awaiting User Setup)
- Configure AWS IAM user / role credentials in `apps/api/.env` and test live face liveness check end-to-end on a physical Android device.

---

## Notes

- **Threshold tuning**: Exact liveness and face-match confidence thresholds TBD — make configurable per organization
- **State management**: Riverpod chosen for Flutter
- **Local dev**: Hybrid — Postgres/Redis in Docker, API runs natively
- **Monorepo**: Simple npm workspaces + Flutter (no Turborepo/Nx)
- **AWS Region**: Mumbai (ap-south-1) confirmed

---

*Update this file as each step is completed. Check off items with `[x]`.*