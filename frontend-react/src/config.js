// Detectar si estamos en desarrollo o producción
// En desarrollo, Vite corre en puerto distinto al backend (8000)
// Asumimos backend en localhost:8000 por defecto
const isDev = import.meta.env.DEV;

export const API_BASE_URL = isDev
    ? 'http://localhost:8000/api/v2'
    : `${window.location.protocol}//${window.location.host}/api/v2`;

export const WS_URL = isDev
    ? 'ws://localhost:8000/ws'
    : `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws`;

export const CONFIG = {
    RECONNECT_INTERVAL: 3000,
    HEARTBEAT_INTERVAL: 1000,
};
