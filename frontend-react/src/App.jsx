import React, { useEffect } from 'react';
import { Header } from './components/Header';
import { VideoStream } from './components/VideoStream';
import { Controls } from './components/Controls';
import { TelemetryPanel } from './components/TelemetryPanel';
import { useRobotConnection } from './hooks/useRobotConnection';

/**
 * COMPONENTE ROOT PRINCIPAL
 * =========================
 * 
 * Punto de entrada de la aplicación React que estructura el layout principal.
 * Integra paneles de telemetría, streaming de video y controles manuales
 * en una interfaz responsive y moderna.
 * 
 * Características:
 * - 🎨 Diseño Dark Mode con gradientes de pizarra (Slate).
 * - 📱 Grid responsive (Mobile/Desktop).
 * - 🔌 Inicialización centralizada de WebSockets (useRobotConnection).
 */
function App() {
  // Inicializar conexión WebSocket global y listeners
  useRobotConnection();

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-900 to-slate-800 text-slate-100 font-sans selection:bg-blue-500/30">
      <Header />

      <main className="container mx-auto p-4 lg:p-6 space-y-6">
        {/* Top Section: Telemetry */}
        <TelemetryPanel />

        {/* Main Grid: Video & Controls */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column: Video Stream (2/3 width) */}
          <div className="lg:col-span-2 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-white flex items-center gap-2">
                <span className="w-1.5 h-6 bg-blue-500 rounded-full" />
                Live Camera Feed
              </h2>
            </div>
            <VideoStream />
          </div>

          {/* Right Column: Controls (1/3 width) */}
          <div className="space-y-4">
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <span className="w-1.5 h-6 bg-purple-500 rounded-full" />
              Manual Control
            </h2>
            <Controls className="h-full sticky top-24" />
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
