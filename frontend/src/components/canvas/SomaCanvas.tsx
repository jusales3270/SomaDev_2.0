
import { useCallback, useRef, useState, DragEvent } from 'react';
import ReactFlow, {
    MiniMap,
    Controls,
    Background,
    useNodesState,
    useEdgesState,
    addEdge,
    Connection,
    Edge,
    BackgroundVariant,
    ReactFlowProvider,
    ReactFlowInstance,
    Node
} from 'reactflow';
import 'reactflow/dist/style.css';
import CanvasToolbar from './CanvasToolbar';

const initialNodes: Node[] = [
    { id: '1', position: { x: 250, y: 100 }, data: { label: 'Start Component' } },
];

const initialEdges: Edge[] = [];

let id = 0;
const getId = () => `dndnode_${id++}`;

function SomaCanvasContent() {
    const reactFlowWrapper = useRef<HTMLDivElement>(null);
    const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
    const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
    const [reactFlowInstance, setReactFlowInstance] = useState<ReactFlowInstance | null>(null);

    const onConnect = useCallback((params: Edge | Connection) => setEdges((eds) => addEdge(params, eds)), [setEdges]);

    const onDragOver = useCallback((event: DragEvent) => {
        event.preventDefault();
        event.dataTransfer.dropEffect = 'move';
    }, []);

    const onDrop = useCallback(
        (event: DragEvent) => {
            event.preventDefault();

            if (!reactFlowWrapper.current || !reactFlowInstance) {
                return;
            }

            const type = event.dataTransfer.getData('application/reactflow');

            // check if the dropped element is valid
            if (typeof type === 'undefined' || !type) {
                return;
            }

            const position = reactFlowInstance.screenToFlowPosition({
                x: event.clientX,
                y: event.clientY,
            });

            const newNode: Node = {
                id: getId(),
                type,
                position,
                data: { label: `${type} node` },
            };

            setNodes((nds) => nds.concat(newNode));
        },
        [reactFlowInstance, setNodes]
    );

    const handleGenerateExample = useCallback(() => {
        const newNodes: Node[] = [
            {
                id: 'login-screen',
                type: 'default',
                position: { x: 100, y: 100 },
                data: { label: '🔐 Login Screen' },
                style: { background: '#fff', border: '1px solid #777', borderRadius: '8px', width: 150 }
            },
            {
                id: '2fa-screen',
                type: 'default',
                position: { x: 350, y: 100 },
                data: { label: '📱 2FA Verification' },
                style: { background: '#fff', border: '1px solid #777', borderRadius: '8px', width: 150 }
            },
            {
                id: 'dashboard-screen',
                type: 'default',
                position: { x: 600, y: 100 },
                data: { label: '📊 Dashboard' },
                style: { background: '#f0f9ff', border: '2px solid #0070f3', borderRadius: '8px', width: 180 }
            },
        ];

        const newEdges: Edge[] = [
            { id: 'e-login-2fa', source: 'login-screen', target: '2fa-screen', animated: true },
            { id: 'e-2fa-dash', source: '2fa-screen', target: 'dashboard-screen', animated: true },
        ];

        setNodes(newNodes);
        setEdges(newEdges);

        // Fit view after small delay to allow rendering
        setTimeout(() => reactFlowInstance?.fitView({ duration: 800 }), 100);
    }, [reactFlowInstance, setNodes, setEdges]);

    return (
        <div style={{ width: '100vw', height: '100vh' }} className="soma-canvas-container" ref={reactFlowWrapper}>
            <ReactFlow
                nodes={nodes}
                edges={edges}
                onNodesChange={onNodesChange}
                onEdgesChange={onEdgesChange}
                onConnect={onConnect}
                onInit={setReactFlowInstance}
                onDrop={onDrop}
                onDragOver={onDragOver}
                fitView
            >
                <Controls />
                <MiniMap />
                <Background variant={BackgroundVariant.Dots} gap={12} size={1} />
                <CanvasToolbar onGenerateExample={handleGenerateExample} />
            </ReactFlow>
        </div>
    );
}

export default function SomaCanvas() {
    return (
        <ReactFlowProvider>
            <SomaCanvasContent />
        </ReactFlowProvider>
    );
}
