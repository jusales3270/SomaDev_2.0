
import React from 'react';
import Editor from 'react-simple-code-editor';
import { highlight, languages } from 'prismjs';
import 'prismjs/components/prism-clike';
import 'prismjs/components/prism-javascript';
import 'prismjs/components/prism-typescript';
import 'prismjs/components/prism-markup'; // for xml/html tags
import 'prismjs/components/prism-jsx';
import 'prismjs/components/prism-tsx'; // for tsx
import 'prismjs/themes/prism-dark.css'; // or any theme you like

interface CodeEditorProps {
    code: string;
    onChange: (code: string) => void;
}

export default function CodeEditor({ code, onChange }: CodeEditorProps) {
    return (
        <div className="h-full w-full overflow-auto font-mono text-sm bg-gray-950 text-gray-200">
            <style jsx global>{`
           /* Custom Prism Overrides for darker theme integration */
           code[class*="language-"], pre[class*="language-"] {
             text-shadow: none !important;
             font-family: 'JetBrains Mono', monospace !important;
           }
        `}</style>
            <Editor
                value={code}
                onValueChange={onChange}
                highlight={code => highlight(code, languages.tsx || languages.js, 'tsx')}
                padding={20}
                style={{
                    fontFamily: '"JetBrains Mono", "Fira Code", monospace',
                    fontSize: 14,
                    minHeight: '100%'
                }}
                className="min-h-full"
            />
        </div>
    );
}
