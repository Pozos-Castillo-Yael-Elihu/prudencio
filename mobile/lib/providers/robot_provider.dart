/*
 * PRUDENCIO ROBOT - PROVEEDOR DE ESTADO DEL ROBOT
 * ===============================================
 * 
 * Gestiona el estado global del robot incluyendo conectividad,
 * métricas del sistema, comandos de control y comunicación
 * con el backend.
 * 
 * FUNCIONALIDADES:
 * ----------------
 * - Estado de conexión en tiempo real
 * - Métricas del sistema (batería, CPU, memoria)
 * - Envío de comandos de control
 * - Gestión de errores y reconexión
 * - Notificaciones de estado
 * - Comunicación WebSocket
 * 
 * AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
 * VERSIÓN: 3.0
 * FECHA: Agosto 2025
 * LICENCIA: MIT
 */

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:web_socket_channel/web_socket_channel.dart';
import 'dart:convert';
import 'dart:async';
import '../models/robot_state.dart';
import '../services/robot_service.dart';
import '../config/app_config.dart';

/**
 * PROVEEDOR DEL ESTADO DEL ROBOT
 * ==============================
 * 
 * Provider principal que mantiene el estado del robot
 * y proporciona métodos para controlarlo.
 */
final robotProvider = StateNotifierProvider<RobotNotifier, RobotState>((ref) {
  return RobotNotifier();
});

// Alias para compatibilidad con referencias existentes en la app
final robotStateProvider = robotProvider;

/**
 * NOTIFICADOR DEL ESTADO DEL ROBOT
 * ================================
 * 
 * Clase que gestiona todas las operaciones del robot
 * y mantiene su estado actualizado.
 */
class RobotNotifier extends StateNotifier<RobotState> {
  // Servicios
  late final RobotService _robotService;
  
  // Conexión WebSocket
  WebSocketChannel? _webSocketChannel;
  Timer? _heartbeatTimer;
  Timer? _reconnectTimer;
  
  // Control de reconexión
  int _reconnectAttempts = 0;
  static const int maxReconnectAttempts = 5;
  static const Duration reconnectDelay = Duration(seconds: 3);
  
  /**
   * CONSTRUCTOR
   * ===========
   */
  RobotNotifier() : super(RobotState.initial()) {
    _robotService = RobotService();
    _initializeConnection();
  }

  /**
   * INICIALIZAR CONEXIÓN
   * ====================
   * 
   * Establece la conexión inicial con el robot.
   */
  Future<void> _initializeConnection() async {
    try {
      await _connectWebSocket();
      await refreshStatus();
      _startHeartbeat();
    } catch (e) {
      _handleConnectionError(e);
    }
  }

  /**
   * CONECTAR WEBSOCKET
   * ==================
   * 
   * Establece conexión WebSocket para comunicación en tiempo real.
   */
  Future<void> _connectWebSocket() async {
    try {
  final wsUrl = AppConfig.websocketUrl;
      _webSocketChannel = WebSocketChannel.connect(Uri.parse(wsUrl));
      
      // Escuchar mensajes del WebSocket
      _webSocketChannel!.stream.listen(
        _handleWebSocketMessage,
        onError: _handleWebSocketError,
        onDone: _handleWebSocketDisconnect,
      );
      
      _updateConnectionStatus(true);
      _reconnectAttempts = 0;
      
    } catch (e) {
      _updateConnectionStatus(false);
      _scheduleReconnect();
    }
  }

  /**
   * MANEJAR MENSAJE WEBSOCKET
   * =========================
   */
  void _handleWebSocketMessage(dynamic message) {
    try {
      final data = json.decode(message);
      
      switch (data['type']) {
        case 'status_update':
          _updateFromWebSocketData(data['payload']);
          break;
        case 'command_response':
          _handleCommandResponse(data['payload']);
          break;
        case 'error':
          _handleWebSocketError(data['payload']['message']);
          break;
        case 'heartbeat':
          _updateLastUpdate();
          break;
      }
    } catch (e) {
      print('Error procesando mensaje WebSocket: $e');
    }
  }

