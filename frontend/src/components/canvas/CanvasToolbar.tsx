
import { Square, Type, Image as ImageIcon, Box, Sparkles } from 'lucide-react';

interface CanvasToolbarProps {
    onGenerateExample: () => void;
}

export default function CanvasToolbar({ onGenerateExample }: CanvasToolbarProps) {
    const onDragStart = (event: React.DragEvent, nodeType: string) => {
        event.dataTransfer.setData('application/reactflow', nodeType);
        event.dataTransfer.effectAllowed = 'move';
    };

    return (
        <aside className="absolute left-4 top-4 z-10 flex flex-col gap-2 bg-white/90 p-2 rounded-lg shadow-lg border border-gray-200 backdrop-blur-sm">
            <div className="text-xs font-semibold text-gray-500 mb-1 px-1">Ferramentas</div>

            <div
                className="p-2 hover:bg-gray-100 rounded cursor-grab active:cursor-grabbing flex flex-col items-center gap-1 min-w-[60px]"
                onDragStart={(event) => onDragStart(event, 'input')}
                draggable
            >
                <Type size={20} className="text-blue-500" />
                <span className="text-[10px] text-gray-600">Input</span>
            </div>

            <div
                className="p-2 hover:bg-gray-100 rounded cursor-grab active:cursor-grabbing flex flex-col items-center gap-1 min-w-[60px]"
                onDragStart={(event) => onDragStart(event, 'default')}
                draggable
            >
                <Square size={20} className="text-green-500" />
                <span className="text-[10px] text-gray-600">Bloco</span>
            </div>

            <div
                className="p-2 hover:bg-gray-100 rounded cursor-grab active:cursor-grabbing flex flex-col items-center gap-1 min-w-[60px]"
                onDragStart={(event) => onDragStart(event, 'image')}
                draggable
            >
                <ImageIcon size={20} className="text-purple-500" />
                <span className="text-[10px] text-gray-600">Imagem</span>
            </div>

            <div
                className="p-2 hover:bg-gray-100 rounded cursor-grab active:cursor-grabbing flex flex-col items-center gap-1 min-w-[60px]"
                onDragStart={(event) => onDragStart(event, 'component')}
                draggable
            >
                <Box size={20} className="text-orange-500" />
                <span className="text-[10px] text-gray-600">Comp.</span>
            </div>
        </aside>
    );
}
