/*
 * PRUDENCIO ROBOT - MODELO DE ESTADO DEL ROBOT
 * ============================================
 * 
 * Clase inmutable que representa el estado completo del robot
 * incluyendo conectividad, métricas del sistema, configuración
 * y estado operacional.
 * 
 * PROPIEDADES:
 * ------------
 * - Estado de conexión y latencia
 * - Métricas del sistema (batería, CPU, memoria, temperatura)
 * - Información de red y versión
 * - Estado operacional y modo actual
 * - Timestamps y tendencias
 * 
 * AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
 * VERSIÓN: 3.0
 * FECHA: Agosto 2025
 * LICENCIA: MIT
 */

import 'package:equatable/equatable.dart';

/**
 * ENUMERACIÓN DE TENDENCIAS
 * =========================
 */
enum Trend {
  up,
  down,
  stable,
  unknown,
}

/**
 * ENUMERACIÓN DE MODOS DEL ROBOT
 * ==============================
 */
enum RobotMode {
  manual,
  autonomous,
  sleep,
  emergency,
  maintenance,
}

/**
 * CLASE DE ESTADO DEL ROBOT
 * =========================
 * 
 * Modelo inmutable que representa todo el estado del robot.
 */
class RobotState extends Equatable {
  // Estado de conexión
  final bool isConnected;
  final int latency;
  final DateTime lastUpdate;
  
  // Métricas del sistema
  final int batteryLevel;
  final double temperature;
  final int cpuUsage;
  final int memoryUsage;
  
  // Tendencias de métricas
  final Trend batteryTrend;
  final Trend temperatureTrend;
  final Trend cpuTrend;
  final Trend memoryTrend;
  
  // Información de red
  final String ipAddress;
  final String firmwareVersion;
  final String uptime;
  
  // Estado operacional
  final RobotMode currentMode;
  final double currentSpeed;
  final bool isMoving;
  final bool isCharging;
  final bool hasErrors;
  
  // Posición y navegación
  final double positionX;
  final double positionY;
  final double orientation;
  
  // Sensores
  final List<double> sensorReadings;
  final bool obstacleDetected;
  final double distanceToObstacle;
  
  // Cámara y video
  final bool cameraActive;
  final String videoStreamUrl;
  final int videoQuality;
  
  // Audio
  final bool audioEnabled;
  final int audioVolume;
  
  // Configuración
  final Map<String, dynamic> settings;
  final List<String> availableCommands;
  
  /**
   * CONSTRUCTOR
   * ===========
   */
  const RobotState({
    required this.isConnected,
    required this.latency,
    required this.lastUpdate,
    required this.batteryLevel,
    required this.temperature,
    required this.cpuUsage,
    required this.memoryUsage,
    required this.batteryTrend,
    required this.temperatureTrend,
    required this.cpuTrend,
    required this.memoryTrend,
    required this.ipAddress,
    required this.firmwareVersion,
    required this.uptime,
    required this.currentMode,
    required this.currentSpeed,
    required this.isMoving,
    required this.isCharging,
    required this.hasErrors,
    required this.positionX,
    required this.positionY,
    required this.orientation,
    required this.sensorReadings,
    required this.obstacleDetected,
    required this.distanceToObstacle,
    required this.cameraActive,
    required this.videoStreamUrl,
    required this.videoQuality,
    required this.audioEnabled,
    required this.audioVolume,
    required this.settings,
    required this.availableCommands,
  });

  /**
   * CONSTRUCTOR DE ESTADO INICIAL
   * =============================
   */
  factory RobotState.initial() {
    return RobotState(
      isConnected: false,
      latency: 0,
      lastUpdate: DateTime.now(),
      batteryLevel: 0,
      temperature: 0.0,
      cpuUsage: 0,
      memoryUsage: 0,
      batteryTrend: Trend.unknown,
      temperatureTrend: Trend.unknown,
      cpuTrend: Trend.unknown,
      memoryTrend: Trend.unknown,
      ipAddress: '',
      firmwareVersion: '',
      uptime: '',
      currentMode: RobotMode.sleep,
      currentSpeed: 0.0,
      isMoving: false,
      isCharging: false,
      hasErrors: false,
      positionX: 0.0,
      positionY: 0.0,
      orientation: 0.0,
      sensorReadings: [],
      obstacleDetected: false,
      distanceToObstacle: 0.0,
      cameraActive: false,
      videoStreamUrl: '',
      videoQuality: 720,
      audioEnabled: false,
      audioVolume: 50,
      settings: {},
      availableCommands: [],
    );
  }

