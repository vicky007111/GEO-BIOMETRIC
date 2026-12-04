import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../core/api_client.dart';
import '../../core/config.dart';

/// State of the liveness check process
enum LivenessStep {
  idle,
  creatingSession,
  scanningFace,
  verifyingResult,
  success,
  failed,
  error,
}

/// Liveness State container
class LivenessState {
  final LivenessStep step;
  final String? sessionId;
  final double? confidence;
  final bool? passed;
  final String? referenceImageBase64;
  final String? errorMessage;

  const LivenessState({
    this.step = LivenessStep.idle,
    this.sessionId,
    this.confidence,
    this.passed,
    this.referenceImageBase64,
    this.errorMessage,
  });

  LivenessState copyWith({
    LivenessStep? step,
    String? sessionId,
    double? confidence,
    bool? passed,
    String? referenceImageBase64,
    String? errorMessage,
  }) {
    return LivenessState(
      step: step ?? this.step,
      sessionId: sessionId ?? this.sessionId,
      confidence: confidence ?? this.confidence,
      passed: passed ?? this.passed,
      referenceImageBase64: referenceImageBase64 ?? this.referenceImageBase64,
      errorMessage: errorMessage ?? this.errorMessage,
    );
  }
}

/// Riverpod Controller for Liveness Detection
class LivenessController extends StateNotifier<LivenessState> {
  LivenessController() : super(const LivenessState());

  /// Reset to idle state
  void reset() {
    state = const LivenessState();
  }

  /// Start the complete liveness flow
  Future<void> startLivenessCheck() async {
    try {
      // Step 1: Create session with backend
      state = state.copyWith(
        step: LivenessStep.creatingSession,
        errorMessage: null,
      );

      final session = await apiClient.startLivenessSession();
      final sessionId = session.sessionId;

      state = state.copyWith(
        step: LivenessStep.scanningFace,
        sessionId: sessionId,
      );

      // Step 2: Stream face liveness data (Spike Note: Amplify / Native SDK wrapper integrates here)
      // For testing/mocking in spike mode before native device compilation:
      await Future.delayed(const Duration(seconds: 2));

      // Step 3: Fetch result from backend
      state = state.copyWith(step: LivenessStep.verifyingResult);

      final result = await apiClient.getLivenessResult(sessionId);

      if (result.passed) {
        state = state.copyWith(
          step: LivenessStep.success,
          confidence: result.confidence,
          passed: true,
          referenceImageBase64: result.referenceImageBase64,
        );
      } else {
        state = state.copyWith(
          step: LivenessStep.failed,
          confidence: result.confidence,
          passed: false,
          errorMessage: result.errorMessage ?? 'Face liveness confidence below threshold',
        );
      }
    } on ApiException catch (e) {
      state = state.copyWith(
        step: LivenessStep.error,
        errorMessage: 'API Error (${e.statusCode}): ${e.message}',
      );
    } catch (e) {
      state = state.copyWith(
        step: LivenessStep.error,
        errorMessage: 'Unexpected Error: $e',
      );
    }
  }
}

/// Riverpod Provider
final livenessProvider = StateNotifierProvider<LivenessController, LivenessState>((ref) {
  return LivenessController();
});

/// Screen Widget
class LivenessScreen extends ConsumerStatefulWidget {
  const LivenessScreen({super.key});

  @override
  ConsumerState<LivenessScreen> createState() => _LivenessScreenState();
}

