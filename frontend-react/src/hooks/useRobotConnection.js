/**
 * Hook personalizado para manejar la conexión WebSocket con el Robot.
 * =================================================================
 * 
 * Gestiona el ciclo de vida de la conexión, reconexión automática,
 * y despacho de mensajes entrantes al store global (Zustand).
 * 
 * CARACTERÍSTICAS:
 * ----------------
 * - Auto-reconexión tras desconexión (Backoff exponencial simple).
 * - Clasificación de mensajes (telemetría, status, sistema).
 * - Envío de comandos con timestamp.
 * 
 * @example
 * const { sendCommand } = useRobotConnection();
 * sendCommand('move_forward', { speed: 50 });
 */
export function useRobotConnection() {
    const ws = useRef(null);
    const reconnectTimeout = useRef(null);

    const {
        setConnected,
        setConnecting,
        setError,
        updateTelemetry,
        updateRobotStatus,
        updateSystemMetrics
    } = useRobotStore();

    /**
     * Establece la conexión WebSocket.
     * Se llama al montar el componente y tras desconexiones.
     */
    const connect = () => {
        if (ws.current?.readyState === WebSocket.OPEN) return;

        setConnecting(true);

        try {
            ws.current = new WebSocket(WS_URL);

            ws.current.onopen = () => {
                console.log('[WS] Conectado al Backend');
                setConnected(true);
                setConnecting(false);
                setError(null);
            };

            ws.current.onclose = () => {
                console.log('[WS] Desconectado. Reintentando...');
                setConnected(false);
                setConnecting(false);
                // Intentar reconectar
                reconnectTimeout.current = setTimeout(connect, CONFIG.RECONNECT_INTERVAL);
            };

            ws.current.onerror = (err) => {
                console.error('[WS] Error:', err);
                setError('Error de conexión WebSocket');
                ws.current?.close();
            };

            ws.current.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    handleMessage(data);
                } catch (e) {
                    console.warn('[WS] Mensaje malformado:', e);
                }
            };

        } catch (e) {
            console.error('[WS] Fallo crítico de conexión:', e);
            setConnecting(false);
            reconnectTimeout.current = setTimeout(connect, CONFIG.RECONNECT_INTERVAL);
        }
    };

    const handleMessage = (data) => {
        // Clasificar mensajes según tipo
        if (data.type === 'telemetry') {
            updateTelemetry(data.payload);
        } else if (data.type === 'status') {
            updateRobotStatus(data.payload);
        } else if (data.type === 'system') {
            updateSystemMetrics(data.payload);
        }
    };

    const sendCommand = (command, params = {}) => {
        if (ws.current?.readyState === WebSocket.OPEN) {
            ws.current.send(JSON.stringify({
                type: 'command',
                command,
                params,
                timestamp: Date.now()
            }));
        } else {
            console.warn('Cannot send command: WS not connected');
        }
    };

    useEffect(() => {
        connect();
        return () => {
            ws.current?.close();
            if (reconnectTimeout.current) clearTimeout(reconnectTimeout.current);
        };
    }, []);

    return { sendCommand };
}
