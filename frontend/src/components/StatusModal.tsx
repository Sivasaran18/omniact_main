import React, { useState } from 'react';
import { X, Cpu, Mail, Folder, Shield, Wrench, RefreshCw } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { OmniactLogo } from './brand/OmniactLogo';

export const StatusModal: React.FC = () => {
  const { statusModalOpen, setStatusModalOpen, status, refreshStatus } = useApp();
  const [refreshing, setRefreshing] = useState(false);

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      await refreshStatus();
    } finally {
      setTimeout(() => setRefreshing(false), 500);
    }
  };

  if (!statusModalOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-xs animate-in fade-in duration-150">
      <div className="bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] rounded-2xl max-w-lg w-full shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-5 py-4 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between bg-[#F8FAFC] dark:bg-[#1B222B]">
          <div className="flex items-center space-x-2.5">
            <OmniactLogo size="sm" />
            <div>
              <h2 className="text-xs font-bold tracking-[0.12em] text-[#0D1117] dark:text-white uppercase">
                OMNIACT Diagnostics
              </h2>
              <p className="text-[10px] text-[#475569] dark:text-[#B1BDCA]">
                Intelligence Beyond Answers.
              </p>
            </div>
          </div>
          <div className="flex items-center space-x-1.5">
            <button
              onClick={handleRefresh}
              disabled={refreshing}
              className={`p-1.5 rounded-lg text-[#475569] hover:text-[#0D1117] dark:text-[#B1BDCA] dark:hover:text-white hover:bg-black/5 dark:hover:bg-white/5 transition-transform ${
                refreshing ? 'animate-spin' : ''
              }`}
              title="Refresh System Status"
            >
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => setStatusModalOpen(false)}
              className="p-1.5 rounded-lg text-[#475569] hover:text-[#0D1117] dark:text-[#B1BDCA] dark:hover:text-white hover:bg-black/5 dark:hover:bg-white/5"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="p-5 space-y-3.5 max-h-[75vh] overflow-y-auto text-xs">
          {/* Ollama Status */}
          <div className="p-3.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252]">
            <div className="flex items-center justify-between mb-1.5">
              <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2">
                <Cpu className="w-3.5 h-3.5 text-[#2563EB] dark:text-[#3B82F6]" />
                <span>Ollama Engine &amp; Local Model</span>
              </span>
              <span
                className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold ${
                  status?.ollama.connected
                    ? 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-400'
                    : (status?.ollama?.state?.includes('proxy')
                        ? 'bg-amber-500/10 text-amber-700 dark:text-amber-400'
                        : 'bg-rose-500/10 text-rose-700 dark:text-rose-400')
                }`}
              >
                {status?.ollama.connected
                  ? 'Active & Ready'
                  : (status?.ollama?.state?.includes('proxy') ? 'Proxy Blocked (403)' : 'Offline')}
              </span>
            </div>
            <div className="text-[11px] text-[#475569] dark:text-[#B1BDCA] space-y-0.5">
              <p>Model: <span className="font-mono font-medium text-[#0D1117] dark:text-[#F5F7FA]">{status?.ollama.model}</span></p>
              <p>Endpoint: <span className="font-mono text-[#0D1117] dark:text-[#F5F7FA]">{status?.ollama.base_url}</span></p>
              <p>State: <span className="text-[#0D1117] dark:text-[#F5F7FA] font-medium">{status?.ollama.state}</span></p>
            </div>
          </div>

          {/* Google OAuth & Gmail */}
          <div className="p-3.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252]">
            <div className="flex items-center justify-between mb-1.5">
              <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2">
                <Mail className="w-3.5 h-3.5 text-[#2563EB] dark:text-[#3B82F6]" />
                <span>Google Integration (Gmail &amp; Calendar)</span>
              </span>
              <span
                className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold ${
                  status?.google.connected
                    ? 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-400'
                    : 'bg-amber-500/10 text-amber-700 dark:text-amber-400'
                }`}
              >
                {status?.google.connected ? 'OAuth Verified' : 'Not Connected'}
              </span>
            </div>
            <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA] leading-relaxed">
              {status?.google.connected
                ? 'Authorized credentials active with verified scopes for Gmail compose/read and Google Calendar events.'
                : status?.google.error || 'Configure OAuth in .taskpilot_private/google_oauth_client.json'}
            </p>
          </div>

          {/* Workspace Path */}
          <div className="p-3.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252]">
            <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2 mb-1.5">
              <Folder className="w-3.5 h-3.5 text-[#2563EB] dark:text-[#3B82F6]" />
              <span>Workspace Sandbox Directory</span>
            </span>
            <p className="font-mono text-[10.5px] text-[#475569] dark:text-[#B1BDCA] break-all bg-white dark:bg-[#242D38] p-2 rounded-lg border border-[#E2E8F0] dark:border-[#354252]">
              {status?.workspace.path}
            </p>
          </div>

          {/* Tools Registry */}
          <div className="p-3.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252]">
            <div className="flex items-center justify-between mb-2">
              <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2">
                <Wrench className="w-3.5 h-3.5 text-[#2563EB] dark:text-[#3B82F6]" />
                <span>Active Tool Ecosystem</span>
              </span>
              <span className="text-[11px] text-[#475569] dark:text-[#B1BDCA] font-mono font-medium">{status?.tools.count || 0} tools registered</span>
            </div>
            <div className="flex flex-wrap gap-1">
              {status?.tools.available.map((toolName: string) => (
                <span
                  key={toolName}
                  className="px-2 py-0.5 rounded text-[10.5px] font-mono bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] border border-[#E2E8F0] dark:border-[#354252]"
                >
                  {toolName}
                </span>
              ))}
            </div>
          </div>

          {/* Localhost Perimeter */}
          <div className="p-3.5 rounded-xl bg-blue-50/60 dark:bg-blue-600/10 border border-blue-500/20 text-[#0D1117] dark:text-[#F5F7FA] space-y-1">
            <span className="font-semibold text-blue-800 dark:text-blue-300 flex items-center space-x-2">
              <Shield className="w-3.5 h-3.5 text-[#2563EB] dark:text-[#3B82F6]" />
              <span>OMNIACT Security Perimeter</span>
            </span>
            <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA] leading-relaxed">
              Bound to single-user local machine (`{status?.user_id || 'local-demo'}`). File operations strictly sandboxed to workspace boundary. Consequential external writes guarded by verified user authorization.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
