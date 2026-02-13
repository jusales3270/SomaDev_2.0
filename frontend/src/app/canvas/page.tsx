
'use client';

import React, { useState, useEffect, useRef } from 'react';
import CodeEditor from '@/components/canvas/CodeEditor';
import PreviewFrame from '@/components/canvas/PreviewFrame';
import EbookReaderDemo from '@/components/demos/EbookReader';
import { Send, Bot, Sparkles, X, Maximize2, Minimize2 } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

const INITIAL_CODE = `// Aguardando geração...`;

const EBOOK_CODE = `import React from 'react';

export default function EbookReader() {
  return (
    <div className="min-h-full bg-[#1a1a1a] text-[#fdfcf8] font-serif p-8 md:p-16 flex flex-col items-center">
       <div className="max-w-2xl w-full bg-[#fdfcf8] text-gray-900 p-12 md:p-20 shadow-2xl relative">
          <div className="absolute top-0 left-0 w-full h-2 bg-[#967b4f]"></div>
          <header className="mb-14 text-center border-b pb-8 border-gray-200">
             <div className="uppercase tracking-[0.3em] text-xs font-sans text-gray-500 mb-4">The Private Collection</div>
             <h1 className="text-5xl md:text-6xl font-playfair font-bold text-[#1a1a1a] mb-4">A Lei do Foco Absoluto</h1>
             <div className="text-[#967b4f] font-sans font-medium">EDIÇÃO DE LUXO</div>
          </header>
          <article className="prose prose-lg prose-stone mx-auto">
             <p className="lead text-lg">Para que consigas visualizar o design e a diagramação "VOGUE" imediatamente.</p>
          </article>
       </div>
    </div>
  );
}`;

interface Message {
    role: 'user' | 'assistant';
    content: string;
}

