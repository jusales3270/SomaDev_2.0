
import React from 'react';
import { RotateCcw, Smartphone, Monitor } from 'lucide-react';

interface PreviewFrameProps {
    children: React.ReactNode;
}

export default function PreviewFrame({ children }: PreviewFrameProps) {
    return (
        <div className="flex flex-col h-full bg-gray-100">
            {/* Browser Toolbar Control */}
            <div className="flex items-center justify-between px-4 py-2 bg-white border-b border-gray-200">
                <div className="flex items-center gap-2">
                    <div className="flex gap-1.5">
                        <div className="w-3 h-3 rounded-full bg-red-400" />
                        <div className="w-3 h-3 rounded-full bg-yellow-400" />
                        <div className="w-3 h-3 rounded-full bg-green-400" />
                    </div>
                </div>

                <div className="flex-1 mx-4">
                    <div className="bg-gray-100 rounded-md px-3 py-1 text-xs text-gray-500 text-center font-mono">
                        http://localhost:3000/preview/v1
                    </div>
                </div>

                <div className="flex items-center gap-2 text-gray-400">
                    <button className="p-1 hover:text-gray-600 hover:bg-gray-100 rounded"><Monitor size={16} /></button>
                    <button className="p-1 hover:text-gray-600 hover:bg-gray-100 rounded"><Smartphone size={16} /></button>
                    <div className="w-px h-4 bg-gray-300 mx-1" />
                    <button className="p-1 hover:text-gray-600 hover:bg-gray-100 rounded"><RotateCcw size={16} /></button>
                </div>
            </div>

            {/* Content Area */}
            <div className="flex-1 overflow-auto relative bg-white shadow-inner">
                <div className="absolute inset-0">
                    {children}
                </div>
            </div>
        </div>
    );
}
