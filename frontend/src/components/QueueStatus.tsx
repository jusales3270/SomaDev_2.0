'use client';

import React, { useEffect, useState } from 'react';
import { useWebSocket } from '@/hooks/useWebSocket';
import { Card, CardContent } from '@/components/ui/card';
import { Loader2, CheckCircle, Clock } from 'lucide-react';
import { Progress } from "@/components/ui/progress"

interface QueueData {
    active_tasks: number;
    queued_tasks: number;
    dlq_tasks: number;
    position?: number; // Estimated position logic could be added
    status?: string; // Overall system status
}

export function QueueStatus() {
    const { socket, isConnected, lastMessage } = useWebSocket({
        url: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
    });
    const [queueData, setQueueData] = useState<QueueData | null>(null);

    useEffect(() => {
        if (lastMessage && lastMessage.type === 'QUEUE_UPDATE') {
            setQueueData(lastMessage.payload);
        }
    }, [lastMessage]);

    if (!isConnected) return null; // Don't show if offline (or show offline badge)

    // Simple derivation for display
    const totalLoad = (queueData?.queued_tasks || 0) + (queueData?.active_tasks || 0);
    const isBusy = totalLoad > 0;

    return (
        <Card className="fixed bottom-4 right-4 w-80 shadow-lg border-t-4 border-indigo-500 z-50 bg-white dark:bg-gray-900">
            <CardContent className="p-4">
                <div className="flex items-center justify-between mb-2">
                    <h3 className="font-semibold text-sm flex items-center gap-2">
                        <span className={`h-2 w-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`}></span>
                        AIOS Control Tower
                    </h3>
                    <span className="text-xs text-gray-500">{isConnected ? 'Live' : 'Offline'}</span>
                </div>

                {isBusy ? (
                    <div className="space-y-3">
                        <div className="flex items-center gap-2 text-sm text-blue-600">
                            <Loader2 className="h-4 w-4 animate-spin" />
                            <span>Processing Tasks...</span>
                        </div>

                        <div className="grid grid-cols-2 gap-2 text-xs text-gray-600 dark:text-gray-400">
                            <div className="bg-gray-100 dark:bg-gray-800 p-2 rounded">
                                <span className="block font-bold text-lg">{queueData?.active_tasks}</span>
                                Active Agents
                            </div>
                            <div className="bg-gray-100 dark:bg-gray-800 p-2 rounded">
                                <span className="block font-bold text-lg">{queueData?.queued_tasks}</span>
                                In Queue
                            </div>
                        </div>

                        {/* Fake Progress based on load - just visual candy really */}
                        <Progress value={queueData?.active_tasks ? 60 : 10} className="h-1" />
                    </div>
                ) : (
                    <div className="flex items-center gap-2 text-sm text-green-600 mt-2">
                        <CheckCircle className="h-4 w-4" />
                        <span>System Ready. Queue Empty.</span>
                    </div>
                )}

                {queueData?.dlq_tasks ? (
                    <div className="mt-2 text-xs text-red-500 flex items-center gap-1 border-t pt-2">
                        <span className="font-bold">⚠️ {queueData.dlq_tasks}</span> Failed Tasks (DLQ)
                    </div>
                ) : null}

            </CardContent>
        </Card>
    );
}