  /**
   * ACTUALIZAR DESDE DATOS WEBSOCKET
   * ================================
   */
  void _updateFromWebSocketData(Map<String, dynamic> data) {
    state = state.copyWith(
      batteryLevel: data['battery_level']?.toInt() ?? state.batteryLevel,
      temperature: data['temperature']?.toDouble() ?? state.temperature,
      cpuUsage: data['cpu_usage']?.toInt() ?? state.cpuUsage,
      memoryUsage: data['memory_usage']?.toInt() ?? state.memoryUsage,
      ipAddress: data['ip_address'] ?? state.ipAddress,
      currentMode: data['current_mode'] ?? state.currentMode,
      firmwareVersion: data['firmware_version'] ?? state.firmwareVersion,
      uptime: data['uptime'] ?? state.uptime,
      lastUpdate: DateTime.now(),
    );
  }

  /**
   * MANEJAR ERROR WEBSOCKET
   * =======================
   */
  void _handleWebSocketError(dynamic error) {
    print('Error WebSocket: $error');
    _updateConnectionStatus(false);
    _scheduleReconnect();
  }

  /**
   * MANEJAR DESCONEXIÓN WEBSOCKET
   * =============================
   */
  void _handleWebSocketDisconnect() {
    print('WebSocket desconectado');
    _updateConnectionStatus(false);
    _scheduleReconnect();
  }

  /**
   * PROGRAMAR RECONEXIÓN
   * ====================
   */
  void _scheduleReconnect() {
    if (_reconnectAttempts >= maxReconnectAttempts) {
      print('Máximo número de intentos de reconexión alcanzado');
      return;
    }
    
    _reconnectTimer?.cancel();
    _reconnectTimer = Timer(reconnectDelay, () {
      _reconnectAttempts++;
      print('Intento de reconexión #$_reconnectAttempts');
      _connectWebSocket();
    });
  }

  /**
   * INICIAR HEARTBEAT
   * =================
   */
  void _startHeartbeat() {
    _heartbeatTimer?.cancel();
    _heartbeatTimer = Timer.periodic(
      const Duration(seconds: 5),
      (_) => _sendHeartbeat(),
    );
  }

  /**
   * ENVIAR HEARTBEAT
   * ================
   */
  void _sendHeartbeat() {
    if (_webSocketChannel != null) {
      try {
        _webSocketChannel!.sink.add(json.encode({
          'type': 'heartbeat',
          'timestamp': DateTime.now().millisecondsSinceEpoch,
        }));
      } catch (e) {
        print('Error enviando heartbeat: $e');
      }
    }
  }

  /**
   * ACTUALIZAR ESTADO DE CONEXIÓN
   * =============================
   */
  void _updateConnectionStatus(bool isConnected) {
    state = state.copyWith(
      isConnected: isConnected,
      lastUpdate: DateTime.now(),
      latency: isConnected ? 50 : 0, // Latencia simulada
    );
  }

  /**
   * ACTUALIZAR ÚLTIMA ACTUALIZACIÓN
   * ===============================
   */
  void _updateLastUpdate() {
    state = state.copyWith(lastUpdate: DateTime.now());
  }

  /**
   * MANEJAR ERROR DE CONEXIÓN
   * =========================
   */
  void _handleConnectionError(dynamic error) {
    print('Error de conexión: $error');
    _updateConnectionStatus(false);
  }

  /**
   * MANEJAR RESPUESTA DE COMANDO
   * ============================
   */
  void _handleCommandResponse(Map<String, dynamic> response) {
    final success = response['success'] ?? false;
    final message = response['message'] ?? '';
    
    if (!success) {
      print('Error en comando: $message');
    }
  }

