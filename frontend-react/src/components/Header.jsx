import React from 'react';
import { Bot, Wifi } from 'lucide-react';
import clsx from 'clsx';
import { useRobotStore } from '../store/robotStore';

export const Header = () => {
    const { isConnected, robotStatus } = useRobotStore();

    return (
        <header className="h-16 border-b border-slate-700/50 bg-slate-900/80 backdrop-blur-md flex items-center justify-between px-6 sticky top-0 z-50">
            <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center shadow-lg shadow-blue-500/20">
                    <Bot className="w-6 h-6 text-white" />
                </div>
                <div>
                    <h1 className="font-bold text-lg tracking-tight text-white leading-tight">
                        PRUDENCIO <span className="text-blue-500">ROBOT</span>
                    </h1>
                    <p className="text-[10px] font-mono text-slate-400 tracking-wide uppercase">
                        System v2.0 • {robotStatus.mode} Mode
                    </p>
                </div>
            </div>

            <div className="flex items-center gap-4">
                <div className={clsx(
                    "flex items-center gap-2 px-3 py-1.5 rounded-full border text-xs font-medium transition-colors",
                    isConnected
                        ? "border-green-500/30 bg-green-500/10 text-green-400"
                        : "border-red-500/30 bg-red-500/10 text-red-400"
                )}>
                    <Wifi className={clsx("w-3.5 h-3.5", isConnected && "animate-pulse")} />
                    {isConnected ? "SYSTEM ONLINE" : "DISCONNECTED"}
                </div>

                <div className="w-8 h-8 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center">
                    <img src="https://api.dicebear.com/7.x/bottts/svg?seed=Prudencio" alt="Avatar" className="w-6 h-6" />
                </div>
            </div>
        </header>
    );
};
