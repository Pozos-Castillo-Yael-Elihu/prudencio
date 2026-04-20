/*
 * PRUDENCIO ROBOT - PROVEEDOR DE ESTADO DE LA APLICACIÓN
 * ======================================================
 * 
 * Gestiona el estado global de la aplicación incluyendo
 * configuraciones, tema, actividades recientes y preferencias
 * del usuario.
 * 
 * FUNCIONALIDADES:
 * ----------------
 * - Gestión de tema (claro/oscuro)
 * - Registro de actividades recientes
 * - Configuraciones de usuario
 * - Estado de la aplicación
 * - Notificaciones globales
 * - Persistencia de datos locales
 * 
 * AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
 * VERSIÓN: 3.0
 * FECHA: Agosto 2025
 * LICENCIA: MIT
 */

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'dart:convert';
import '../models/app_state.dart';
import '../models/activity_item.dart';

/**
 * PROVEEDOR DEL ESTADO DE LA APLICACIÓN
 * =====================================
 * 
 * Provider principal que mantiene el estado global
 * de la aplicación.
 */
final appStateProvider = StateNotifierProvider<AppStateNotifier, AppState>((ref) {
  return AppStateNotifier();
});

/**
 * NOTIFICADOR DEL ESTADO DE LA APLICACIÓN
 * =======================================
 * 
 * Clase que gestiona el estado global de la aplicación
 * y persiste datos localmente.
 */
class AppStateNotifier extends StateNotifier<AppState> {
  
  /**
   * CONSTRUCTOR
   * ===========
   */
  AppStateNotifier() : super(AppState.initial()) {
    _loadFromStorage();
  }

  /**
   * CARGAR DESDE ALMACENAMIENTO LOCAL
   * =================================
   */
  Future<void> _loadFromStorage() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      
      // Cargar tema
      final isDarkTheme = prefs.getBool('isDarkTheme') ?? true;
      
      // Cargar actividades recientes
      final activitiesJson = prefs.getStringList('recentActivities') ?? [];
      final activities = activitiesJson
          .map((json) => ActivityItem.fromJson(jsonDecode(json)))
          .toList();
      
      // Cargar configuraciones
      final notificationsEnabled = prefs.getBool('notificationsEnabled') ?? true;
      final hapticsEnabled = prefs.getBool('hapticsEnabled') ?? true;
      final autoConnect = prefs.getBool('autoConnect') ?? true;
      final keepScreenOn = prefs.getBool('keepScreenOn') ?? false;
      
      // Cargar datos de usuario
      final userName = prefs.getString('userName') ?? 'Usuario';
      final lastRobotIp = prefs.getString('lastRobotIp') ?? '';
      
