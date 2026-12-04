# AWS Integration Guide - Phase 1: Face Liveness Spike

## Status: ✅ Code Complete, Ready for Testing

All Phase 1 code is implemented and tested with mocks. The backend is ready to test against real AWS APIs.

---

## Prerequisites

### 1. AWS IAM User Permissions

Create an IAM user with the following permissions, or use an existing user with these policies attached:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "rekognition:CreateFaceLivenessSession",
                "rekognition:GetFaceLivenessSessionResults",
                "rekognition:CompareFaces"
            ],
            "Resource": "*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "s3:PutObject",
                "s3:GetObject",
                "s3:ListBucket"
            ],
            "Resource": [
                "arn:aws:s3:::geo-biometric-storage-dev",
                "arn:aws:s3:::geo-biometric-storage-dev/*"
            ]
        }
    ]
}
```

### 2. Cognito Identity Pool Configuration

The `.env` file requires a Cognito Identity Pool ID for mobile liveness streaming. You can:
- Use an existing Identity Pool
- Create a new one in the AWS Console

**Note**: For basic liveness testing, the API endpoints work without Cognito - you'll just get the session ID and result. Cognito is needed when integrating with the Flutter app's native Amplify SDK.

---

## Testing the Backend API

### Step 1: Start the FastAPI Server

```bash
cd apps/api
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Step 2: Test Session Creation (POST)

```bash
curl -X POST http://localhost:8000/api/v1/liveness/session \
  -H "Content-Type: application/json"
```

**Expected Response:**
```json
{
  "session_id": "session-uuid-here",
  "expires_at": "2026-12-04T05:30:00Z"
}
```

### Step 3: Get Session Result (GET)

```bash
curl -X GET http://localhost:8000/api/v1/liveness/session/YOUR_SESSION_ID/result
```

**Expected Response (if completed):**
```json
{
  "session_id": "session-uuid-here",
  "status": "SUCCESS",
  "confidence": 0.92,
  "passed": true,
  "reference_image_base64": "...base64...",
  "error_message": null
}
```

**Expected Response (if not completed yet):**
```json
{
  "session_id": "session-uuid-here",
  "status": "EXPIRED",
  "confidence": 0.0,
  "passed": false,
  "reference_image_base64": null,
  "error_message": "Session not found or expired"
}
```

Session IDs expire after ~5 minutes if not completed by a client.

### Step 4: Run Unit Tests

```bash
cd apps/api
python -m pytest tests/test_liveness.py -v
```

---

## Testing with Flutter Mobile App

### Prerequisites
- Android device or emulator
- Flutter SDK installed
- AWS credentials in `.env` file

### Step 1: Update .env with Your AWS Credentials

Edit `apps/api/.env`:
```
AWS_REGION=ap-southeast-2
AWS_ACCESS_KEY_ID=YOUR_ACCESS_KEY
AWS_SECRET_ACCESS_KEY=YOUR_SECRET_KEY
COGNITO_IDENTITY_POOL_ID=YOUR_IDENTITY_POOL_ID
REKOGNITION_LIVENESS_THRESHOLD=0.75
REKOGNITION_MATCH_THRESHOLD=0.80
```

### Step 2: Run API Server
```bash
cd apps/api
uvicorn main:app --host 0.0.0.0 --port 8000
```

### Step 3: Run Flutter App
```bash
cd apps/mobile
flutter run
```

### Step 4: Test Full Flow
1. Open the Liveness screen in the app
2. Tap "Start Face Liveness Check"
3. The app obtains credentials from Cognito and streams video to AWS
4. After the session completes, tap "Get Liveness Result"
5. View pass/fail status and confidence score

---

## Flutter Native Integration (Next Step)

For complete end-to-end testing, you'll need to bridge to the native Amplify Face Liveness SDKs:

### Android (Kotlin/Java)
The `face_liveness_detector` plugin is experimental. If it doesn't work, implement a platform channel to call the official AWS Amplify Android SDK:

```kotlin
// android/app/src/main/kotlin/com/example/mobile/LivenessChannel.kt
class LivenessChannel(activity: Activity) {
    private val channel = MethodChannel(activity.messenger, "liveness_channel")
    
    fun startLivenessSession(): String {
        // Call Amplify Face Liveness SDK
    }
}
```

### Required Flutter Changes
- Update `api_client.dart` to handle Cognito token refresh
- Add native camera permission handling in AndroidManifest.xml
- Add iOS Info.plist entries for camera/microphone

---

## Troubleshooting

### Error: `AnError occurred while creating the face liveness session: AccessDenied`
**Cause**: IAM user lacks proper Rekognition permissions.
**Fix**: Ensure the IAM policy includes `rekognition:CreateFaceLivenessSession` and `rekognition:GetFaceLivenessSessionResults`.

### Error: `Unable to locate credentials`
**Cause**: `.env` credentials not being loaded.
**Fix**: 
1. Verify `.env` file is in `apps/api/` directory
2. Install `python-dotenv`: `pip install python-dotenv`
3. Restart the uvicorn server

### Error: `The role is not authorized`
**Cause**: Cognito Identity Pool doesn't have permissions to call Rekognition.
**Fix**: In Cognito console, add an IAM role with Rekognition permissions to your identity pool.

### Session always EXPIRED
**Cause**: The Flutter app isn't streaming video, or the session expired before completion.
**Fix**: 
1. AWS sessions have a 5-minute timeout
2. The mobile app must call `GetFaceLivenessSessionResults` after streaming completes

---

## API Endpoints Summary

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/liveness/session` | POST | Create new liveness session |
| `/api/v1/liveness/session/{id}/result` | GET | Get liveness result |
| `/health` | GET | Health check |

---

## Cost Information

AWS Rekognition Face Liveness pricing (as of 2026):
- **Liveness checks**: ~$0.015 per check
- **CompareFaces**: ~$0.001 per 1000 units

Enable AWS Budgets alerts to monitor costs during testing.