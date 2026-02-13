import type { Metadata } from "next";
import { Inter, Playfair_Display } from "next/font/google";
import "./globals.css";
import Sidebar from "@/components/Sidebar";
import { Toaster } from 'sonner';

const inter = Inter({ subsets: ["latin"], variable: '--font-inter' });
const playfair = Playfair_Display({ subsets: ["latin"], variable: '--font-playfair' });

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={`${inter.className} ${playfair.variable} flex`} suppressHydrationWarning>
        <Sidebar />
        <main className="flex-1 bg-zinc-950 text-white overflow-hidden">
          {children}
        </main>
        <Toaster position="top-right" theme="dark" richColors />
      </body>
    </html>
  );
}
