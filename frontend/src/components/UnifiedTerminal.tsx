"use client";

import { useEffect, useState, useRef } from 'react';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Terminal, Activity, AlertCircle, CheckCircle2 } from 'lucide-react';
import { cn } from '@/lib/utils';

// Types
interface LogEntry {
    id: number;
    agent: string;
    message: string;
    level: 'info' | 'warning' | 'error' | 'success';
    timestamp: string;
}

export default function UnifiedTerminal() {
    const [logs, setLogs] = useState<LogEntry[]>([]);
    const [isConnected, setIsConnected] = useState(true);
    const scrollRef = useRef<HTMLDivElement>(null);

    // Poll logs (in a real app, use WebSockets)
    useEffect(() => {
        const fetchLogs = async () => {
            try {
                const res = await fetch('http://localhost:8000/logs?limit=50');
                if (res.ok) {
                    const data = await res.json();
                    // Map backend logs to frontend format if needed
                    // Assuming backend returns matching structure
                    setLogs(data);
                }
            } catch (error) {
                console.error("Failed to fetch logs", error);
                setIsConnected(false);
            }
        };

        fetchLogs();
        const interval = setInterval(fetchLogs, 2000);
        return () => clearInterval(interval);
    }, []);

    // Auto-scroll
    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [logs]);

    return (
        <Card className="w-full bg-slate-950 border-slate-800 text-slate-300 font-mono text-sm shadow-2xl h-[400px] flex flex-col">
            <CardHeader className="py-2 px-4 border-b border-slate-800 flex flex-row items-center justify-between bg-slate-950/50">
                <div className="flex items-center gap-2">
                    <Terminal className="w-4 h-4 text-emerald-500" />
                    <span className="font-semibold text-slate-100">SomaDev v3.0 Terminal</span>
                </div>
                <div className="flex items-center gap-3">
                    <Badge variant="outline" className={cn("text-xs", isConnected ? "border-emerald-500/50 text-emerald-400" : "border-red-500/50 text-red-400")}>
                        {isConnected ? "CONNECTED" : "OFFLINE"}
                    </Badge>
                    <span className="text-xs text-slate-500">Live Stream</span>
                </div>
            </CardHeader>
            <CardContent className="p-0 flex-1 overflow-hidden relative">
                <div
                    ref={scrollRef}
                    className="h-full overflow-y-auto p-4 space-y-1 scrollbar-thin scrollbar-thumb-slate-700 scrollbar-track-transparent"
                >
                    {logs.length === 0 && (
                        <div className="text-center text-slate-600 mt-10 italic">
                            Waiting for system logs...
                        </div>
                    )}

                    {logs.map((log, i) => (
                        <div key={log.id || i} className="flex gap-3 group hover:bg-slate-900/50 p-0.5 rounded transition-colors break-words">
                            <span className="text-slate-600 shrink-0 select-none w-20 text-xs">
                                {new Date(log.timestamp).toLocaleTimeString()}
                            </span>
                            <span className={cn(
                                "font-bold shrink-0 w-24 text-xs uppercase",
                                getAgentColor(log.agent)
                            )}>
                                [{log.agent}]
                            </span>
                            <span className={cn(
                                "flex-1",
                                getLevelColor(log.level)
                            )}>
                                {log.message}
                            </span>
                        </div>
                    ))}
                </div>

                {/* Scanline Effect */}
                <div className="absolute inset-0 pointer-events-none bg-[linear-gradient(rgba(18,16,16,0)_50%,rgba(0,0,0,0.25)_50%),linear-gradient(90deg,rgba(255,0,0,0.06),rgba(0,255,0,0.02),rgba(0,0,255,0.06))] z-10 bg-[length:100%_2px,3px_100%] opacity-20" />
            </CardContent>
        </Card>
    );
}

function getAgentColor(agent: string) {
    if (!agent) return "text-slate-400";
    const colors: Record<string, string> = {
        SomaOrchestrator: "text-purple-400",
        SomaHost: "text-cyan-400",
        SomaOps: "text-orange-400",
        SomaBack: "text-blue-400",
        SomaFront: "text-pink-400",
        SomaQA: "text-red-400",
        System: "text-slate-400"
    };
    return colors[agent] || "text-slate-400";
}

function getLevelColor(level: string) {
    switch (level) {
        case "error": return "text-red-500 font-bold";
        case "warning": return "text-yellow-400";
        case "success": return "text-emerald-400";
        default: return "text-slate-300";
    }
}