  /**
   * REFRESCAR ESTADO DEL ROBOT
   * ==========================
   * 
   * Obtiene el estado actual del robot desde el servidor.
   */
  Future<void> refreshStatus() async {
    try {
      final status = await _robotService.getStatus();
      
      state = state.copyWith(
        batteryLevel: status['battery_level']?.toInt() ?? state.batteryLevel,
        temperature: status['temperature']?.toDouble() ?? state.temperature,
        cpuUsage: status['cpu_usage']?.toInt() ?? state.cpuUsage,
        memoryUsage: status['memory_usage']?.toInt() ?? state.memoryUsage,
        ipAddress: status['ip_address'] ?? state.ipAddress,
        currentMode: status['current_mode'] ?? state.currentMode,
        firmwareVersion: status['firmware_version'] ?? state.firmwareVersion,
        uptime: status['uptime'] ?? state.uptime,
        isConnected: true,
        lastUpdate: DateTime.now(),
      );
    } catch (e) {
      print('Error obteniendo estado: $e');
      _updateConnectionStatus(false);
    }
  }

  /**
   * ENVIAR COMANDO DE MOVIMIENTO
   * ============================
   */
  Future<void> sendMovementCommand(double x, double y, double speed) async {
    if (!state.isConnected) {
      throw Exception('Robot no conectado');
    }
    
    try {
      await _robotService.sendMovement(x, y, speed);
      
      // Enviar también por WebSocket para feedback inmediato
      if (_webSocketChannel != null) {
        _webSocketChannel!.sink.add(json.encode({
          'type': 'movement_command',
          'payload': {
            'x': x,
            'y': y,
            'speed': speed,
            'timestamp': DateTime.now().millisecondsSinceEpoch,
          },
        }));
      }
    } catch (e) {
      print('Error enviando comando de movimiento: $e');
      rethrow;
    }
  }

  /**
   * ENVIAR COMANDO DE DIRECCIÓN
   * ===========================
   */
  Future<void> sendDirectionCommand(String direction) async {
    if (!state.isConnected) {
      throw Exception('Robot no conectado');
    }
    
    try {
      await _robotService.sendDirection(direction);
      
      // Enviar por WebSocket
      if (_webSocketChannel != null) {
        _webSocketChannel!.sink.add(json.encode({
          'type': 'direction_command',
          'payload': {
            'direction': direction,
            'timestamp': DateTime.now().millisecondsSinceEpoch,
          },
        }));
      }
    } catch (e) {
      print('Error enviando comando de dirección: $e');
      rethrow;
    }
  }

  /**
   * ESTABLECER VELOCIDAD
   * ====================
   */
  Future<void> setSpeed(double speed) async {
    if (!state.isConnected) {
      throw Exception('Robot no conectado');
    }
    
    try {
      await _robotService.setSpeed(speed);
      
      state = state.copyWith(
        currentSpeed: speed,
        lastUpdate: DateTime.now(),
      );
    } catch (e) {
      print('Error estableciendo velocidad: $e');
      rethrow;
    }
  }

  /**
   * ENVIAR COMANDO GENERAL
   * ======================
   */
  Future<void> sendCommand(String command) async {
    if (!state.isConnected) {
      throw Exception('Robot no conectado');
    }
    
    try {
      await _robotService.sendCommand(command);
      
      // Enviar por WebSocket
      if (_webSocketChannel != null) {
        _webSocketChannel!.sink.add(json.encode({
          'type': 'general_command',
          'payload': {
            'command': command,
            'timestamp': DateTime.now().millisecondsSinceEpoch,
          },
        }));
      }
    } catch (e) {
      print('Error enviando comando: $e');
      rethrow;
    }
  }

  /**
   * CONECTAR ROBOT
   * ==============
   */
  Future<void> connect() async {
    await _connectWebSocket();
    await refreshStatus();
  }

  /**
   * DESCONECTAR ROBOT
   * =================
   */
  Future<void> disconnect() async {
    _heartbeatTimer?.cancel();
    _reconnectTimer?.cancel();
    
    if (_webSocketChannel != null) {
      await _webSocketChannel!.sink.close();
      _webSocketChannel = null;
    }
    
    _updateConnectionStatus(false);
  }

  /**
   * LIMPIAR RECURSOS
   * ================
   */
  @override
  void dispose() {
    disconnect();
    super.dispose();
  }
}
