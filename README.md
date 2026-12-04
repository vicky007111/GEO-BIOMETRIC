# Geo-Biometric Attendance System

AI-based attendance system using **face recognition + geofencing** for institutions and offices. Built as a college project demo.

## Tech Stack

| Layer | Technology |
|-------|------------|
| Mobile App | Flutter (Dart) — Android first |
| Admin Panel | Next.js + TypeScript + Tailwind + shadcn/ui |
| Backend API | FastAPI (Python) |
| Face Verification | AWS Rekognition (Face Liveness + CompareFaces) |
| Database | PostgreSQL + PostGIS (Docker) |
| Cache/Jobs | Redis (Docker) |
| Object Storage | S3 (encrypted) |
| Auth | JWT + Refresh Tokens + Device Binding |
| Push Notifications | Firebase Cloud Messaging (FCM) |
| Hosting (Backend) | Docker Compose on EC2 (Mumbai) |
| Hosting (Admin) | Vercel (free tier) |
| Reverse Proxy | Caddy (HTTPS) |

## Architecture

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

## Key Features

- **Multi-layered security**: Geofence + Time window + Face Liveness + 1:1 Face Match
- **Admin-defined signup forms**: Dynamic field configuration
- **Liveness detection**: AWS Face Liveness prevents photo/video/deepfake attacks
- **Geofencing**: Polygon-based with PostGIS
- **Shift rules**: Check-in/out windows, grace periods, holidays
- **Analytics**: Attendance rates, lateness trends, heatmaps, anomaly flags
- **Review queue**: Borderline results go to admin for manual override
- **Audit logging**: Every admin and system action tracked

## Project Structure

```
geo-biometric/
├── apps/
│   ├── api/           # FastAPI backend
│   ├── mobile/        # Flutter app (Android)
│   └── admin/         # Next.js admin panel
├── packages/
│   └── shared/        # Shared types, constants
├── infrastructure/    # Docker Compose, deployment configs
├── docs/              # Architecture, API docs
├── agents.md          # AI agent guidelines
├── implementation.md  # Implementation tracker
└── README.md
```

## Getting Started

### Prerequisites
- Python 3.11+
- Flutter 3.19+ (for mobile)
- Node.js 20+ (for admin)
- Docker & Docker Compose
- AWS Account (for Rekognition, Cognito, S3)
- Firebase Project (for FCM)

### Local Development

1. **Start infrastructure** (Postgres + Redis):
   ```bash
   docker-compose up -d
   ```

2. **Backend API** (run natively for hot reload):
   ```bash
   cd apps/api
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   cp .env.example .env  # Fill in your values
   uvicorn main:app --reload
   ```

3. **Mobile App**:
   ```bash
   cd apps/mobile
   flutter pub get
   flutter run
   ```

4. **Admin Panel**:
   ```bash
   cd apps/admin
   npm install
   npm run dev
   ```

### Environment Variables

See `apps/api/.env.example` for required variables.

## Implementation Status

See [implementation.md](implementation.md) for detailed progress tracking.

## Security Notes

- **Never** commit AWS credentials, API keys, or secrets
- Backend uses IAM role on EC2; mobile app gets temporary Cognito credentials only
- All attendance decisions made server-side
- Server time only — never trust client timestamps
- Biometric data encrypted at rest (DPDP Act 2023 compliance)

## License

College project — educational use only.