export default function CanvasPage() {
    const [messages, setMessages] = useState<Message[]>([
        { role: 'assistant', content: 'Olá! Como posso ajudar você a criar interfaces hoje?' }
    ]);
    const [prompt, setPrompt] = useState('');
    const [isGenerating, setIsGenerating] = useState(false);
    const [isArtifactOpen, setIsArtifactOpen] = useState(false);
    const [viewMode, setViewMode] = useState<'code' | 'preview'>('preview');

    // Artifact State
    const [code, setCode] = useState(INITIAL_CODE);
    const [activeComponent, setActiveComponent] = useState<React.ReactNode>(null);

    const messagesEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    };

    useEffect(scrollToBottom, [messages]);

    const handleSendMessage = () => {
        if (!prompt.trim()) return;

        // Add User Message
        const userMsg = prompt;
        setMessages(prev => [...prev, { role: 'user', content: userMsg }]);
        setPrompt('');
        setIsGenerating(true);

        // Simulate AI Response
        setTimeout(() => {
            setIsGenerating(false);

            if (userMsg.toLowerCase().includes('ebook') || userMsg.toLowerCase().includes('vogue')) {
                // Success Case
                setCode(EBOOK_CODE);
                setActiveComponent(<EbookReaderDemo />);
                setMessages(prev => [...prev, { role: 'assistant', content: 'Criei o **Leitor de Ebook - Edição Vogue** para você. Abri o painel ao lado para visualizar o código e o preview.' }]);
                setIsArtifactOpen(true);
                setViewMode('preview');
            } else {
                // Default Case
                setMessages(prev => [...prev, { role: 'assistant', content: `Entendi que você quer algo sobre "${userMsg}", mas meu exemplo atual é focado no "ebook vogue". Tente digitar isso!` }]);
            }
        }, 1200);
    };

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSendMessage();
        }
    }

    return (
        <div className="flex h-screen w-full bg-gray-950 text-white overflow-hidden">

            {/* LEFT: Chat Area */}
            <div className={`flex flex-col transition-all duration-500 ease-in-out ${isArtifactOpen ? 'w-[30%] border-r border-gray-800' : 'w-full max-w-3xl mx-auto'}`}>

                {/* Chat Header */}
                <header className="h-16 flex items-center px-6 border-b border-gray-900">
                    <span className="font-bold text-lg"><span className="text-blue-500">Soma</span>Chat</span>
                </header>

                {/* Messages List */}
                <div className="flex-1 overflow-y-auto p-4 space-y-4">
                    {messages.map((msg, idx) => (
                        <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                            <div className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${msg.role === 'user'
                                ? 'bg-blue-600 text-white'
                                : 'bg-gray-900 text-gray-200 border border-gray-800'
                                }`}>
                                {msg.content}
                            </div>
                        </div>
                    ))}
                    {isGenerating && (
                        <div className="flex justify-start">
                            <div className="bg-gray-900 border border-gray-800 rounded-2xl px-4 py-3 flex items-center gap-2">
                                <Sparkles size={16} className="text-blue-500 animate-spin" />
                                <span className="text-xs text-gray-400">Gerando artefato...</span>
                            </div>
                        </div>
                    )}
                    <div ref={messagesEndRef} />
                </div>

                {/* Input Area */}
                <div className="p-4 border-t border-gray-900 bg-gray-950">
                    <div className={`relative flex items-center bg-gray-900 rounded-xl border transition-colors ${isGenerating ? 'border-blue-500/50' : 'border-gray-800 focus-within:border-gray-700'}`}>
                        <input
                            type="text"
                            value={prompt}
                            onChange={(e) => setPrompt(e.target.value)}
                            onKeyDown={handleKeyDown}
                            placeholder="Descreva o que deseja criar..."
                            className="flex-1 bg-transparent border-none focus:ring-0 text-sm px-4 py-3 text-gray-200 placeholder:text-gray-600 outline-none"
                            disabled={isGenerating}
                        />
                        <button
                            onClick={handleSendMessage}
                            disabled={isGenerating || !prompt}
                            className="mr-2 p-2 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white rounded-lg transition-colors"
                        >
                            <Send size={16} />
                        </button>
                    </div>
                </div>
            </div>

            {/* RIGHT: Artifact Canvas (Sliding Panel) */}
            <AnimatePresence>
                {isArtifactOpen && (
                    <motion.div
                        initial={{ x: '100%', opacity: 0 }}
                        animate={{ x: 0, opacity: 1 }}
                        exit={{ x: '100%', opacity: 0 }}
                        transition={{ type: 'spring', damping: 25, stiffness: 200 }}
                        className="flex-1 flex flex-col h-full bg-gray-900 border-l border-gray-800 shadow-2xl z-20"
                    >
                        {/* Canvas Header */}
                        <div className="h-14 bg-gray-900 border-b border-gray-800 flex items-center justify-between px-4 shrink-0">
                            <div className="flex items-center gap-4">
                                <div className="flex items-center gap-2 text-sm text-gray-400">
                                    <span className="font-mono bg-gray-800 px-2 py-0.5 rounded text-xs text-blue-400">EbookReader.tsx</span>
                                </div>

                                {/* View Mode Toggles */}
                                <div className="flex bg-gray-800 rounded-lg p-1 border border-gray-700">
                                    <button
                                        onClick={() => setViewMode('code')}
                                        className={`px-3 py-1 text-xs font-medium rounded-md transition-all ${viewMode === 'code' ? 'bg-gray-700 text-white shadow-sm' : 'text-gray-400 hover:text-gray-200'}`}
                                    >
                                        Código
                                    </button>
                                    <button
                                        onClick={() => setViewMode('preview')}
                                        className={`px-3 py-1 text-xs font-medium rounded-md transition-all ${viewMode === 'preview' ? 'bg-blue-600 text-white shadow-sm' : 'text-gray-400 hover:text-gray-200'}`}
                                    >
                                        Preview
                                    </button>
                                </div>
                            </div>

                            <div className="flex items-center gap-2">
                                <button onClick={() => setIsArtifactOpen(false)} className="p-1.5 hover:bg-gray-800 rounded-md text-gray-400 hover:text-white transition-colors">
                                    <X size={16} />
                                </button>
                            </div>
                        </div>

                        {/* Main Content Area (Tabbed) */}
                        <div className="flex-1 overflow-hidden relative bg-gray-900">
                            {viewMode === 'preview' ? (
                                <div className="absolute inset-0 z-10 animate-in fade-in duration-300">
                                    <PreviewFrame>{activeComponent}</PreviewFrame>
                                </div>
                            ) : (
                                <div className="absolute inset-0 z-10 animate-in fade-in duration-300">
                                    <CodeEditor code={code} onChange={setCode} />
                                </div>
                            )}
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

        </div>
    );
}
