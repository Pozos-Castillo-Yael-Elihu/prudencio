import 'package:flutter/material.dart';
import '../services/api_service.dart';

class TTSScreen extends StatefulWidget {
  const TTSScreen({super.key});

  @override
  State<TTSScreen> createState() => _TTSScreenState();
}

class _TTSScreenState extends State<TTSScreen> {
  final ApiService api = ApiService();
  final TextEditingController controller = TextEditingController();
  bool loading = false;
  String? message;
  String? error;

  Future<void> sendTTS() async {
    final text = controller.text.trim();
    if (text.isEmpty) {
      setState(() {
        error = "El texto no puede estar vacío.";
        message = null;
      });
      return;
    }
    setState(() {
      loading = true;
      message = null;
      error = null;
    });
    try {
      await api.sendTTS(text);
      setState(() {
        message = "Texto enviado correctamente al robot.";
        controller.clear();
      });
    } catch (e) {
      setState(() {
        error = "Error al enviar texto: $e";
      });
    } finally {
      setState(() {
        loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Texto a Voz'),
        actions: [
          IconButton(
            icon: const Icon(Icons.help_outline),
            tooltip: 'Ayuda',
            onPressed: () {
              showDialog(
                context: context,
                builder: (ctx) => AlertDialog(
                  title: const Text('Ayuda - Texto a Voz'),
                  content: const Text(
                    'Escribe el texto que quieres que el robot diga en voz alta.\n'
                    'Pulsa "Enviar" para transmitirlo al robot.\n'
                    'El robot reproducirá el mensaje usando su sistema de TTS.',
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
      body: Padding(
        padding: const EdgeInsets.all(24.0),
        child: Column(
          children: [
            TextField(
              controller: controller,
              decoration: const InputDecoration(
                labelText: 'Texto para hablar',
                border: OutlineInputBorder(),
                prefixIcon: Icon(Icons.record_voice_over),
              ),
              minLines: 2,
              maxLines: 4,
              enabled: !loading,
              onSubmitted: (_) => sendTTS(),
            ),
            const SizedBox(height: 16),
            ElevatedButton.icon(
              icon: const Icon(Icons.send),
              label: const Text('Enviar'),
              onPressed: loading ? null : sendTTS,
            ),
            if (loading) ...[
              const SizedBox(height: 16),
              const CircularProgressIndicator(),
            ],
            if (message != null) ...[
              const SizedBox(height: 16),
              Row(
                children: [
                  const Icon(Icons.check_circle, color: Colors.green),
                  const SizedBox(width: 8),
                  Expanded(child: Text(message!, style: const TextStyle(color: Colors.green))),
                  IconButton(
                    icon: const Icon(Icons.close, color: Colors.green),
                    onPressed: () => setState(() => message = null),
                  ),
                ],
              ),
            ],
            if (error != null) ...[
              const SizedBox(height: 16),
              Row(
                children: [
                  const Icon(Icons.error, color: Colors.red),
                  const SizedBox(width: 8),
                  Expanded(child: Text(error!, style: const TextStyle(color: Colors.red))),
                  IconButton(
                    icon: const Icon(Icons.close, color: Colors.red),
                    onPressed: () => setState(() => error = null),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}