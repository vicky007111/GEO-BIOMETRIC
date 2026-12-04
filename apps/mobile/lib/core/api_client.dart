/// API Client for Geo-Biometric Mobile App
///
/// Uses Dio with interceptors for auth, logging, and error handling.
library api_client;

import 'dart:convert';
import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:pretty_dio_logger/pretty_dio_logger.dart';
import 'config.dart';

/// Custom exception for API errors
class ApiException implements Exception {
  final int statusCode;
  final String message;
  final String? code;
  final Map<String, dynamic>? details;

  ApiException({
    required this.statusCode,
    required this.message,
    this.code,
    this.details,
  });

  @override
  String toString() => 'ApiException($statusCode): $message';
}

/// Response models
class LivenessSessionResponse {
  final String sessionId;
  final DateTime expiresAt;

  LivenessSessionResponse({
    required this.sessionId,
    required this.expiresAt,
  });

  factory LivenessSessionResponse.fromJson(Map<String, dynamic> json) {
    return LivenessSessionResponse(
      sessionId: json['session_id'] as String,
      expiresAt: DateTime.parse(json['expires_at'] as String),
    );
  }
}

class LivenessResultResponse {
  final String sessionId;
  final String status;
  final double confidence;
  final bool passed;
  final String? referenceImageBase64;
  final String? errorMessage;

  LivenessResultResponse({
    required this.sessionId,
    required this.status,
    required this.confidence,
    required this.passed,
    this.referenceImageBase64,
    this.errorMessage,
  });

  factory LivenessResultResponse.fromJson(Map<String, dynamic> json) {
    return LivenessResultResponse(
      sessionId: json['session_id'] as String,
      status: json['status'] as String,
      confidence: (json['confidence'] as num).toDouble(),
      passed: json['passed'] as bool,
      referenceImageBase64: json['reference_image_base64'] as String?,
      errorMessage: json['error_message'] as String?,
    );
  }
}

/// Singleton API client
class ApiClient {
  static final ApiClient _instance = ApiClient._internal();
  factory ApiClient() => _instance;
  ApiClient._internal();

  late final Dio _dio;
  final FlutterSecureStorage _storage = const FlutterSecureStorage();

  /// Initialize the API client
  void init() {
    _dio = Dio(
      BaseOptions(
        baseUrl: apiFullUrl,
        connectTimeout: Duration(seconds: apiTimeoutSeconds),
        receiveTimeout: Duration(seconds: apiTimeoutSeconds),
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
      ),
    );

    // Add interceptors
    _dio.interceptors.add(
      PrettyDioLogger(
        requestHeader: debugLogging,
        requestBody: debugLogging,
        responseHeader: debugLogging,
        responseBody: debugLogging,
        error: debugLogging,
        compact: true,
      ),
    );

    _dio.interceptors.add(InterceptorsWrapper(
      onRequest: (options, handler) async {
        // Add auth token if available
        final token = await _storage.read(key: 'access_token');
        if (token != null) {
          options.headers['Authorization'] = 'Bearer $token';
        }
        if (debugLogging) {
          print('🌐 REQUEST: ${options.method} ${options.path}');
        }
        return handler.next(options);
      },
      onResponse: (response, handler) {
        if (debugLogging) {
          print('✅ RESPONSE: ${response.statusCode} ${response.requestOptions.path}');
        }
        return handler.next(response);
      },
      onError: (error, handler) async {
        if (debugLogging) {
          print('❌ ERROR: ${error.response?.statusCode} ${error.requestOptions.path}');
          print('   Message: ${error.message}');
        }

        // Handle 401 - try to refresh token
        if (error.response?.statusCode == 401) {
          final refreshed = await _tryRefreshToken();
          if (refreshed) {
            // Retry the request
            final token = await _storage.read(key: 'access_token');
            error.requestOptions.headers['Authorization'] = 'Bearer $token';
            return handler.resolve(await _dio.fetch(error.requestOptions));
          }
        }

        return handler.next(error);
      },
    ));
  }

  /// Try to refresh access token using refresh token
  Future<bool> _tryRefreshToken() async {
    final refreshToken = await _storage.read(key: 'refresh_token');
    if (refreshToken == null) return false;

    try {
      final response = await _dio.post(
        '/auth/refresh',
        data: {'refresh_token': refreshToken},
      );

      if (response.statusCode == 200) {
        final data = response.data;
        await _storage.write(key: 'access_token', value: data['access_token']);
        if (data['refresh_token'] != null) {
          await _storage.write(key: 'refresh_token', value: data['refresh_token']);
        }
        return true;
      }
    } catch (_) {
      // Refresh failed
    }
    return false;
  }

  /// Store tokens
  Future<void> storeTokens({
    required String accessToken,
    required String refreshToken,
  }) async {
    await _storage.write(key: 'access_token', value: accessToken);
    await _storage.write(key: 'refresh_token', value: refreshToken);
  }

  /// Clear tokens (logout)
  Future<void> clearTokens() async {
    await _storage.delete(key: 'access_token');
    await _storage.delete(key: 'refresh_token');
  }

  /// Get access token
  Future<String?> getAccessToken() async {
    return _storage.read(key: 'access_token');
  }

  // =========================================================================
  // Liveness API
  // =========================================================================

  /// Create a new liveness session
  Future<LivenessSessionResponse> startLivenessSession() async {
    try {
      final response = await _dio.post('/liveness/session');
      return LivenessSessionResponse.fromJson(response.data);
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  /// Get liveness session result
  Future<LivenessResultResponse> getLivenessResult(String sessionId) async {
    try {
      final response = await _dio.get('/liveness/session/$sessionId/result');
      return LivenessResultResponse.fromJson(response.data);
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  // =========================================================================
  // Error Handling
  // =========================================================================

  ApiException _handleDioError(DioException e) {
    final statusCode = e.response?.statusCode ?? 0;
    final data = e.response?.data;

    String message = e.message ?? 'Network error';
    String? code;
    Map<String, dynamic>? details;

    if (data is Map<String, dynamic>) {
      message = data['detail'] as String? ?? message;
      code = data['code'] as String?;
      details = data;
    }

    return ApiException(
      statusCode: statusCode,
      message: message,
      code: code,
      details: details,
    );
  }
}

/// Convenience getter
ApiClient get apiClient => ApiClient();