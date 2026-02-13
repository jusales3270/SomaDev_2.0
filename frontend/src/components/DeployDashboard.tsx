"use client";

import { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Globe, Server, ShieldCheck, Rocket, RefreshCw, Loader2, Check } from 'lucide-react';
import { toast } from 'sonner';

export default function DeployDashboard({ projectId = "1" }: { projectId?: string }) {
    const [loading, setLoading] = useState(false);
    const [domain, setDomain] = useState("");
    const [vpsData, setVpsData] = useState<any>(null);
    const [deployStep, setDeployStep] = useState<"idle" | "provisioning" | "dns" | "ssl" | "deployed">("idle");

    const runDeployAction = async (action: string, endpoint: string, payload: any) => {
        setLoading(true);
        try {
            const res = await fetch(`http://localhost:8000/api/deploy/${endpoint}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'X-API-Key': 'dev-key' }, // Add auth if needed
                body: JSON.stringify(payload)
            });

            if (!res.ok) throw new Error("Action failed");

            const data = await res.json();
            toast.success(`${action} Success`, { description: data.message || "Operation completed." });
            return data;
        } catch (error) {
            toast.error(`${action} Failed`, { description: String(error) });
            return null;
        } finally {
            setLoading(false);
        }
    };

    const handleProvisionVPS = async () => {
        setDeployStep("provisioning");
        const data = await runDeployAction("Provision VPS", "vps/provision", { project_id: projectId, plan: "premium" });
        if (data) {
            setVpsData(data);
            setDeployStep("dns");
        } else {
            setDeployStep("idle");
        }
    };

    const handleSetupDNS = async () => {
        if (!domain) return toast.error("Please enter a domain");
        const data = await runDeployAction("Setup DNS", "dns/setup", { project_id: projectId, domain });
        if (data) setDeployStep("ssl");
    };

    const handleGenerateSSL = async () => {
        const data = await runDeployAction("Generate SSL", "ssl/generate", { project_id: projectId, domain });
        if (data) setDeployStep("deployed");
    };

    const handleLaunchProduction = async () => {
        const data = await runDeployAction("Launch Production", "production/launch", { project_id: projectId });
        // Handle final success state
    };

    return (
        <Card className="w-full bg-slate-900 border-slate-800 text-slate-200">
            <CardHeader>
                <div className="flex justify-between items-center">
                    <div>
                        <CardTitle className="text-xl flex items-center gap-2">
                            <Rocket className="text-purple-500" />
                            Deploy & Infrastructure
                        </CardTitle>
                        <CardDescription>Manaage Hostinger VPS, Domains, and Production Deployments</CardDescription>
                    </div>
                    {vpsData && (
                        <Badge variant="outline" className="border-green-500/50 text-green-400 bg-green-500/10">
                            VPS ACTIVE: {vpsData.ip}
                        </Badge>
                    )}
                </div>
            </CardHeader>
            <CardContent>
                <Tabs defaultValue="overview" className="w-full">
                    <TabsList className="bg-slate-950 border border-slate-800">
                        <TabsTrigger value="overview">Overview</TabsTrigger>
                        <TabsTrigger value="domain">Domain & DNS</TabsTrigger>
                        <TabsTrigger value="monitoring">Monitoring</TabsTrigger>
                    </TabsList>

                    <TabsContent value="overview" className="space-y-4 mt-4">
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                            {/* VPS Status */}
                            <div className="bg-slate-950 p-4 rounded-lg border border-slate-800 flex flex-col justify-between h-32">
                                <div className="flex justify-between items-start">
                                    <Server className="text-blue-500" />
                                    <Badge variant="secondary">{vpsData ? "Active" : "Not Provisioned"}</Badge>
                                </div>
                                <div>
                                    <p className="text-sm font-medium text-slate-400">Hostinger VPS</p>
                                    <p className="text-2xl font-bold">{vpsData ? "Premium Plan" : "--"}</p>
                                </div>
                            </div>

                            {/* SSL Status */}
                            <div className="bg-slate-950 p-4 rounded-lg border border-slate-800 flex flex-col justify-between h-32">
                                <div className="flex justify-between items-start">
                                    <ShieldCheck className={deployStep === "deployed" ? "text-green-500" : "text-slate-600"} />
                                    <Badge variant="secondary">{deployStep === "deployed" ? "Secure" : "Pending"}</Badge>
                                </div>
                                <div>
                                    <p className="text-sm font-medium text-slate-400">SSL Certificate</p>
                                    <p className="text-2xl font-bold">{domain || "--"}</p>
                                </div>
                            </div>

                            {/* Production URL */}
                            <div className="bg-slate-950 p-4 rounded-lg border border-slate-800 flex flex-col justify-between h-32">
                                <div className="flex justify-between items-start">
                                    <Globe className="text-pink-500" />
                                    <Badge variant="secondary">Production</Badge>
                                </div>
                                <div>
                                    <p className="text-sm font-medium text-slate-400">Live URL</p>
                                    <p className="text-lg font-bold truncate">{domain ? `https://${domain}` : "Not Deployed"}</p>
                                </div>
                            </div>
                        </div>

                        <div className="bg-slate-950/50 p-6 rounded-lg border border-slate-800 flex items-center justify-between">
                            <div>
                                <h3 className="font-semibold text-white mb-1">One-Click Production Launch</h3>
                                <p className="text-sm text-slate-400">Automated pipeline: Build, Dockerize, Push to VPS.</p>
                            </div>
                            <Button
                                size="lg"
                                className="bg-purple-600 hover:bg-purple-500 text-white font-bold px-8 shadow-lg shadow-purple-900/20"
                                onClick={handleProvisionVPS}
                                disabled={loading || !!vpsData}
                            >
                                {loading ? <Loader2 className="animate-spin mr-2" /> : <Rocket className="mr-2" />}
                                {vpsData ? "VPS Provisioned" : "Provision & Deploy"}
                            </Button>
                        </div>
                    </TabsContent>

                    <TabsContent value="domain" className="space-y-4 mt-4">
                        <div className="flex gap-4 items-end">
                            <div className="flex-1 space-y-2">
                                <label className="text-sm font-medium text-slate-300">Custom Domain</label>
                                <Input
                                    placeholder="example.com"
                                    className="bg-slate-950 border-slate-700"
                                    value={domain}
                                    onChange={(e) => setDomain(e.target.value)}
                                />
                            </div>
                            <Button onClick={handleSetupDNS} disabled={loading || !domain} variant="secondary">
                                {loading ? <Loader2 className="animate-spin" /> : "Configure DNS"}
                            </Button>
                            <Button onClick={handleGenerateSSL} disabled={loading || !domain} variant="outline" className="border-slate-700">
                                {loading ? <Loader2 className="animate-spin" /> : "Generate SSL"}
                            </Button>
                        </div>

                        <div className="bg-slate-950 p-4 rounded border border-slate-800 text-sm font-mono text-slate-400">
                            <p className="mb-2 text-slate-500 uppercase text-xs font-bold">Recommended Records</p>
                            <div className="grid grid-cols-3 gap-2 border-b border-slate-800 pb-2 mb-2">
                                <span>Type</span>
                                <span>Name</span>
                                <span>Value</span>
                            </div>
                            <div className="grid grid-cols-3 gap-2 text-slate-300">
                                <span>A</span>
                                <span>@</span>
                                <span>{vpsData?.ip || "Pending Provisioning..."}</span>
                            </div>
                            <div className="grid grid-cols-3 gap-2 text-slate-300 mt-1">
                                <span>CNAME</span>
                                <span>www</span>
                                <span>{domain || "example.com"}</span>
                            </div>
                        </div>
                    </TabsContent>

                    <TabsContent value="monitoring">
                        <div className="flex items-center justify-center h-48 bg-slate-950 rounded border border-slate-800 border-dashed">
                            <div className="text-center text-slate-500">
                                <Activity className="w-10 h-10 mx-auto mb-2 opacity-20" />
                                <p>Real-time monitoring will be available after deployment.</p>
                            </div>
                        </div>
                    </TabsContent>
                </Tabs>
            </CardContent>
        </Card>
    );
}

function Activity(props: any) {
    return (
        <svg
            {...props}
            xmlns="http://www.w3.org/2000/svg"
            width="24"
            height="24"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
        >
            <path d="M22 12h-4l-3 9L9 3l-3 9H2" />
        </svg>
    )
}