  /**
   * MÉTODO COPY WITH
   * ================
   */
  RobotState copyWith({
    bool? isConnected,
    int? latency,
    DateTime? lastUpdate,
    int? batteryLevel,
    double? temperature,
    int? cpuUsage,
    int? memoryUsage,
    Trend? batteryTrend,
    Trend? temperatureTrend,
    Trend? cpuTrend,
    Trend? memoryTrend,
    String? ipAddress,
    String? firmwareVersion,
    String? uptime,
    RobotMode? currentMode,
    double? currentSpeed,
    bool? isMoving,
    bool? isCharging,
    bool? hasErrors,
    double? positionX,
    double? positionY,
    double? orientation,
    List<double>? sensorReadings,
    bool? obstacleDetected,
    double? distanceToObstacle,
    bool? cameraActive,
    String? videoStreamUrl,
    int? videoQuality,
    bool? audioEnabled,
    int? audioVolume,
    Map<String, dynamic>? settings,
    List<String>? availableCommands,
  }) {
    return RobotState(
      isConnected: isConnected ?? this.isConnected,
      latency: latency ?? this.latency,
      lastUpdate: lastUpdate ?? this.lastUpdate,
      batteryLevel: batteryLevel ?? this.batteryLevel,
      temperature: temperature ?? this.temperature,
      cpuUsage: cpuUsage ?? this.cpuUsage,
      memoryUsage: memoryUsage ?? this.memoryUsage,
      batteryTrend: batteryTrend ?? this.batteryTrend,
      temperatureTrend: temperatureTrend ?? this.temperatureTrend,
      cpuTrend: cpuTrend ?? this.cpuTrend,
      memoryTrend: memoryTrend ?? this.memoryTrend,
      ipAddress: ipAddress ?? this.ipAddress,
      firmwareVersion: firmwareVersion ?? this.firmwareVersion,
      uptime: uptime ?? this.uptime,
      currentMode: currentMode ?? this.currentMode,
      currentSpeed: currentSpeed ?? this.currentSpeed,
      isMoving: isMoving ?? this.isMoving,
      isCharging: isCharging ?? this.isCharging,
      hasErrors: hasErrors ?? this.hasErrors,
      positionX: positionX ?? this.positionX,
      positionY: positionY ?? this.positionY,
      orientation: orientation ?? this.orientation,
      sensorReadings: sensorReadings ?? this.sensorReadings,
      obstacleDetected: obstacleDetected ?? this.obstacleDetected,
      distanceToObstacle: distanceToObstacle ?? this.distanceToObstacle,
      cameraActive: cameraActive ?? this.cameraActive,
      videoStreamUrl: videoStreamUrl ?? this.videoStreamUrl,
      videoQuality: videoQuality ?? this.videoQuality,
      audioEnabled: audioEnabled ?? this.audioEnabled,
      audioVolume: audioVolume ?? this.audioVolume,
      settings: settings ?? this.settings,
      availableCommands: availableCommands ?? this.availableCommands,
    );
  }

  /**
   * PROPIEDADES DERIVADAS
   * =====================
   */
  
  /// Indica si el robot está en un estado crítico
  bool get isCritical {
    return batteryLevel < 20 || 
           temperature > 80 || 
           cpuUsage > 90 || 
           memoryUsage > 95 ||
           hasErrors;
  }
  
  /// Indica si el robot está operativo
  bool get isOperational {
    return isConnected && 
           !hasErrors && 
           batteryLevel > 10 && 
           currentMode != RobotMode.emergency;
  }
  
