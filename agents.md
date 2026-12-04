# Agent Guidelines for Geo-Biometric Attendance System

This document defines how AI agents should work on this project. Read this before making any changes.

## Core Principles

1. **Backend is the single source of truth** — All attendance decisions (geofence, time, liveness, face match) are made server-side. The mobile app only captures and sends data.

2. **Never put secrets in the mobile app** — AWS credentials, API keys, database passwords, JWT secrets go in backend `.env` only. Mobile app gets temporary Cognito credentials for liveness streaming only.

3. **Provider abstraction for face verification** — All AWS Rekognition code lives behind a `FaceVerificationProvider` interface. This allows swapping to open-source models (InsightFace + MiniFASNet) later.

4. **Server time only** — Never trust client timestamps. All attendance records use `datetime.utcnow()` from the backend.

5. **1:1 verification, not 1:N search** — Compare only against the logged-in user's own enrolled face. Never search across all users.

6. **Multi-tenant by `org_id`** — Every table has `org_id`. All queries must filter by it.

7. **Borderline results → human review** — Don't hard-fail on low confidence. Send to review queue with evidence.

## Threat Model (Must Not Weaken)

| Attack | Defense | Status |
|--------|---------|--------|
| Buddy punching | 1:1 face match + device binding | In scope |
| Photo/video/screen replay | AWS Face Liveness | In scope |
| Fake GPS | Mock-location detection, accuracy threshold, server-side geofence | In scope |
| Virtual camera/deepfake | Liveness service camera bypass detection | In scope |
| Rooted/emulated app | Play Integrity / App Attest | Deferred (hook in API) |
| Device clock tampering | Server time only | In scope |
| Account sharing | Device binding + admin re-approval | In scope |

## Code Style

### Python (FastAPI)
- Use type hints everywhere
- Pydantic v2 for schemas
- `async`/`await` for I/O (database, AWS, HTTP)
- Dependency injection via `Depends()`
- Structured logging with `structlog`
- Tests: `pytest` with `httpx.AsyncClient`

### Dart (Flutter)
- Null safety always
- Riverpod for state management (decided)
- Freezed for immutable data classes
- Dio for HTTP with interceptors
- `flutter_secure_storage` for tokens
- Platform channels for native integrations

### TypeScript (Next.js)
- Strict mode on
- Zod for validation
- Server Components by default
- TanStack Query for client data fetching
- shadcn/ui for components

## File Organization

```
apps/api/
├── main.py              # FastAPI app factory
├── core/
│   ├── config.py        # Settings via pydantic-settings
│   ├── security.py      # JWT, password hashing
│   └── database.py      # SQLAlchemy async engine/session
├── models/              # SQLAlchemy models
├── schemas/             # Pydantic request/response models
├── api/
│   ├── v1/
│   │   ├── endpoints/   # Route handlers
│   │   └── router.py    # API router
│   └── deps.py          # Common dependencies
├── services/
│   ├── face_verification/  # Provider interface + AWS impl
│   ├── geofence.py
│   ├── attendance.py
│   └── notifications.py
├── tasks/               # Background jobs (Celery or Redis queue)
└── tests/

apps/mobile/
├── lib/
│   ├── core/
│   │   ├── config.dart
│   │   ├── api_client.dart
│   │   └── storage.dart
│   ├── features/
│   │   ├── auth/
│   │   ├── liveness/
│   │   ├── enrollment/
│   │   ├── attendance/
│   │   └── profile/
│   ├── shared/
│   │   ├── widgets/
│   │   └── models/
│   └── main.dart

apps/admin/
├── src/
│   ├── app/             # Next.js App Router
│   ├── components/      # shadcn/ui + custom
│   ├── lib/
│   │   ├── api.ts       # API client
│   │   ├── validations/ # Zod schemas
│   │   └── utils.ts
│   └── hooks/
```

## API Design Rules

- **Versioned**: All routes under `/api/v1/`
- **RESTful**: Use nouns, proper HTTP verbs, status codes
- **Consistent errors**: `{ "detail": "message", "code": "ERROR_CODE" }`
- **Pagination**: `?page=1&size=20` → `{ "items": [], "total": 100, "page": 1, "size": 20 }`
- **Idempotency**: `Idempotency-Key` header for mutating endpoints

## Database Rules

- **Migrations**: Alembic (never raw SQL in code)
- **Naming**: snake_case tables/columns, plural tables (`users`, `attendance_events`)
- **Indexes**: Add for all FK columns and common query patterns
- **Soft deletes**: `deleted_at` timestamp, not hard deletes
- **Audit**: `created_at`, `updated_at` on all tables

## Testing Requirements

Security-critical logic **must have tests**:
- Geofence rejection (outside polygon)
- Time window rejection (before/after shift)
- Expired/replayed liveness session
- Low liveness score
- Low face match score
- Wrong user face match attempt
- Unapproved user attempt
- Mock location detection
- Device binding enforcement

## Git Workflow

- **Main branch**: `main` (protected)
- **Feature branches**: `feat/<short-description>`
- **Commit messages**: Conventional Commits (`feat:`, `fix:`, `chore:`, `docs:`)
- **PR required** for all changes to main
- **No secrets** in commits — use `.env.example` templates

## Documentation

- Update `implementation.md` when completing steps
- Add ADRs in `docs/adr/` for architectural decisions
- Keep `README.md` getting-started current
- OpenAPI docs at `/docs` (auto from FastAPI)

## Risk Flags (Stop and Ask)

Before implementing anything that:
- Weakens any defense in the threat model table
- Adds a new external dependency
- Changes the face verification provider interface
- Modifies authentication/authorization logic
- Handles biometric data differently

**Ask the user first** — explain the trade-off.

## Quick Reference: Key Interfaces

```python
# FaceVerificationProvider (apps/api/services/face_verification/provider.py)
class FaceVerificationProvider(ABC):
    @abstractmethod
    async def start_liveness_session(self) -> str:  # returns session_id
        ...

    @abstractmethod
    async def get_liveness_result(self, session_id: str) -> LivenessResult:
        ...

    @abstractmethod
    async def compare_faces(
        self, 
        source_image_bytes: bytes, 
        target_image_bytes: bytes
    ) -> FaceMatchResult:
        ...
```

```dart
// ApiClient (apps/mobile/lib/core/api_client.dart)
class ApiClient {
  final Dio _dio;
  
  Future<LivenessSessionResponse> startLivenessSession();
  Future<LivenessResultResponse> getLivenessResult(String sessionId);
  Future<AttendanceResponse> checkIn(CheckInRequest request);
  Future<AttendanceResponse> checkOut(CheckOutRequest request);
}
```

---

*Updated: 2026-12-04 — Keep this file current as the project evolves.*