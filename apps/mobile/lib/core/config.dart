/// Geo-Biometric Mobile App Configuration
///
/// Copy this to config_local.dart and fill in your values.
/// NEVER commit config_local.dart!

/// Base URL for the API (use 10.0.2.2 for Android emulator to reach host localhost)
const String apiBaseUrl = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://10.0.2.2:8000', // Android emulator -> host machine
);

/// API version prefix
const String apiVersion = 'v1';

/// Full API base URL with version
const String apiFullUrl = '$apiBaseUrl/api/$apiVersion';

/// Liveness session timeout (minutes)
const int livenessSessionTimeoutMinutes = 5;

/// Face liveness confidence threshold (0.0 - 1.0)
/// Must match backend REKOGNITION_LIVENESS_THRESHOLD
const double livenessConfidenceThreshold = 0.75;

/// Face match confidence threshold (0.0 - 1.0)
/// Must match backend REKOGNITION_MATCH_THRESHOLD
const double faceMatchConfidenceThreshold = 0.80;

/// Request timeout
const int apiTimeoutSeconds = 30;

/// Enable debug logging
const bool debugLogging = true;