class _LivenessScreenState extends ConsumerState<LivenessScreen>
    with SingleTickerProviderStateMixin {
  late final AnimationController _pulseController;
  late final Animation<double> _pulseAnimation;

  @override
  void initState() {
    super.initState();
    // Initialize API Client on screen load
    apiClient.init();

    // Pulse animation for face scanning feedback
    _pulseController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1500),
    )..repeat(reverse: true);

    _pulseAnimation = Tween<double>(begin: 0.95, end: 1.15).animate(
      CurvedAnimation(parent: _pulseController, curve: Curves.easeInOut),
    );
  }

  @override
  void dispose() {
    _pulseController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(livenessProvider);
    final controller = ref.read(livenessProvider.notifier);
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('AWS Face Liveness Spike'),
        centerTitle: true,
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            tooltip: 'Reset',
            onPressed: controller.reset,
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Status Card Header
            Card(
              elevation: 2,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
              child: Padding(
                padding: const EdgeInsets.all(20.0),
                child: Column(
                  children: [
                    _buildIconForStep(state.step, theme),
                    const SizedBox(height: 16),
                    Text(
                      _getTitleForStep(state.step),
                      style: theme.textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold),
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 8),
                    Text(
                      _getDescriptionForStep(state.step),
                      style: theme.textTheme.bodyMedium?.copyWith(color: Colors.grey[600]),
                      textAlign: TextAlign.center,
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 24),

            // Progress or Details
            if (state.step == LivenessStep.creatingSession ||
                state.step == LivenessStep.scanningFace ||
                state.step == LivenessStep.verifyingResult)
              const LinearProgressIndicator(),

            // Session ID Badge if available
            if (state.sessionId != null) ...[
              const SizedBox(height: 16),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                decoration: BoxDecoration(
                  color: theme.colorScheme.surfaceVariant,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Session ID',
                      style: theme.textTheme.labelSmall?.copyWith(color: Colors.grey[600]),
                    ),
                    const SizedBox(height: 4),
                    SelectableText(
                      state.sessionId!,
                      style: theme.textTheme.bodySmall?.copyWith(fontFamily: 'monospace'),
                    ),
                  ],
                ),
              ),
            ],

            // Results Details Card
            if (state.step == LivenessStep.success || state.step == LivenessStep.failed) ...[
              const SizedBox(height: 20),
              Card(
                color: state.passed == true
                    ? Colors.green.withOpacity(0.1)
                    : Colors.red.withOpacity(0.1),
                shape: RoundedRectangleBorder(
                  side: BorderSide(
                    color: state.passed == true ? Colors.green : Colors.red,
                    width: 1.5,
                  ),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Padding(
                  padding: const EdgeInsets.all(16.0),
                  child: Column(
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          const Text('Confidence Score:', style: TextStyle(fontWeight: FontWeight.bold)),
                          Text(
                            '${((state.confidence ?? 0) * 100).toStringAsFixed(1)}%',
                            style: TextStyle(
                              fontWeight: FontWeight.bold,
                              color: state.passed == true ? Colors.green[800] : Colors.red[800],
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          const Text('Threshold Required:'),
                          Text('${(livenessConfidenceThreshold * 100).toStringAsFixed(0)}%'),
                        ],
                      ),
                    ],
                  ),
                ),
              ),

              // Reference Image Preview if present
              if (state.referenceImageBase64 != null) ...[
                const SizedBox(height: 20),
                Text('Reference Image from AWS:', style: theme.textTheme.titleMedium),
                const SizedBox(height: 8),
                ClipRRect(
                  borderRadius: BorderRadius.circular(12),
                  child: Image.memory(
                    base64Decode(state.referenceImageBase64!),
                    height: 200,
                    fit: BoxFit.cover,
                    errorBuilder: (_, __, ___) => const Text('Failed to parse image bytes'),
                  ),
                ),
              ],
            ],

            // Error Card
            if (state.errorMessage != null) ...[
              const SizedBox(height: 20),
              Card(
                color: Colors.red.shade50,
                child: Padding(
                  padding: const EdgeInsets.all(16.0),
                  child: Row(
                    children: [
                      const Icon(Icons.error_outline, color: Colors.red),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          state.errorMessage!,
                          style: const TextStyle(color: Colors.red),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],

            const SizedBox(height: 32),

            // Action Button
            ElevatedButton.icon(
              onPressed: (state.step == LivenessStep.creatingSession ||
                      state.step == LivenessStep.scanningFace ||
                      state.step == LivenessStep.verifyingResult)
                  ? null
                  : () => controller.startLivenessCheck(),
              style: ElevatedButton.styleFrom(
                padding: const EdgeInsets.symmetric(vertical: 16),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                backgroundColor: theme.colorScheme.primary,
                foregroundColor: Colors.white,
              ),
              icon: const Icon(Icons.face),
              label: Text(
                state.step == LivenessStep.idle
                    ? 'Start AWS Liveness Scan'
                    : 'Scan Again',
                style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildIconForStep(LivenessStep step, ThemeData theme) {
    switch (step) {
      case LivenessStep.idle:
        return CircleAvatar(
          radius: 40,
          backgroundColor: theme.colorScheme.primaryContainer,
          child: Icon(Icons.face, size: 44, color: theme.colorScheme.primary),
        );
      case LivenessStep.creatingSession:
      case LivenessStep.scanningFace:
      case LivenessStep.verifyingResult:
        return ScaleTransition(
          scale: _pulseAnimation,
          child: Stack(
            alignment: Alignment.center,
            children: [
              Container(
                width: 96,
                height: 96,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: Colors.blue.withOpacity(0.15),
                ),
              ),
              const CircleAvatar(
                radius: 36,
                backgroundColor: Colors.blueAccent,
                child: CircularProgressIndicator(color: Colors.white, strokeWidth: 3),
              ),
            ],
          ),
        );
      case LivenessStep.success:
        return const CircleAvatar(
          radius: 40,
          backgroundColor: Colors.green,
          child: Icon(Icons.check_circle, size: 52, color: Colors.white),
        );
      case LivenessStep.failed:
      case LivenessStep.error:
        return const CircleAvatar(
          radius: 40,
          backgroundColor: Colors.red,
          child: Icon(Icons.cancel, size: 52, color: Colors.white),
        );
    }
  }
          radius: 36,
          backgroundColor: Colors.red,
          child: Icon(Icons.cancel, size: 48, color: Colors.white),
        );
    }
  }

  String _getTitleForStep(LivenessStep step) {
    switch (step) {
      case LivenessStep.idle:
        return 'AWS Face Liveness Check';
      case LivenessStep.creatingSession:
        return 'Creating Session...';
      case LivenessStep.scanningFace:
        return 'Scanning Face...';
      case LivenessStep.verifyingResult:
        return 'Verifying Result...';
      case LivenessStep.success:
        return 'Liveness Verified!';
      case LivenessStep.failed:
        return 'Liveness Failed';
      case LivenessStep.error:
        return 'Check Failed';
    }
  }

  String _getDescriptionForStep(LivenessStep step) {
    switch (step) {
      case LivenessStep.idle:
        return 'Tap below to initiate AWS Rekognition Face Liveness check.';
      case LivenessStep.creatingSession:
        return 'Calling backend endpoint POST /api/v1/liveness/session...';
      case LivenessStep.scanningFace:
        return 'Streaming camera video feed to AWS Rekognition...';
      case LivenessStep.verifyingResult:
        return 'Calling backend endpoint GET /api/v1/liveness/session/{id}/result...';
      case LivenessStep.success:
        return 'Face liveness check passed successfully with high confidence.';
      case LivenessStep.failed:
        return 'Face liveness check did not pass the required threshold.';
      case LivenessStep.error:
        return 'An error occurred while connecting to the liveness service.';
    }
  }
}
