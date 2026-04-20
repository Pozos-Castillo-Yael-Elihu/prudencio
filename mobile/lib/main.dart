/*
 * PRUDENCIO ROBOT - APLICACIÓN MÓVIL PRINCIPAL
 * =============================================
 * 
 * Aplicación móvil Flutter para el control integral del robot Prudencio.
 * Proporciona una interfaz intuitiva y profesional para el manejo remoto,
 * monitoreo de telemetría y gestión avanzada del sistema robótico.
 * 
 * CARACTERÍSTICAS PRINCIPALES:
 * ----------------------------
 * - Control remoto completo del robot (movimiento, cámara, brazo)
 * - Monitoreo en tiempo real de sensores y telemetría
 * - Stream de video en vivo desde la cámara del robot
 * - Panel de control de inteligencia artificial
 * - Gestión de flota multirobót
 * - Síntesis de voz y comunicación bidireccional
 * - Dashboard de métricas y análisis de rendimiento
 * - Configuración avanzada del sistema
 * 
 * ARQUITECTURA DE LA APLICACIÓN:
 * ------------------------------
 * - Patrón MVVM con Provider/Riverpod para gestión de estado
 * - Comunicación HTTP y WebSocket con backend
 * - Arquitectura modular con separación de responsabilidades
 * - Componentes reutilizables y personalizables
 * - Tema dark profesional con gradientes
 * - Animaciones fluidas y micro-interacciones
 * 
 * TECNOLOGÍAS UTILIZADAS:
 * -----------------------
 * - Flutter 3.x para UI multiplataforma
 * - Provider/Riverpod para gestión de estado
 * - HTTP/Dio para comunicación con API
 * - WebSocket para datos en tiempo real
 * - SQLite para almacenamiento local
 * - Charts para visualización de datos
 * - Camera API para funciones de video
 * 
 * FUNCIONES DE SEGURIDAD:
 * -----------------------
 * - Autenticación y autorización
 * - Cifrado de comunicaciones
 * - Validación de entrada robusta
 * - Manejo seguro de credenciales
 * - Timeout y recuperación de errores
 * 
 * AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
 * VERSIÓN: 3.0
 * FECHA: Agosto 2025
 * LICENCIA: MIT
 */

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

// Importaciones de pantallas principales
import 'screens/splash_screen.dart';
import 'screens/home_screen.dart';
import 'screens/control_screen.dart';
import 'screens/status_screen.dart';
import 'screens/ai_screen.dart';
import 'screens/camera_screen.dart';
import 'screens/settings_screen.dart';
import 'screens/fleet_screen.dart';
import 'screens/analytics_screen.dart';

// Importaciones de servicios y providers
import 'services/robot_service.dart';
import 'services/websocket_service.dart';
import 'services/notification_service.dart';
import 'providers/app_state_provider.dart';
import 'providers/robot_provider.dart';
import 'providers/theme_provider.dart';

// Importaciones de configuración
import 'config/app_config.dart';
import 'config/theme_config.dart';
import 'utils/constants.dart';

/**
 * FUNCIÓN PRINCIPAL DE LA APLICACIÓN
 * ==================================
 * 
 * Punto de entrada de la aplicación Flutter. Configura el entorno
 * inicial y lanza la aplicación principal con todos los providers
 * y servicios necesarios.
 * 
 * Configuraciones aplicadas:
 * - Orientación de pantalla preferida
 * - Inicialización de servicios globales
 * - Configuración de providers de estado
 * - Establecimiento de tema y localización
 */
void main() async {
  // Asegurar inicialización de Flutter
  WidgetsFlutterBinding.ensureInitialized();
  
  // Configurar orientación de pantalla
  await SystemChrome.setPreferredOrientations([
    DeviceOrientation.portraitUp,
    DeviceOrientation.portraitDown,
    DeviceOrientation.landscapeLeft,
    DeviceOrientation.landscapeRight,
  ]);
  
  // Inicializar SharedPreferences
  final prefs = await SharedPreferences.getInstance();
  
  // Inicializar servicios globales
  await NotificationService.initialize();
  await AppConfig.initialize();
  
  // Configurar barra de estado
  SystemChrome.setSystemUIOverlayStyle(
    const SystemUiOverlayStyle(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: Brightness.light,
      systemNavigationBarColor: Color(0xFF1A1A1A),
    ),
  );
  
  // Lanzar aplicación con providers
  runApp(
    ProviderScope(
      overrides: [
        sharedPreferencesProvider.overrideWithValue(prefs),
      ],
      child: const PrudencioMobileApp(),
    ),
  );
}

/**
 * APLICACIÓN PRINCIPAL PRUDENCIO
 * ==============================
 * 
 * Widget raíz de la aplicación que configura el tema, navegación
 * y estructura general de la aplicación móvil.
 * 
 * Características implementadas:
 * - Tema dark profesional con gradientes
 * - Navegación declarativa con rutas nombradas
 * - Gestión de estado global con Riverpod
 * - Configuración de localización
 * - Manejo de errores global
 */
