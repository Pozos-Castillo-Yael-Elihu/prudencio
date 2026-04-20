/*
 * PRUDENCIO ROBOT - CONFIGURACIÓN DE LA APLICACIÓN
 * =================================================
 * 
 * Este archivo contiene todas las configuraciones globales de la aplicación,
 * incluyendo URLs de API, configuraciones de red, parámetros de rendimiento
 * y constantes del sistema.
 * 
 * RESPONSABILIDADES:
 * ------------------
 * - Configuración de endpoints de API
 * - Parámetros de conexión y timeouts
 * - Configuraciones de funcionalidades
 * - Constantes de la aplicación
 * - Configuración de entorno (desarrollo/producción)
 * 
 * AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
 * VERSIÓN: 3.0
 * FECHA: Agosto 2025
 * LICENCIA: MIT
 */

import 'package:flutter/foundation.dart';

/**
 * CONFIGURACIÓN PRINCIPAL DE LA APLICACIÓN
 * ========================================
 * 
 * Clase que maneja toda la configuración global de la aplicación,
 * incluyendo URLs, timeouts, configuraciones de funcionalidades
 * y parámetros específicos del entorno.
 */
class AppConfig {
  // Configuración de API
  // Nota: Para emulador Android, usa 10.0.2.2 como host de la máquina
  static const String _baseUrlDev = 'http://10.0.2.2:8000';
  static const String _baseUrlProd = 'https://prudencio-api.production.com';
  
  // URLs específicas
  static String get baseUrl => kDebugMode ? _baseUrlDev : _baseUrlProd;
  static String get apiUrl => '$baseUrl/api/v2';
  static String get websocketUrl => '${baseUrl.replaceFirst('http', 'ws')}/ws';
  // Stream MJPEG completo (ideal para web/HTML <img>)
  static String get videoStreamUrl => '$baseUrl/video_feed';
  // Último frame JPEG (ideal para apps móviles refrescando periódicamente)
  static String get latestFrameUrl => '$baseUrl/api/v1/camera/latest_frame';
  
  // Configuración de red
  static const Duration connectTimeout = Duration(seconds: 30);
  static const Duration receiveTimeout = Duration(seconds: 30);
  static const Duration sendTimeout = Duration(seconds: 30);
  static const int maxRetries = 3;
  static const Duration retryDelay = Duration(seconds: 2);
  
  // Configuración de WebSocket
  static const Duration heartbeatInterval = Duration(seconds: 10);
  static const Duration reconnectDelay = Duration(seconds: 5);
  static const int maxReconnectAttempts = 10;
  
  // Configuración de la aplicación
  static const String appName = 'Prudencio Mobile';
  static const String appVersion = '3.0.0';
  static const int buildNumber = 1;
  
  // Configuración de funcionalidades
  static const bool enableVoiceControl = true;
  static const bool enableVideoStreaming = true;
  static const bool enableFleetManagement = true;
  static const bool enableAIFeatures = true;
  static const bool enableAnalytics = true;
  
  // Configuración de interfaz
  static const Duration animationDuration = Duration(milliseconds: 300);
  static const Duration loadingTimeout = Duration(seconds: 10);
  static const int maxNotifications = 10;
  
  // Configuración de almacenamiento
  static const String databaseName = 'prudencio_mobile.db';
  static const int databaseVersion = 1;
  static const String prefsPrefix = 'prudencio_';
  
  // Configuración de seguridad
  static const bool enableSslPinning = true;
  static const Duration tokenRefreshInterval = Duration(hours: 1);
  static const int maxLoginAttempts = 5;
  
  // Configuración de rendimiento
  static const int maxCacheSize = 100 * 1024 * 1024; // 100MB
  static const Duration cacheExpiry = Duration(hours: 24);
  static const int maxConcurrentConnections = 5;
  
  // Configuración específica del robot
  static const Duration commandTimeout = Duration(seconds: 5);
  static const Duration sensorReadInterval = Duration(milliseconds: 100);
  static const int maxCommandHistory = 100;
  
  // Configuración de video
  static const int videoWidth = 640;
  static const int videoHeight = 480;
  static const int videoFps = 30;
  static const String videoFormat = 'mjpeg';
  
  // Configuración de audio
  static const int audioSampleRate = 44100;
  static const int audioBitrate = 128000;
  static const String audioFormat = 'mp3';
  
  // Estado de inicialización
  static bool _initialized = false;
  
  /**
   * INICIALIZAR CONFIGURACIÓN
   * =========================
   * 
   * Inicializa todas las configuraciones de la aplicación
   * y valida que los parámetros sean correctos.
   */
  static Future<void> initialize() async {
    if (_initialized) return;
    
    try {
      // Validar configuraciones críticas
      _validateConfig();
      
      // Configurar logging
      _setupLogging();
      
      // Marcar como inicializado
      _initialized = true;
      
      if (kDebugMode) {
        print('AppConfig inicializada correctamente');
        print('Base URL: $baseUrl');
        print('API URL: $apiUrl');
        print('WebSocket URL: $websocketUrl');
      }
    } catch (e) {
      throw Exception('Error inicializando AppConfig: $e');
    }
  }
  
  /**
   * VALIDAR CONFIGURACIÓN
   * =====================
   * 
   * Valida que todas las configuraciones críticas sean válidas.
   */
  static void _validateConfig() {
    // Validar URLs
    if (baseUrl.isEmpty) {
      throw Exception('Base URL no puede estar vacía');
    }
    
    // Validar timeouts
    if (connectTimeout.inSeconds <= 0) {
      throw Exception('Connect timeout debe ser mayor a 0');
    }
    
    // Validar configuraciones de video
    if (videoWidth <= 0 || videoHeight <= 0) {
      throw Exception('Dimensiones de video deben ser mayores a 0');
    }
    
    // Validar configuraciones de audio
    if (audioSampleRate <= 0 || audioBitrate <= 0) {
      throw Exception('Configuraciones de audio deben ser mayores a 0');
    }
  }
  
  /**
   * CONFIGURAR LOGGING
   * ==================
   * 
   * Configura el sistema de logging según el entorno.
   */
  static void _setupLogging() {
    if (kDebugMode) {
      // Configuración de desarrollo con logging detallado
      print('Modo de desarrollo activado - Logging detallado habilitado');
    } else {
      // Configuración de producción con logging mínimo
      print('Modo de producción activado - Logging mínimo habilitado');
    }
  }
  
  /**
   * OBTENER CONFIGURACIÓN COMO MAP
   * ==============================
   * 
   * Retorna todas las configuraciones como un Map para debugging.
   */
  static Map<String, dynamic> toMap() {
    return {
      'baseUrl': baseUrl,
      'apiUrl': apiUrl,
      'websocketUrl': websocketUrl,
      'appName': appName,
      'appVersion': appVersion,
      'buildNumber': buildNumber,
      'isDebugMode': kDebugMode,
      'initialized': _initialized,
    };
  }
  
  // Getters para configuraciones específicas
  static bool get isInitialized => _initialized;
  static bool get isDebugMode => kDebugMode;
  static bool get isProductionMode => !kDebugMode;
}
