/**
 * ALMACÉN DE ESTADO GLOBAL DEL ROBOT (Zustand Store)
 * ==================================================
 * Gestor de estado centralizado para la aplicación Frontend.
 * Utiliza el patrón Pub/Sub a través de hooks de React para reactividad eficiente.
 * 
 * ESTRUCTURA DEL ESTADO:
 * ----------------------
 * - connection: Estado del WebSocket y latencia.
 * - status: Datos vitales del robot (batería, modo, orientación).
 * - telemetry: Datos ricos de sensores y visión artificial.
 * - system: Métricas de rendimiento de la placa (CPU/RAM).
 * 
 * @module RobotStore
 */

import { create } from 'zustand';

/**
 * Hook principal para acceder al estado del robot.
 * @type {import('zustand').UseBoundStore<import('zustand').StoreApi<RobotState>>}
 */
export const useRobotStore = create((set) => ({
    // -------------------------------------------------------------------------
    // 1. ESTADO DE CONECTIVIDAD
    // -------------------------------------------------------------------------
    // Controla la conexión WebSocket con el backend.
    isConnected: false,     // True si el socket está abierto y autenticado
    isConnecting: false,    // True durante el handshake inicial
    lastError: null,        // Último error de red reportado


    // Estado del robot
    robotStatus: {
        status: 'unknown',
        mode: 'manual', // manual, automatic, demo
        battery: 100,
    },

    // Telemetría
    telemetry: {
        faces: [],
        obstacles: [],
        emotions: [],
        map: null,
    },

    // Métricas de sistema
    systemMetrics: {
        cpu: 0,
        memory: 0,
        disk: 0,
        temperature: 0,
    },

    // Acciones
    setConnected: (status) => set({ isConnected: status }),
    setConnecting: (status) => set({ isConnecting: status }),
    setError: (error) => set({ lastError: error }),

    updateRobotStatus: (status) => set((state) => ({
        robotStatus: { ...state.robotStatus, ...status }
    })),

    updateTelemetry: (data) => set((state) => ({
        telemetry: { ...state.telemetry, ...data }
    })),

    updateSystemMetrics: (metrics) => set({ systemMetrics: metrics }),
}));