  /// Estado de salud general del robot (0-100)
  int get healthScore {
    if (!isConnected) return 0;
    
    int score = 100;
    
    // Penalizar batería baja
    if (batteryLevel < 20) score -= 30;
    else if (batteryLevel < 50) score -= 10;
    
    // Penalizar temperatura alta
    if (temperature > 80) score -= 25;
    else if (temperature > 60) score -= 10;
    
    // Penalizar CPU alto
    if (cpuUsage > 90) score -= 20;
    else if (cpuUsage > 70) score -= 10;
    
    // Penalizar memoria alta
    if (memoryUsage > 95) score -= 15;
    else if (memoryUsage > 80) score -= 5;
    
    // Penalizar errores
    if (hasErrors) score -= 20;
    
    // Penalizar latencia alta
    if (latency > 200) score -= 10;
    else if (latency > 100) score -= 5;
    
    return score.clamp(0, 100);
  }
  
  /// Tiempo desde la última actualización
  Duration get timeSinceLastUpdate {
    return DateTime.now().difference(lastUpdate);
  }
  
  /// Indica si la conexión es estable
  bool get isConnectionStable {
    return isConnected && 
           latency < 200 && 
           timeSinceLastUpdate.inSeconds < 30;
  }
  
  /// Última actualización formateada
  String get lastUpdateFormatted {
    final duration = timeSinceLastUpdate;
    
    if (duration.inSeconds < 60) {
      return '${duration.inSeconds}s';
    } else if (duration.inMinutes < 60) {
      return '${duration.inMinutes}m';
    } else {
      return '${duration.inHours}h';
    }
  }
  
  /// Modo actual como string
  String get currentModeString {
    switch (currentMode) {
      case RobotMode.manual:
        return 'Manual';
      case RobotMode.autonomous:
        return 'Autónomo';
      case RobotMode.sleep:
        return 'Reposo';
      case RobotMode.emergency:
        return 'Emergencia';
      case RobotMode.maintenance:
        return 'Mantenimiento';
    }
  }
  
  /// Color del modo actual
  int get currentModeColor {
    switch (currentMode) {
      case RobotMode.manual:
        return 0xFF4CAF50; // Verde
      case RobotMode.autonomous:
        return 0xFF2196F3; // Azul
      case RobotMode.sleep:
        return 0xFF9E9E9E; // Gris
      case RobotMode.emergency:
        return 0xFFF44336; // Rojo
      case RobotMode.maintenance:
        return 0xFFFF9800; // Naranja
    }
  }

  /**
   * PROPIEDADES DE EQUATABLE
   * ========================
   */
  @override
  List<Object?> get props => [
    isConnected,
    latency,
    lastUpdate,
    batteryLevel,
    temperature,
    cpuUsage,
    memoryUsage,
    batteryTrend,
    temperatureTrend,
    cpuTrend,
    memoryTrend,
    ipAddress,
    firmwareVersion,
    uptime,
    currentMode,
    currentSpeed,
    isMoving,
    isCharging,
    hasErrors,
    positionX,
    positionY,
    orientation,
    sensorReadings,
    obstacleDetected,
    distanceToObstacle,
    cameraActive,
    videoStreamUrl,
    videoQuality,
    audioEnabled,
    audioVolume,
    settings,
    availableCommands,
  ];

  /**
   * MÉTODO TO STRING
   * ================
   */
  @override
  String toString() {
    return 'RobotState(isConnected: $isConnected, '
           'batteryLevel: $batteryLevel, '
           'temperature: $temperature, '
           'currentMode: $currentMode, '
           'healthScore: $healthScore)';
  }

