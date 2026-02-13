
import React from 'react';

// Demo content for the Ebook Reader
export default function EbookReaderDemo() {
    return (
        <div className="min-h-full bg-[#1a1a1a] text-[#fdfcf8] font-serif p-8 md:p-16 flex flex-col items-center">
            <div className="max-w-2xl w-full bg-[#fdfcf8] text-gray-900 p-12 md:p-20 shadow-2xl relative animate-in fade-in duration-1000 slide-in-from-bottom-5">

                <div className="absolute top-0 left-0 w-full h-2 bg-[#967b4f]"></div>

                <header className="mb-14 text-center border-b pb-8 border-gray-200">
                    <div className="uppercase tracking-[0.3em] text-xs font-sans text-gray-500 mb-4">The Private Collection</div>
                    <h1 className="text-5xl md:text-6xl font-playfair font-bold text-[#1a1a1a] mb-4">
                        A Lei do Foco Absoluto
                    </h1>
                    <div className="text-[#967b4f] font-sans font-medium">EDIÇÃO DE LUXO</div>
                </header>

                <article className="prose prose-lg prose-stone mx-auto">
                    <p className="lead first-letter:text-5xl first-letter:font-playfair first-letter:font-bold first-letter:float-left first-letter:mr-3 first-letter:mt-[-5px]">
                        Para que consigas visualizar o design e a diagramação "VOGUE" imediatamente, desenvolvi esta aplicação de leitura personalizada. O foco não é apenas uma habilidade, é uma estética de vida.
                    </p>
                    <p>
                        Este formato permite-te navegar pelas páginas com a estética exata que solicitaste: fontes serifadas de alto contraste, espaços em branco generosos, paleta de cores bronze e carvão.
                    </p>
                    <blockquote className="border-l-4 border-[#967b4f] pl-4 italic my-8 text-xl text-gray-700">
                        "Um manifesto para engenheiros da realidade."
                    </blockquote>
                    <p>
                        Continuamos a carregar o restante do conteúdo conforme navegas, para garantir que nada seja resumido ou perdido. A experiência de leitura deve ser tão imersiva quanto o conteúdo em si.
                    </p>
                </article>

                <footer className="mt-20 pt-8 border-t border-gray-200 flex justify-between items-center font-sans text-xs text-gray-400 uppercase tracking-widest">
                    <span>Página 1 de 140</span>
                    <div className="flex gap-4">
                        <button className="hover:text-[#967b4f] transition-colors">Anterior</button>
                        <button className="hover:text-[#967b4f] transition-colors">Próxima</button>
                    </div>
                </footer>

            </div>
        </div>
    );
}
