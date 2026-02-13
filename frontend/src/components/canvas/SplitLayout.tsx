
import React, { useState, useRef, useEffect } from 'react';

interface SplitLayoutProps {
    left: React.ReactNode;
    right: React.ReactNode;
    initialSplit?: number;
}

export default function SplitLayout({ left, right, initialSplit = 50 }: SplitLayoutProps) {
    const [split, setSplit] = useState(initialSplit);
    const containerRef = useRef<HTMLDivElement>(null);
    const isDragging = useRef(false);

    const handleMouseDown = () => {
        isDragging.current = true;
        document.body.style.cursor = 'col-resize';
        document.body.style.userSelect = 'none';
    };

    useEffect(() => {
        const handleMouseMove = (e: MouseEvent) => {
            if (!isDragging.current || !containerRef.current) return;

            const containerRect = containerRef.current.getBoundingClientRect();
            const newSplit = ((e.clientX - containerRect.left) / containerRect.width) * 100;

            // Limit interaction
            if (newSplit > 20 && newSplit < 80) {
                setSplit(newSplit);
            }
        };

        const handleMouseUp = () => {
            isDragging.current = false;
            document.body.style.cursor = 'default';
            document.body.style.userSelect = 'auto';
        };

        document.addEventListener('mousemove', handleMouseMove);
        document.addEventListener('mouseup', handleMouseUp);

        return () => {
            document.removeEventListener('mousemove', handleMouseMove);
            document.removeEventListener('mouseup', handleMouseUp);
        };
    }, []);

    return (
        <div ref={containerRef} className="flex h-full w-full overflow-hidden bg-gray-900">
            {/* Left Pane (Code) */}
            <div style={{ width: `${split}%` }} className="h-full overflow-hidden border-r border-gray-700 bg-gray-950">
                {left}
            </div>

            {/* Resizer Handle */}
            <div
                className="w-1 bg-gray-800 hover:bg-blue-500 cursor-col-resize transition-colors z-10 flex items-center justify-center"
                onMouseDown={handleMouseDown}
            >
                <div className="h-4 w-0.5 bg-gray-500 rounded-full" />
            </div>

            {/* Right Pane (Preview) */}
            <div style={{ width: `${100 - split}%` }} className="h-full overflow-hidden bg-white relative">
                {right}
            </div>
        </div>
    );
}