  /**
   * CONVERSIÓN A JSON
   * =================
   */
  Map<String, dynamic> toJson() {
    return {
      'isConnected': isConnected,
      'latency': latency,
      'lastUpdate': lastUpdate.toIso8601String(),
      'batteryLevel': batteryLevel,
      'temperature': temperature,
      'cpuUsage': cpuUsage,
      'memoryUsage': memoryUsage,
      'batteryTrend': batteryTrend.toString(),
      'temperatureTrend': temperatureTrend.toString(),
      'cpuTrend': cpuTrend.toString(),
      'memoryTrend': memoryTrend.toString(),
      'ipAddress': ipAddress,
      'firmwareVersion': firmwareVersion,
      'uptime': uptime,
      'currentMode': currentMode.toString(),
      'currentSpeed': currentSpeed,
      'isMoving': isMoving,
      'isCharging': isCharging,
      'hasErrors': hasErrors,
      'positionX': positionX,
      'positionY': positionY,
      'orientation': orientation,
      'sensorReadings': sensorReadings,
      'obstacleDetected': obstacleDetected,
      'distanceToObstacle': distanceToObstacle,
      'cameraActive': cameraActive,
      'videoStreamUrl': videoStreamUrl,
      'videoQuality': videoQuality,
      'audioEnabled': audioEnabled,
      'audioVolume': audioVolume,
      'settings': settings,
      'availableCommands': availableCommands,
      'healthScore': healthScore,
    };
  }

  /**
   * CONSTRUCCIÓN DESDE JSON
   * =======================
   */
  factory RobotState.fromJson(Map<String, dynamic> json) {
    return RobotState(
      isConnected: json['isConnected'] ?? false,
      latency: json['latency'] ?? 0,
      lastUpdate: DateTime.parse(json['lastUpdate'] ?? DateTime.now().toIso8601String()),
      batteryLevel: json['batteryLevel'] ?? 0,
      temperature: (json['temperature'] ?? 0.0).toDouble(),
      cpuUsage: json['cpuUsage'] ?? 0,
      memoryUsage: json['memoryUsage'] ?? 0,
      batteryTrend: _trendFromString(json['batteryTrend']),
      temperatureTrend: _trendFromString(json['temperatureTrend']),
      cpuTrend: _trendFromString(json['cpuTrend']),
      memoryTrend: _trendFromString(json['memoryTrend']),
      ipAddress: json['ipAddress'] ?? '',
      firmwareVersion: json['firmwareVersion'] ?? '',
      uptime: json['uptime'] ?? '',
      currentMode: _robotModeFromString(json['currentMode']),
      currentSpeed: (json['currentSpeed'] ?? 0.0).toDouble(),
      isMoving: json['isMoving'] ?? false,
      isCharging: json['isCharging'] ?? false,
      hasErrors: json['hasErrors'] ?? false,
      positionX: (json['positionX'] ?? 0.0).toDouble(),
      positionY: (json['positionY'] ?? 0.0).toDouble(),
      orientation: (json['orientation'] ?? 0.0).toDouble(),
      sensorReadings: List<double>.from(json['sensorReadings'] ?? []),
      obstacleDetected: json['obstacleDetected'] ?? false,
      distanceToObstacle: (json['distanceToObstacle'] ?? 0.0).toDouble(),
      cameraActive: json['cameraActive'] ?? false,
      videoStreamUrl: json['videoStreamUrl'] ?? '',
      videoQuality: json['videoQuality'] ?? 720,
      audioEnabled: json['audioEnabled'] ?? false,
      audioVolume: json['audioVolume'] ?? 50,
      settings: Map<String, dynamic>.from(json['settings'] ?? {}),
      availableCommands: List<String>.from(json['availableCommands'] ?? []),
    );
  }

  /**
   * MÉTODOS AUXILIARES PARA CONVERSIÓN
   * ==================================
   */
  static Trend _trendFromString(String? trendString) {
    switch (trendString) {
      case 'Trend.up':
        return Trend.up;
      case 'Trend.down':
        return Trend.down;
      case 'Trend.stable':
        return Trend.stable;
      default:
        return Trend.unknown;
    }
  }

  static RobotMode _robotModeFromString(String? modeString) {
    switch (modeString) {
      case 'RobotMode.manual':
        return RobotMode.manual;
      case 'RobotMode.autonomous':
        return RobotMode.autonomous;
      case 'RobotMode.sleep':
        return RobotMode.sleep;
      case 'RobotMode.emergency':
        return RobotMode.emergency;
      case 'RobotMode.maintenance':
        return RobotMode.maintenance;
      default:
        return RobotMode.sleep;
    }
  }
}