      state = state.copyWith(
        isDarkTheme: isDarkTheme,
        recentActivities: activities,
        notificationsEnabled: notificationsEnabled,
        hapticsEnabled: hapticsEnabled,
        autoConnect: autoConnect,
        keepScreenOn: keepScreenOn,
        userName: userName,
        lastRobotIp: lastRobotIp,
        isLoading: false,
      );
    } catch (e) {
      print('Error cargando desde almacenamiento: $e');
      state = state.copyWith(isLoading: false);
    }
  }

  /**
   * GUARDAR EN ALMACENAMIENTO LOCAL
   * ===============================
   */
  Future<void> _saveToStorage() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      
      // Guardar tema
      await prefs.setBool('isDarkTheme', state.isDarkTheme);
      
      // Guardar actividades recientes (solo las últimas 50)
      final activitiesJson = state.recentActivities
          .take(50)
          .map((activity) => jsonEncode(activity.toJson()))
          .toList();
      await prefs.setStringList('recentActivities', activitiesJson);
      
      // Guardar configuraciones
      await prefs.setBool('notificationsEnabled', state.notificationsEnabled);
      await prefs.setBool('hapticsEnabled', state.hapticsEnabled);
      await prefs.setBool('autoConnect', state.autoConnect);
      await prefs.setBool('keepScreenOn', state.keepScreenOn);
      
      // Guardar datos de usuario
      await prefs.setString('userName', state.userName);
      await prefs.setString('lastRobotIp', state.lastRobotIp);
      
    } catch (e) {
      print('Error guardando en almacenamiento: $e');
    }
  }

  /**
   * ALTERNAR TEMA
   * =============
   */
  Future<void> toggleTheme() async {
    state = state.copyWith(isDarkTheme: !state.isDarkTheme);
    await _saveToStorage();
  }

  /**
   * ESTABLECER TEMA
   * ===============
   */
  Future<void> setTheme(bool isDark) async {
    state = state.copyWith(isDarkTheme: isDark);
    await _saveToStorage();
  }

  /**
   * AGREGAR ACTIVIDAD
   * =================
   */
  Future<void> addActivity(ActivityItem activity) async {
    final activities = [activity, ...state.recentActivities];
    state = state.copyWith(recentActivities: activities);
    await _saveToStorage();
  }

  /**
   * AGREGAR ACTIVIDAD POR TIPO
   * ==========================
   */
  Future<void> addActivityByType({
    required String description,
    required ActivityType type,
    Map<String, dynamic>? metadata,
  }) async {
    final activity = ActivityItem(
      id: DateTime.now().millisecondsSinceEpoch.toString(),
      description: description,
      type: type,
      timestamp: DateTime.now(),
      metadata: metadata ?? {},
    );
    
    await addActivity(activity);
  }

  /**
   * LIMPIAR ACTIVIDADES
   * ===================
   */
  Future<void> clearActivities() async {
    state = state.copyWith(recentActivities: []);
    await _saveToStorage();
  }

  /**
   * ESTABLECER CONFIGURACIÓN DE NOTIFICACIONES
   * ==========================================
   */
  Future<void> setNotificationsEnabled(bool enabled) async {
    state = state.copyWith(notificationsEnabled: enabled);
    await _saveToStorage();
  }

  /**
   * ESTABLECER CONFIGURACIÓN DE HAPTICOS
   * ====================================
   */
  Future<void> setHapticsEnabled(bool enabled) async {
    state = state.copyWith(hapticsEnabled: enabled);
    await _saveToStorage();
  }

  /**
   * ESTABLECER AUTO CONEXIÓN
   * ========================
   */
  Future<void> setAutoConnect(bool enabled) async {
    state = state.copyWith(autoConnect: enabled);
    await _saveToStorage();
  }

  /**
   * ESTABLECER MANTENER PANTALLA ENCENDIDA
   * ======================================
   */
  Future<void> setKeepScreenOn(bool enabled) async {
    state = state.copyWith(keepScreenOn: enabled);
    await _saveToStorage();
  }

  /**
   * ESTABLECER NOMBRE DE USUARIO
   * ============================
   */
  Future<void> setUserName(String name) async {
    state = state.copyWith(userName: name);
    await _saveToStorage();
  }

  /**
   * ESTABLECER ÚLTIMA IP DEL ROBOT
   * ==============================
   */
  Future<void> setLastRobotIp(String ip) async {
    state = state.copyWith(lastRobotIp: ip);
    await _saveToStorage();
  }

  /**
   * ESTABLECER ESTADO DE CARGA
   * ==========================
   */
  void setLoading(bool isLoading) {
    state = state.copyWith(isLoading: isLoading);
  }

  /**
   * ESTABLECER ERROR
   * ================
   */
  void setError(String? error) {
    state = state.copyWith(error: error);
  }

  /**
   * LIMPIAR ERROR
   * =============
   */
  void clearError() {
    state = state.copyWith(error: null);
  }

  /**
   * REFRESCAR DATOS
   * ===============
   */
  Future<void> refreshData() async {
    setLoading(true);
    
    try {
      // Simular carga de datos
      await Future.delayed(const Duration(seconds: 1));
      
      // Agregar actividad de actualización
      await addActivityByType(
        description: 'Datos actualizados correctamente',
        type: ActivityType.info,
        metadata: {'source': 'refresh'},
      );
      
      clearError();
    } catch (e) {
      setError(e.toString());
    } finally {
      setLoading(false);
    }
  }

  /**
   * REINICIAR CONFIGURACIONES
   * =========================
   */
  Future<void> resetSettings() async {
    state = AppState.initial();
    
    // Limpiar almacenamiento
    final prefs = await SharedPreferences.getInstance();
    await prefs.clear();
    
    await addActivityByType(
      description: 'Configuraciones reiniciadas',
      type: ActivityType.warning,
    );
  }

  /**
   * EXPORTAR CONFIGURACIONES
   * ========================
   */
  Map<String, dynamic> exportSettings() {
    return {
      'isDarkTheme': state.isDarkTheme,
      'notificationsEnabled': state.notificationsEnabled,
      'hapticsEnabled': state.hapticsEnabled,
      'autoConnect': state.autoConnect,
      'keepScreenOn': state.keepScreenOn,
      'userName': state.userName,
      'lastRobotIp': state.lastRobotIp,
      'exportDate': DateTime.now().toIso8601String(),
    };
  }

  /**
   * IMPORTAR CONFIGURACIONES
   * ========================
   */
  Future<void> importSettings(Map<String, dynamic> settings) async {
    try {
      state = state.copyWith(
        isDarkTheme: settings['isDarkTheme'] ?? state.isDarkTheme,
        notificationsEnabled: settings['notificationsEnabled'] ?? state.notificationsEnabled,
        hapticsEnabled: settings['hapticsEnabled'] ?? state.hapticsEnabled,
        autoConnect: settings['autoConnect'] ?? state.autoConnect,
        keepScreenOn: settings['keepScreenOn'] ?? state.keepScreenOn,
        userName: settings['userName'] ?? state.userName,
        lastRobotIp: settings['lastRobotIp'] ?? state.lastRobotIp,
      );
      
      await _saveToStorage();
      
      await addActivityByType(
        description: 'Configuraciones importadas',
        type: ActivityType.success,
      );
    } catch (e) {
      setError('Error importando configuraciones: $e');
    }
  }

  /**
   * OBTENER ESTADÍSTICAS DE USO
   * ===========================
   */
  Map<String, dynamic> getUsageStats() {
    final activities = state.recentActivities;
    final today = DateTime.now();
    final todayActivities = activities.where((a) =>
        a.timestamp.year == today.year &&
        a.timestamp.month == today.month &&
        a.timestamp.day == today.day).length;
    
    final weekActivities = activities.where((a) =>
        today.difference(a.timestamp).inDays <= 7).length;
    
    final errorCount = activities.where((a) =>
        a.type == ActivityType.error).length;
    
    return {
      'totalActivities': activities.length,
      'todayActivities': todayActivities,
      'weekActivities': weekActivities,
      'errorCount': errorCount,
      'lastActivity': activities.isNotEmpty ? activities.first.timestamp : null,
    };
  }
}
