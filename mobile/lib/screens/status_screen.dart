import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../models/robot_status.dart';

class StatusScreen extends StatefulWidget {
  const StatusScreen({super.key});

  @override
  State<StatusScreen> createState() => _StatusScreenState();
}

class _StatusScreenState extends State<StatusScreen> {
  final ApiService api = ApiService();
  RobotStatus? status;
  bool loading = true;
  String? error;

  @override
  void initState() {
    super.initState();
    fetchStatus();
  }

  Future<void> fetchStatus() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final s = await api.getSystemStatus();
      setState(() {
        status = s;
        loading = false;
      });
    } catch (e) {
      setState(() {
        error = e.toString();
        loading = false;
      });
    }
  }

  String formatUptime(int seconds) {
    final d = seconds ~/ (3600 * 24);
    final h = (seconds % (3600 * 24)) ~/ 3600;
    final m = (seconds % 3600) ~/ 60;
    final s = seconds % 60;
    return "${d}d ${h}h ${m}m ${s}s";
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Estado del Sistema'),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            tooltip: 'Actualizar',
            onPressed: loading ? null : fetchStatus,
          ),
          IconButton(
            icon: const Icon(Icons.help_outline),
            tooltip: 'Ayuda',
            onPressed: () {
              showDialog(
                context: context,
                builder: (ctx) => AlertDialog(
                  title: const Text('Ayuda - Estado del Sistema'),
                  content: const Text(
                    'Aquí puedes ver el estado actual del robot:\n'
                    '• CPU: Porcentaje de uso del procesador\n'
                    '• Memoria: Porcentaje de uso de RAM\n'
                    '• Disco: Porcentaje de uso de almacenamiento\n'
                    '• Uptime: Tiempo encendido\n'
                    '• Hostname: Nombre del sistema\n\n'
                    'Pulsa el botón de actualizar para refrescar los datos.',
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
      body: loading
          ? const Center(child: CircularProgressIndicator())
          : error != null
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24.0),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        const Icon(Icons.error_outline, color: Colors.red, size: 48),
                        const SizedBox(height: 16),
                        Text(
                          'Error al obtener el estado del sistema.',
                          style: const TextStyle(color: Colors.red, fontSize: 18),
                          textAlign: TextAlign.center,
                        ),
                        const SizedBox(height: 8),
                        Text(
                          error!,
                          style: const TextStyle(color: Colors.white70),
                          textAlign: TextAlign.center,
                        ),
                        const SizedBox(height: 16),
                        ElevatedButton.icon(
                          icon: const Icon(Icons.refresh),
                          label: const Text('Reintentar'),
                          onPressed: fetchStatus,
                        ),
                      ],
                    ),
                  ),
                )
              : Padding(
                  padding: const EdgeInsets.all(24.0),
                  child: Card(
                    elevation: 6,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
                    color: Colors.deepPurple.shade900.withOpacity(0.8),
                    child: Padding(
                      padding: const EdgeInsets.all(24.0),
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              const Icon(Icons.memory, color: Colors.amber, size: 32),
                              const SizedBox(width: 10),
                              Text(
                                'CPU: ${status!.cpuUsage.toStringAsFixed(1)}%',
                                style: const TextStyle(fontSize: 18, color: Colors.white),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                          Row(
                            children: [
                              const Icon(Icons.sd_storage, color: Colors.lightBlueAccent, size: 32),
                              const SizedBox(width: 10),
                              Text(
                                'Memoria: ${status!.memoryUsage.toStringAsFixed(1)}%',
                                style: const TextStyle(fontSize: 18, color: Colors.white),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                          Row(
                            children: [
                              const Icon(Icons.save, color: Colors.greenAccent, size: 32),
                              const SizedBox(width: 10),
                              Text(
                                'Disco: ${status!.diskUsage.toStringAsFixed(1)}%',
                                style: const TextStyle(fontSize: 18, color: Colors.white),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                          Row(
                            children: [
                              const Icon(Icons.timer, color: Colors.orange, size: 32),
                              const SizedBox(width: 10),
                              Text(
                                'Uptime: ${formatUptime(status!.uptimeSeconds)}',
                                style: const TextStyle(fontSize: 18, color: Colors.white),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                          Row(
                            children: [
                              const Icon(Icons.computer, color: Colors.purpleAccent, size: 32),
                              const SizedBox(width: 10),
                              Text(
                                'Hostname: ${status!.hostname}',
                                style: const TextStyle(fontSize: 18, color: Colors.white),
                              ),
                            ],
                          ),
                          const SizedBox(height: 24),
                          Align(
                            alignment: Alignment.centerRight,
                            child: ElevatedButton.icon(
                              icon: const Icon(Icons.refresh),
                              label: const Text('Actualizar'),
                              onPressed: loading ? null : fetchStatus,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
    );
  }
}