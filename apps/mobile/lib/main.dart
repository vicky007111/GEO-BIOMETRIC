import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'core/config.dart';
import 'features/liveness/liveness_screen.dart';

void main() {
  // Initialize Flutter binding
  WidgetsFlutterBinding.ensureInitialized();

  // Run app with Riverpod
  runApp(const ProviderScope(child: GeoBiometricApp()));
}

class GeoBiometricApp extends ConsumerWidget {
  const GeoBiometricApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return MaterialApp(
      title: 'Geo-Biometric Attendance',
      theme: ThemeData(
        useMaterial3: true,
        colorSchemeSeed: const Color(0xFF2563EB), // Blue 600
        brightness: Brightness.light,
      ),
      darkTheme: ThemeData(
        useMaterial3: true,
        colorSchemeSeed: const Color(0xFF2563EB),
        brightness: Brightness.dark,
      ),
      themeMode: ThemeMode.system,
      home: const LivenessScreen(),
      debugShowCheckedModeBanner: false,
    );
  }
}