class PrudencioMobileApp extends ConsumerWidget {
  const PrudencioMobileApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    // Observar configuración de tema
    final themeConfig = ref.watch(themeConfigProvider);
    final appState = ref.watch(appStateProvider);
    
    return MaterialApp(
      title: 'Prudencio Robot Control',
      debugShowCheckedModeBanner: false,
      
      // Configuración de tema
      theme: ThemeConfig.lightTheme,
      darkTheme: ThemeConfig.darkTheme,
      themeMode: themeConfig.isDarkMode ? ThemeMode.dark : ThemeMode.light,
      
      // Configuración de localización
      locale: const Locale('es', 'ES'),
      supportedLocales: const [
        Locale('es', 'ES'),
        Locale('en', 'US'),
      ],
      
      // Pantalla inicial
      home: appState.isFirstLaunch ? const SplashScreen() : const HomeScreen(),
      
      // Rutas de navegación
      routes: {
        AppRoutes.home: (context) => const HomeScreen(),
        AppRoutes.control: (context) => const ControlScreen(),
        AppRoutes.status: (context) => const StatusScreen(),
        AppRoutes.ai: (context) => const AIScreen(),
        AppRoutes.camera: (context) => const CameraScreen(),
        AppRoutes.settings: (context) => const SettingsScreen(),
        AppRoutes.fleet: (context) => const FleetScreen(),
        AppRoutes.analytics: (context) => const AnalyticsScreen(),
      },
      
      // Navegación inicial
      initialRoute: AppRoutes.home,
      
      // Configuración de construcción de rutas
      onGenerateRoute: (RouteSettings settings) {
        switch (settings.name) {
          case AppRoutes.control:
            return _createRoute(const ControlScreen());
          case AppRoutes.status:
            return _createRoute(const StatusScreen());
          case AppRoutes.ai:
            return _createRoute(const AIScreen());
          case AppRoutes.camera:
            return _createRoute(const CameraScreen());
          case AppRoutes.settings:
            return _createRoute(const SettingsScreen());
          case AppRoutes.fleet:
            return _createRoute(const FleetScreen());
          case AppRoutes.analytics:
            return _createRoute(const AnalyticsScreen());
          default:
            return _createRoute(const HomeScreen());
        }
      },
      
      // Builder para manejo de errores
      builder: (context, child) {
        return Consumer(
          builder: (context, ref, _) {
            // Observar estado de conexión
            final robotState = ref.watch(robotStateProvider);
            
            return Scaffold(
              body: child,
              // Mostrar banner de conexión si es necesario
              persistentFooterButtons: robotState.isConnected 
                ? null 
                : [_buildConnectionBanner(context)],
            );
          },
        );
      },
    );
  }
  
  /**
   * CREAR RUTA CON ANIMACIÓN
   * ========================
   * 
   * Crea una ruta personalizada con animación de transición suave
   * para mejorar la experiencia de usuario.
   */
  PageRouteBuilder _createRoute(Widget page) {
    return PageRouteBuilder(
      pageBuilder: (context, animation, secondaryAnimation) => page,
      transitionsBuilder: (context, animation, secondaryAnimation, child) {
        const begin = Offset(1.0, 0.0);
        const end = Offset.zero;
        const curve = Curves.easeInOutCubic;
        
        var tween = Tween(begin: begin, end: end).chain(
          CurveTween(curve: curve),
        );
        
        return SlideTransition(
          position: animation.drive(tween),
          child: child,
        );
      },
      transitionDuration: const Duration(milliseconds: 300),
    );
  }
  
  /**
   * BANNER DE ESTADO DE CONEXIÓN
   * ============================
   * 
   * Widget que muestra el estado de conexión con el robot
   * cuando no hay conectividad establecida.
   */
  Widget _buildConnectionBanner(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 16),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [
            Colors.orange.shade600,
            Colors.red.shade600,
          ],
        ),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const Icon(
            Icons.wifi_off,
            color: Colors.white,
            size: 20,
          ),
          const SizedBox(width: 8),
          Text(
            'Sin conexión con el robot',
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
              color: Colors.white,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }
}
    );
  }
}

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final double iconSize = 54;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Prudencio Mobile'),
        actions: [
          IconButton(
            icon: const Icon(Icons.info_outline),
            tooltip: 'Acerca de',
            onPressed: () {
              showAboutDialog(
                context: context,
                applicationName: 'Prudencio Mobile',
                applicationVersion: '1.0.0',
                applicationIcon: const Icon(Icons.android, size: 40),
                children: [
                  const Text('App de control y monitoreo para el robot Prudencio.\n'
                      'Permite controlar el robot, ver su estado, enviar texto a voz y más.'),
                  const SizedBox(height: 8),
                  const Text('Desarrollado por YoyobubuXD.'),
                ],
              );
            },
          ),
        ],
      ),
      body: Center(
        child: SingleChildScrollView(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Card(
                margin: const EdgeInsets.symmetric(vertical: 18, horizontal: 24),
                child: Padding(
                  padding: const EdgeInsets.all(24.0),
                  child: Column(
                    children: [
                      Image.asset(
                        'assets/images/ieee_robotica.gif',
                        height: 120,
                        fit: BoxFit.contain,
                        errorBuilder: (_, __, ___) => const Icon(Icons.android, size: 100, color: Colors.amber),
                      ),
                      const SizedBox(height: 18),
                      const Text(
                        'Bienvenido a Prudencio Mobile',
                        style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold, color: Colors.amber),
                        textAlign: TextAlign.center,
                      ),
                      const SizedBox(height: 10),
                      const Text(
                        'Controla y monitorea tu robot desde cualquier lugar.\n'
                        'Accede a control manual, estado del sistema, texto a voz y más.',
                        textAlign: TextAlign.center,
                        style: TextStyle(fontSize: 16, color: Colors.white70),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 18,
                runSpacing: 18,
                alignment: WrapAlignment.center,
                children: [
                  _HomeButton(
                    icon: Icons.gamepad,
                    label: 'Control Manual',
                    color: Colors.deepPurple,
                    iconSize: iconSize,
                    onTap: () => Navigator.pushNamed(context, '/control'),
                  ),
                  _HomeButton(
                    icon: Icons.monitor_heart,
                    label: 'Estado del Sistema',
                    color: Colors.amber,
                    iconSize: iconSize,
                    onTap: () => Navigator.pushNamed(context, '/status'),
                  ),
                  _HomeButton(
                    icon: Icons.record_voice_over,
                    label: 'Texto a Voz',
                    color: Colors.orange,
                    iconSize: iconSize,
                    onTap: () => Navigator.pushNamed(context, '/tts'),
                  ),
                  _HomeButton(
                    icon: Icons.settings_suggest,
                    label: 'Modos',
                    color: Colors.green,
                    iconSize: iconSize,
                    onTap: () {
                      showDialog(
                        context: context,
                        builder: (ctx) => AlertDialog(
                          title: const Text('Modos de Navegación'),
                          content: const Text(
                            'Prudencio soporta modos Manual, Automático y Demostración.\n'
                            'Puedes cambiar de modo desde el panel web o la app (próximamente).',
                          ),
                          actions: [
                            TextButton(
                              onPressed: () => Navigator.pop(ctx),
                              child: const Text('Cerrar'),
                            ),
                          ],
                        ),
                      );
                    },
                  ),
                  _HomeButton(
                    icon: Icons.info,
                    label: 'Ayuda',
                    color: Colors.blueGrey,
                    iconSize: iconSize,
                    onTap: () {
                      showDialog(
                        context: context,
                        builder: (ctx) => AlertDialog(
                          title: const Text('Ayuda'),
                          content: const Text(
                            '• Control Manual: Mueve el robot y ajusta la velocidad.\n'
                            '• Estado del Sistema: Consulta CPU, memoria, disco y uptime.\n'
                            '• Texto a Voz: Haz que el robot hable.\n'
                            '• Modos: Cambia entre manual, automático y demo.\n\n'
                            'Para más información consulta la documentación.',
                          ),
                          actions: [
                            TextButton(
                              onPressed: () => Navigator.pop(ctx),
                              child: const Text('Cerrar'),
                            ),
                          ],
                        ),
                      );
                    },
                  ),
                ],
              ),
              const SizedBox(height: 32),
              const Text(
                '© 2024 Prudencio | YoyobubuXD',
                style: TextStyle(color: Colors.white38, fontSize: 13),
              ),
              const SizedBox(height: 8),
            ],
          ),
        ),
      ),
    );
  }
}

class _HomeButton extends StatelessWidget {
  final IconData icon;
  final String label;
  final Color color;
  final double iconSize;
  final VoidCallback onTap;

  const _HomeButton({
    required this.icon,
    required this.label,
    required this.color,
    required this.iconSize,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return ElevatedButton.icon(
      icon: Icon(icon, size: iconSize, color: color),
      label: Padding(
        padding: const EdgeInsets.symmetric(vertical: 8.0, horizontal: 2),
        child: Text(label, style: TextStyle(fontSize: 18, color: color)),
      ),
      style: ElevatedButton.styleFrom(
        backgroundColor: Colors.white,
        foregroundColor: color,
        elevation: 8,
        shadowColor: color.withOpacity(0.4),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
        minimumSize: const Size(180, 60),
        maximumSize: const Size(220, 70),
      ),
      onPressed: onTap,
    );
  }
}
