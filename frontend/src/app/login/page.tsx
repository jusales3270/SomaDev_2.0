'use client';

import { useEffect } from 'react';
import { Auth } from '@supabase/auth-ui-react';
import { ThemeSupa } from '@supabase/auth-ui-shared';
import { supabase } from '@/lib/supabaseClient';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/context/AuthContext';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';

export default function LoginPage() {
    const { session, loading } = useAuth();
    const router = useRouter();

    useEffect(() => {
        if (!loading && session) {
            router.push('/');
        }
    }, [session, loading, router]);

    if (loading) {
        return (
            <div className="flex items-center justify-center min-h-screen bg-gray-50 dark:bg-gray-950">
                <div className="text-gray-500">Loading auth...</div>
            </div>
        );
    }

    // If already logged in, show nothing while redirect happens
    if (session) return null;

    return (
        <div className="flex items-center justify-center min-h-screen bg-gray-50 dark:bg-gray-950 p-4">
            <Card className="w-full max-w-md shadow-xl border-gray-200 dark:border-gray-800">
                <CardHeader className="text-center">
                    <CardTitle className="text-2xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">
                        SomaDev AIOS
                    </CardTitle>
                    <CardDescription>
                        Enter your credentials to access your secure workspace.
                    </CardDescription>
                </CardHeader>
                <CardContent>
                    <Auth
                        supabaseClient={supabase}
                        appearance={{
                            theme: ThemeSupa,
                            variables: {
                                default: {
                                    colors: {
                                        brand: '#4F46E5',
                                        brandAccent: '#4338ca',
                                    }
                                }
                            }
                        }}
                        providers={['github', 'google']}
                        theme="dark" // or light based on preference, maybe dynamic later
                        redirectTo={`${typeof window !== 'undefined' ? window.location.origin : ''}/auth/callback`}
                    />
                </CardContent>
            </Card>
        </div>
    );
}
