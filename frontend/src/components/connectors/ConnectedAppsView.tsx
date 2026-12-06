import React, { useEffect, useState } from 'react';
import {
  Plug,
  Check,
  X,
  RefreshCw,
  HardDrive,
  FileText,
  Table,
  Github,
  BookOpen,
  MessageSquare,
  Cpu,
  Mail,
  Calendar,
  ExternalLink,
  ShieldCheck,
  ShieldAlert,
  AlertCircle,
  Eye,
  EyeOff,
  History,
  Lock,
  ChevronDown,
  ChevronUp,
  Terminal,
  Globe,
  Sparkles,
  Info,
} from 'lucide-react';
import { api } from '../../api/client';
import { ConnectorItem, ConnectorAuditLog, ConnectorTestResult } from '../../types';
import { useApp } from '../../context/AppContext';

type CategoryFilter = 'all' | 'google' | 'developer' | 'team' | 'mcp';

export const ConnectedAppsView: React.FC = () => {
  const { refreshStatus } = useApp();
  const [connectors, setConnectors] = useState<ConnectorItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeFilter, setActiveFilter] = useState<CategoryFilter>('all');
  const [selectedProvider, setSelectedProvider] = useState<ConnectorItem | null>(null);
  const [modalOpen, setModalOpen] = useState(false);

  // Form input states
  const [configValue, setConfigValue] = useState('');
  const [githubUsername, setGithubUsername] = useState('');
  const [mcpServerName, setMcpServerName] = useState('reference-mcp');
  const [mcpTransport, setMcpTransport] = useState<'stdio' | 'http'>('stdio');
  const [mcpCommand, setMcpCommand] = useState('python3');
  const [mcpArgs, setMcpArgs] = useState('tests/reference_mcp_server.py');
  const [showSecret, setShowSecret] = useState(false);
  const [connecting, setConnecting] = useState(false);
  const [connectError, setConnectError] = useState<string | null>(null);
  const [connectSuccess, setConnectSuccess] = useState<string | null>(null);
  const [showAdvancedGoogleToken, setShowAdvancedGoogleToken] = useState(false);

  // Google OAuth specific live state
  const [googleOAuthStatus, setGoogleOAuthStatus] = useState<any>(null);
  const [googleAuthorizing, setGoogleAuthorizing] = useState(false);
  const [googleAuthMessage, setGoogleAuthMessage] = useState<string | null>(null);

  // Inline Disconnect Confirmation state
  const [confirmDisconnectId, setConfirmDisconnectId] = useState<string | null>(null);

  // Test Results per provider
  const [testResults, setTestResults] = useState<Record<string, { testing: boolean; result?: ConnectorTestResult }>>({});

  // Audit trail state
  const [showAuditTrail, setShowAuditTrail] = useState(false);
  const [auditLogs, setAuditLogs] = useState<ConnectorAuditLog[]>([]);
  const [loadingLogs, setLoadingLogs] = useState(false);

  const fetchConnectors = async () => {
    setLoading(true);
    try {
      const res = await api.getConnectors();
      if (res.ok) {
        setConnectors(res.connectors);
      }
    } catch (err) {
      console.error('Failed to load connectors:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchGoogleOAuthStatus = async () => {
    try {
      const res = await api.getGoogleOAuthStatus();
      setGoogleOAuthStatus(res);
    } catch (err) {
      console.warn('Failed to load Google OAuth status:', err);
    }
  };

  const fetchAuditLogs = async () => {
    setLoadingLogs(true);
    try {
      const res = await api.getConnectorAuditLogs(undefined, 40);
      if (res.ok) {
        setAuditLogs(res.logs);
      }
    } catch (err) {
      console.error('Failed to fetch connector audit logs:', err);
    } finally {
      setLoadingLogs(false);
    }
  };

  useEffect(() => {
    fetchConnectors();
    fetchGoogleOAuthStatus();
  }, []);

  useEffect(() => {
    if (showAuditTrail) {
      fetchAuditLogs();
    }
  }, [showAuditTrail]);

  const handleTestConnection = async (providerId: string) => {
    setTestResults(prev => ({
      ...prev,
      [providerId]: { testing: true },
    }));

    try {
      const res = await api.testConnector(providerId);
      setTestResults(prev => ({
        ...prev,
        [providerId]: { testing: false, result: res },
      }));

      // Refresh connector badges
      await fetchConnectors();
      await refreshStatus();

      // Clear successful banner after 8s
      setTimeout(() => {
        setTestResults(prev => {
          const next = { ...prev };
          if (next[providerId]?.result?.ok) {
            delete next[providerId];
          }
          return next;
        });
      }, 8000);
    } catch (err: any) {
      setTestResults(prev => ({
        ...prev,
        [providerId]: {
          testing: false,
          result: {
            ok: false,
            error: err.message || 'Connection test failed.',
          },
        },
      }));
    }
  };

  const handleOpenConnect = async (connector: ConnectorItem) => {
    setSelectedProvider(connector);
    setConfigValue('');
    setConnectError(null);
    setConnectSuccess(null);
    setShowSecret(false);
    setShowAdvancedGoogleToken(false);
    setGoogleAuthMessage(null);
    setGoogleAuthorizing(false);

    if (['gmail', 'google_calendar', 'google_drive', 'google_docs', 'google_sheets'].includes(connector.provider_id)) {
      await fetchGoogleOAuthStatus();
    } else if (connector.provider_id === 'mcp') {
      setMcpServerName('reference-mcp');
      setMcpTransport('stdio');
      setMcpCommand('python3');
      setMcpArgs('tests/reference_mcp_server.py');
    }

    setModalOpen(true);
  };

  const handleDisconnect = async (providerId: string) => {
    try {
      await api.disconnectConnector(providerId);
      setConfirmDisconnectId(null);
      await fetchConnectors();
      await refreshStatus();
      if (showAuditTrail) fetchAuditLogs();
    } catch (err: any) {
      setConnectError(`Disconnect failed: ${err.message || 'Unknown error'}`);
    }
  };

  const handleGoogleAuthorize = async () => {
    setGoogleAuthorizing(true);
    setGoogleAuthMessage('Opening Google consent screen in your default browser. Please approve requested permissions...');
    setConnectError(null);

    try {
      const res = await api.authorizeGoogleWorkspace(true);
      if (res && res.ok) {
        setGoogleAuthMessage(`Authorization succeeded! Account: ${res.account} (${res.total_granted} scopes granted).`);
        setConnectSuccess('Google Workspace permissions updated and verified!');
        await fetchConnectors();
        await fetchGoogleOAuthStatus();
        await refreshStatus();
        if (showAuditTrail) fetchAuditLogs();
        setTimeout(() => {
          setModalOpen(false);
        }, 1500);
      } else {
        setConnectError(res?.error || 'Google authorization could not be completed.');
      }
    } catch (err: any) {
      setConnectError(`Authorization error: ${err.message || 'Google consent flow was cancelled or failed.'}`);
    } finally {
      setGoogleAuthorizing(false);
    }
  };

  const handleSaveConnection = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProvider) return;

    setConnecting(true);
    setConnectError(null);
    setConnectSuccess(null);

    try {
      let payload: Record<string, any> = {};
      const pid = selectedProvider.provider_id;

      if (['gmail', 'google_calendar', 'google_drive', 'google_docs', 'google_sheets'].includes(pid)) {
        if (!configValue.trim()) {
          // Trigger Google Desktop loopback OAuth flow
          await handleGoogleAuthorize();
          return;
        }
        payload = { token: configValue.trim() };
      } else if (pid === 'github') {
        if (!configValue.trim()) {
          if (selectedProvider.connected) {
            setModalOpen(false);
            return;
          }
          throw new Error('GitHub Personal Access Token is required.');
        }
        payload = { token: configValue.trim(), username: githubUsername.trim() || undefined };
      } else if (pid === 'notion') {
        if (!configValue.trim()) throw new Error('Notion Internal Integration Secret is required.');
        payload = { token: configValue.trim() };
      } else if (pid === 'slack') {
        if (!configValue.trim()) throw new Error('Slack Bot User OAuth Token (xoxb-...) is required.');
        payload = { token: configValue.trim() };
      } else if (pid === 'mcp') {
        if (mcpTransport === 'stdio') {
          if (!mcpCommand.trim()) throw new Error('Executable command is required (e.g. python3).');
          const argsArray = mcpArgs.trim() ? mcpArgs.split(/\s+/).filter(Boolean) : [];
          payload = {
            server_name: mcpServerName.trim() || 'reference-mcp',
            transport: 'stdio',
            command: mcpCommand.trim(),
            args: argsArray,
          };
        } else {
          if (!configValue.trim()) throw new Error('HTTPS server URL is required for remote MCP.');
          payload = {
            server_name: mcpServerName.trim() || 'remote-mcp',
            transport: 'http',
            url: configValue.trim(),
          };
        }
      }

      const res = await api.connectConnector(pid, payload);
      if (res.ok) {
        setConnectSuccess('Connection verified and credentials securely saved!');
        await fetchConnectors();
        await refreshStatus();
        if (showAuditTrail) fetchAuditLogs();
        setTimeout(() => {
          setModalOpen(false);
        }, 1200);
      } else {
        setConnectError('Connection check failed. Verify your token or credentials.');
      }
    } catch (err: any) {
      setConnectError(err.message || 'Connection failed.');
    } finally {
      setConnecting(false);
    }
  };

  const getProviderIcon = (id: string) => {
    switch (id) {
      case 'gmail':
        return <Mail className="w-5 h-5 text-red-500" />;
      case 'google_calendar':
        return <Calendar className="w-5 h-5 text-blue-500" />;
      case 'google_drive':
        return <HardDrive className="w-5 h-5 text-amber-500" />;
      case 'google_docs':
        return <FileText className="w-5 h-5 text-blue-600" />;
      case 'google_sheets':
        return <Table className="w-5 h-5 text-emerald-600" />;
      case 'github':
        return <Github className="w-5 h-5 text-[#0D1117] dark:text-[#F5F7FA]" />;
      case 'notion':
        return <BookOpen className="w-5 h-5 text-[#0D1117] dark:text-[#F5F7FA]" />;
      case 'slack':
        return <MessageSquare className="w-5 h-5 text-purple-600" />;
      case 'mcp':
        return <Cpu className="w-5 h-5 text-cyan-600" />;
      default:
        return <Plug className="w-5 h-5 text-[#2563EB]" />;
    }
  };

  const filteredConnectors = connectors.filter(c => {
    if (activeFilter === 'google') {
      return ['gmail', 'google_calendar', 'google_drive', 'google_docs', 'google_sheets'].includes(c.provider_id);
    }
    if (activeFilter === 'developer') {
      return c.provider_id === 'github';
    }
    if (activeFilter === 'team') {
      return ['notion', 'slack'].includes(c.provider_id);
    }
    if (activeFilter === 'mcp') {
      return c.provider_id === 'mcp';
    }
    return true;
  });

  const connectedCount = connectors.filter(c => c.connected).length;

  return (
    <div className="flex-1 flex flex-col h-full bg-[#F8FAFC] dark:bg-[#1B222B] overflow-hidden">
      {/* Header Toolbar */}
      <div className="px-6 py-4 border-b border-[#E2E8F0] dark:border-[#354252] flex flex-wrap items-center justify-between gap-3 bg-white/80 dark:bg-[#242D38]/80 backdrop-blur-md">
        <div>
          <div className="flex items-center space-x-2.5">
            <div className="w-7 h-7 rounded-lg bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 flex items-center justify-center">
              <Plug className="w-4 h-4" />
            </div>
            <h2 className="text-sm font-semibold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2">
              <span>Connected Applications &amp; Ecosystem</span>
            </h2>
            <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10.5px] font-medium bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border border-emerald-500/20">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 mr-1.5 animate-pulse" />
              {connectedCount} of {connectors.length} Active
            </span>
          </div>
          <p className="text-[11.5px] text-[#6B7280] dark:text-[#B1BDCA] mt-0.5 ml-9.5">
            Universal modular connectors with local-first security, least-privilege OAuth scopes, and Model Context Protocol (MCP).
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={() => setShowAuditTrail(!showAuditTrail)}
            className={`inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-xl text-xs font-medium border transition-colors ${
              showAuditTrail
                ? 'bg-[#0D1117] text-white border-[#18191B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)]'
                : 'bg-white dark:bg-[#242D38] text-[#4B5563] dark:text-[#B1BDCA] border-[#E2E8F0] dark:border-[#354252] hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24]'
            }`}
          >
            <History className="w-3.5 h-3.5" />
            <span>Audit Trail</span>
          </button>

          <button
            onClick={fetchConnectors}
            disabled={loading}
            className="p-2 rounded-xl text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] border border-[#E2E8F0] dark:border-[#354252] transition-colors"
            title="Refresh Connectors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Category Tabs */}
      <div className="px-6 py-2.5 border-b border-[#E2E8F0] dark:border-[#354252] bg-white/40 dark:bg-[#242D38]/40 flex items-center space-x-2 text-xs overflow-x-auto">
        <button
          onClick={() => setActiveFilter('all')}
          className={`px-3 py-1 rounded-lg font-medium transition-colors ${
            activeFilter === 'all'
              ? 'bg-[#0D1117] text-white dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] shadow-2xs'
              : 'text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24]'
          }`}
        >
          All Providers ({connectors.length})
        </button>
        <button
          onClick={() => setActiveFilter('google')}
          className={`px-3 py-1 rounded-lg font-medium transition-colors ${
            activeFilter === 'google'
              ? 'bg-[#0D1117] text-white dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] shadow-2xs'
              : 'text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24]'
          }`}
        >
          Google Workspace (5)
        </button>
        <button
          onClick={() => setActiveFilter('developer')}
          className={`px-3 py-1 rounded-lg font-medium transition-colors ${
            activeFilter === 'developer'
              ? 'bg-[#0D1117] text-white dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] shadow-2xs'
              : 'text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24]'
          }`}
        >
          Developer (1)
        </button>
        <button
          onClick={() => setActiveFilter('team')}
          className={`px-3 py-1 rounded-lg font-medium transition-colors ${
            activeFilter === 'team'
              ? 'bg-[#0D1117] text-white dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] shadow-2xs'
              : 'text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24]'
          }`}
        >
          Knowledge &amp; Team (2)
        </button>
        <button
          onClick={() => setActiveFilter('mcp')}
          className={`px-3 py-1 rounded-lg font-medium transition-colors ${
            activeFilter === 'mcp'
              ? 'bg-[#0D1117] text-white dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] shadow-2xs'
              : 'text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24]'
          }`}
        >
          Ecosystem &amp; MCP (1)
        </button>
      </div>

      {/* Main View Area: Cards Grid & Collapsible Audit Trail */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {/* Connector Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredConnectors.map(connector => {
            const testState = testResults[connector.provider_id];
            const isConfirmingDisconnect = confirmDisconnectId === connector.provider_id;

            return (
              <div
                key={connector.provider_id}
                className="flex flex-col justify-between p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle hover:border-[#D1D5DB] dark:hover:border-[#374151] transition-all"
              >
                {/* Card Top: Icon, Titles & Status */}
                <div>
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex items-center space-x-3">
                      <div className="w-10 h-10 rounded-xl bg-[#F1F5F9] dark:bg-[#2E3A48] flex items-center justify-center border border-[#E2E8F0] dark:border-[#354252] shadow-2xs">
                        {getProviderIcon(connector.provider_id)}
                      </div>
                      <div>
                        <h3 className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA]">
                          {connector.name}
                        </h3>
                        <span className="text-[10px] uppercase tracking-wider text-[#9CA3AF] font-medium font-mono">
                          {connector.category.replace('_', ' ')}
                        </span>
                      </div>
                    </div>

                    {/* Status Badge */}
                    {connector.connected ? (
                      <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10.5px] font-medium bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border border-emerald-500/20">
                        <Check className="w-3 h-3 mr-1" />
                        Connected
                      </span>
                    ) : connector.status_state === 'checking' ? (
                      <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10.5px] font-medium bg-blue-500/10 text-blue-700 dark:text-blue-400 border border-blue-500/20">
                        <RefreshCw className="w-3 h-3 mr-1 animate-spin" />
                        Checking
                      </span>
                    ) : connector.status_state === 'token_expired' ? (
                      <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10.5px] font-medium bg-rose-500/10 text-rose-700 dark:text-rose-400 border border-rose-500/20">
                        <AlertCircle className="w-3 h-3 mr-1" />
                        Expired
                      </span>
                    ) : connector.status_state === 'invalid_credentials' ? (
                      <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10.5px] font-medium bg-rose-500/10 text-rose-700 dark:text-rose-400 border border-rose-500/20">
                        <AlertCircle className="w-3 h-3 mr-1" />
                        Invalid Credentials
                      </span>
                    ) : connector.status_state === 'missing_permission' ? (
                      <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10.5px] font-medium bg-amber-500/10 text-amber-700 dark:text-amber-400 border border-amber-500/20">
                        <ShieldAlert className="w-3 h-3 mr-1" />
                        Permission Needed
                      </span>
                    ) : connector.status_state === 'reconnect_required' ? (
                      <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10.5px] font-medium bg-amber-500/10 text-amber-700 dark:text-amber-400 border border-amber-500/20">
                        <AlertCircle className="w-3 h-3 mr-1" />
                        Reconnect Required
                      </span>
                    ) : connector.status_state === 'connection_failed' || connector.status_state === 'error' || (connector.error && !['not_configured', 'missing_permission'].includes(connector.status_state || '')) ? (
                      <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10.5px] font-medium bg-rose-500/10 text-rose-700 dark:text-rose-400 border border-rose-500/20">
                        <AlertCircle className="w-3 h-3 mr-1" />
                        Failed
                      </span>
                    ) : (
                      <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10.5px] font-medium bg-[#F1F5F9] dark:bg-[#2E3A48] text-[#6B7280] dark:text-[#B1BDCA] border border-[#E2E8F0] dark:border-[#354252]">
                        Setup Required
                      </span>
                    )}
                  </div>

                  {/* Connected Account Display */}
                  {connector.account && (
                    <div className="mb-2.5 px-2.5 py-1 rounded-lg bg-[#F1F5F9] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] flex items-center space-x-1.5 text-[11px] text-[#4B5563] dark:text-[#B1BDCA]">
                      <ShieldCheck className="w-3 h-3 text-emerald-600 dark:text-emerald-400" />
                      <span className="font-mono truncate">{connector.account}</span>
                    </div>
                  )}

                  {/* Description */}
                  <p className="text-[11.5px] text-[#6B7280] dark:text-[#B1BDCA] leading-relaxed mb-3">
                    {connector.description}
                  </p>

                  {/* Capabilities Tags */}
                  {connector.capabilities && connector.capabilities.length > 0 && (
                    <div className="mb-4">
                      <div className="text-[10px] uppercase font-semibold tracking-wider text-[#9CA3AF] mb-1.5 font-mono">
                        Active Capabilities
                      </div>
                      <div className="flex flex-wrap gap-1">
                        {connector.capabilities.slice(0, 4).map((cap, idx) => (
                          <span
                            key={idx}
                            className="px-2 py-0.5 rounded-md text-[10px] font-mono bg-[#F1F5F9] dark:bg-[#2E3A48] text-[#4B5563] dark:text-[#B1BDCA] border border-[#E2E8F0] dark:border-[#354252]"
                          >
                            {cap.replace(/_/g, ' ')}
                          </span>
                        ))}
                        {connector.capabilities.length > 4 && (
                          <span className="px-1.5 py-0.5 rounded-md text-[10px] text-[#9CA3AF] font-mono">
                            +{connector.capabilities.length - 4} more
                          </span>
                        )}
                      </div>
                    </div>
                  )}
                </div>

                {/* Card Bottom: Test Result & Action Buttons */}
                <div className="pt-3 border-t border-[#F4F4F2] dark:border-[#354252] space-y-2">
                  {/* Inline Disconnect Confirmation */}
                  {isConfirmingDisconnect && (
                    <div className="p-2.5 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/50 text-xs space-y-2">
                      <div className="font-medium text-rose-800 dark:text-rose-200">
                        Disconnect {connector.name}?
                      </div>
                      <div className="flex items-center space-x-2">
                        <button
                          onClick={() => handleDisconnect(connector.provider_id)}
                          className="px-2.5 py-1 rounded-lg bg-rose-600 hover:bg-rose-700 text-white font-medium text-[11px] transition-colors"
                        >
                          Confirm Disconnect
                        </button>
                        <button
                          onClick={() => setConfirmDisconnectId(null)}
                          className="px-2 py-1 rounded-lg text-[#6B7280] dark:text-[#B1BDCA] hover:bg-black/5 dark:hover:bg-white/5 text-[11px] transition-colors"
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Test Feedback Pill if any */}
                  {testState && !isConfirmingDisconnect && (
                    <div
                      className={`px-2.5 py-1.5 rounded-xl text-[11px] flex flex-col space-y-1 ${
                        testState.testing
                          ? 'bg-blue-500/10 text-blue-700 dark:text-blue-300 border border-blue-500/20'
                          : testState.result?.ok
                          ? 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border border-emerald-500/20'
                          : 'bg-rose-500/10 text-rose-700 dark:text-rose-300 border border-rose-500/20'
                      }`}
                    >
                      <div className="flex items-center justify-between font-medium">
                        <span>
                          {testState.testing
                            ? 'Testing live connection...'
                            : testState.result?.ok
                            ? 'Connection Live Verified'
                            : testState.result?.error || 'Verification Failed'}
                        </span>
                        {testState.testing && <RefreshCw className="w-3 h-3 animate-spin" />}
                      </div>

                      {testState.result?.ok && (
                        <div className="text-[10.5px] space-y-0.5 text-emerald-800 dark:text-emerald-300">
                          {testState.result.account && <div>Account: {testState.result.account}</div>}
                          {testState.result.authorized_repositories && (
                            <div>
                              Repos ({testState.result.repository_count}): {testState.result.authorized_repositories.slice(0, 3).join(', ')}
                            </div>
                          )}
                          {testState.result.accessible_channels && (
                            <div>
                              Channels ({testState.result.channel_count}): {testState.result.accessible_channels.slice(0, 3).join(', ')}
                            </div>
                          )}
                          {testState.result.accessible_pages && (
                            <div>
                              Pages ({testState.result.accessible_pages_count}): {testState.result.accessible_pages.slice(0, 2).join(', ')}
                            </div>
                          )}
                          {testState.result.total_tools !== undefined && (
                            <div>Discovered Tools: {testState.result.total_tools} tools ready</div>
                          )}
                        </div>
                      )}
                    </div>
                  )}

                  {!isConfirmingDisconnect && (
                    <div className="flex items-center space-x-2">
                      {connector.connected ? (
                        <>
                          <button
                            onClick={() => handleTestConnection(connector.provider_id)}
                            disabled={testState?.testing}
                            className="flex-1 py-1.5 px-3 rounded-xl text-xs font-medium bg-[#F1F5F9] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] hover:bg-[#F1F5F9] dark:hover:bg-[#232630] border border-[#E2E8F0] dark:border-[#354252] transition-colors"
                          >
                            Test Connection
                          </button>
                          <button
                            onClick={() => setConfirmDisconnectId(connector.provider_id)}
                            className="py-1.5 px-3 rounded-xl text-xs font-medium text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-950/30 transition-colors"
                          >
                            Disconnect
                          </button>
                        </>
                      ) : connector.status_state === 'missing_permission' ? (
                        <button
                          onClick={() => handleOpenConnect(connector)}
                          className="w-full py-1.5 px-3 rounded-xl text-xs font-medium bg-amber-500 hover:bg-amber-600 text-white transition-colors flex items-center justify-center space-x-1 shadow-xs"
                        >
                          <ShieldAlert className="w-3.5 h-3.5 mr-1" />
                          <span>Authorize Scope</span>
                        </button>
                      ) : (
                        <button
                          onClick={() => handleOpenConnect(connector)}
                          className="w-full py-1.5 px-3 rounded-xl text-xs font-medium bg-[#0D1117] dark:bg-white text-white dark:text-[#0D1117] hover:bg-black dark:hover:bg-zinc-100 transition-colors shadow-xs"
                        >
                          Connect &amp; Configure
                        </button>
                      )}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* Audit Trail Drawer / Table */}
        {showAuditTrail && (
          <div className="mt-8 p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-1.5">
                  <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                  <span>Connector Activity Audit Trail</span>
                </h3>
                <p className="text-[11px] text-[#6B7280] dark:text-[#B1BDCA]">
                  Tamper-evident logs of all third-party API actions. Secrets and tokens are automatically redacted.
                </p>
              </div>

              <button
                onClick={fetchAuditLogs}
                disabled={loadingLogs}
                className="px-2.5 py-1 text-xs rounded-lg border border-[#E2E8F0] dark:border-[#354252] text-[#4B5563] dark:text-[#B1BDCA] hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors"
              >
                Refresh Logs
              </button>
            </div>

            {loadingLogs ? (
              <div className="py-8 flex justify-center items-center space-x-2 text-xs text-[#9CA3AF]">
                <RefreshCw className="w-4 h-4 animate-spin text-[#2563EB]" />
                <span>Loading audit trail...</span>
              </div>
            ) : auditLogs.length === 0 ? (
              <div className="py-6 text-center text-xs text-[#9CA3AF]">
                No connector actions recorded yet.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs font-mono">
                  <thead>
                    <tr className="border-b border-[#E2E8F0] dark:border-[#354252] text-[#9CA3AF] text-[10.5px]">
                      <th className="pb-2 font-medium">Timestamp</th>
                      <th className="pb-2 font-medium">Provider</th>
                      <th className="pb-2 font-medium">Action</th>
                      <th className="pb-2 font-medium">Target</th>
                      <th className="pb-2 font-medium">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#F4F4F2] dark:divide-[#1A1D24]">
                    {auditLogs.map(log => (
                      <tr key={log.id} className="hover:bg-[#F8FAFC] dark:hover:bg-[#1A1D24]/50 transition-colors">
                        <td className="py-2.5 text-[#6B7280] dark:text-[#B1BDCA]">{new Date(log.created_at).toLocaleTimeString()}</td>
                        <td className="py-2.5 font-semibold text-[#0D1117] dark:text-[#F5F7FA]">{log.provider}</td>
                        <td className="py-2.5 text-blue-600 dark:text-blue-400">{log.action}</td>
                        <td className="py-2.5 text-[#6B7280] dark:text-[#B1BDCA] truncate max-w-xs">{log.target || '—'}</td>
                        <td className="py-2.5">
                          <span
                            className={`px-1.5 py-0.5 rounded text-[10px] ${
                              log.status === 'success'
                                ? 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border border-emerald-500/20'
                                : 'bg-rose-500/10 text-rose-700 dark:text-rose-400 border border-rose-500/20'
                            }`}
                          >
                            {log.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Connection Modal */}
      {modalOpen && selectedProvider && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-150">
            {/* Modal Header */}
            <div className="px-6 py-4 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between bg-[#F8FAFC] dark:bg-[#242D38]">
              <div className="flex items-center space-x-3">
                <div className="w-9 h-9 rounded-xl bg-white dark:bg-[#242D38] flex items-center justify-center border border-[#E2E8F0] dark:border-[#354252] shadow-2xs">
                  {getProviderIcon(selectedProvider.provider_id)}
                </div>
                <div>
                  <h3 className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA]">
                    Connect {selectedProvider.name}
                  </h3>
                  <span className="text-[10.5px] text-[#6B7280] dark:text-[#B1BDCA] font-mono">
                    Provider ID: {selectedProvider.provider_id}
                  </span>
                </div>
              </div>

              <button
                onClick={() => setModalOpen(false)}
                className="p-1 rounded-lg text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Modal Form */}
            <form onSubmit={handleSaveConnection} className="p-6 space-y-4">
              {/* Notification Banners */}
              {connectError && (
                <div className="p-3 rounded-xl text-xs bg-rose-500/10 text-rose-700 dark:text-rose-300 border border-rose-500/20 flex items-start space-x-2">
                  <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
                  <span>{connectError}</span>
                </div>
              )}

              {connectSuccess && (
                <div className="p-3 rounded-xl text-xs bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border border-emerald-500/20 flex items-start space-x-2">
                  <Check className="w-4 h-4 mt-0.5 shrink-0" />
                  <span>{connectSuccess}</span>
                </div>
              )}

              {/* ------------------------------------------------------------- */}
              {/* 1. GOOGLE WORKSPACE (Drive, Docs, Sheets, Gmail, Calendar) */}
              {/* ------------------------------------------------------------- */}
              {['gmail', 'google_calendar', 'google_drive', 'google_docs', 'google_sheets'].includes(selectedProvider.provider_id) && (
                <div className="space-y-3.5">
                  <div className="p-3.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-xs text-[#4B5563] dark:text-[#B1BDCA] space-y-2.5">
                    <div className="flex items-center justify-between">
                      <div className="font-semibold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-1.5">
                        <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                        <span>Google Workspace Unified OAuth</span>
                      </div>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded-md bg-[#F1F5F9] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] text-[#6B7280]">
                        Desktop App Client
                      </span>
                    </div>

                    <div className="text-[11.5px] leading-relaxed">
                      {googleOAuthStatus?.token_present ? (
                        <div>
                          Linked Account:{' '}
                          <span className="font-semibold text-emerald-700 dark:text-emerald-400 font-mono">
                            {googleOAuthStatus.account || 'Google Workspace Account'}
                          </span>
                        </div>
                      ) : (
                        <div>No Google Workspace account currently linked.</div>
                      )}
                    </div>

                    {/* Required Scope for this specific service */}
                    <div className="p-2.5 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] space-y-1">
                      <div className="text-[10.5px] uppercase font-semibold text-[#9CA3AF] tracking-wider font-mono">
                        Required Permission Scope:
                      </div>
                      <div className="font-mono text-[11px] text-blue-600 dark:text-blue-400 break-all">
                        {selectedProvider.required_scopes?.[0] || 'Required OAuth Scope'}
                      </div>
                      <div className="text-[10.5px] text-[#6B7280] dark:text-[#B1BDCA] pt-0.5">
                        {selectedProvider.status_state === 'missing_permission' ? (
                          <span className="text-amber-700 dark:text-amber-400 font-medium">
                            ⚠️ This permission has not yet been granted. Authorize below to enable {selectedProvider.name}.
                          </span>
                        ) : selectedProvider.connected ? (
                          <span className="text-emerald-700 dark:text-emerald-400 font-medium">
                            ✓ This permission is already authorized and verified.
                          </span>
                        ) : (
                          <span>Connect your Google account to grant this capability.</span>
                        )}
                      </div>
                    </div>

                    {/* One-Click Authorize Button */}
                    <div className="pt-1">
                      <button
                        type="button"
                        onClick={handleGoogleAuthorize}
                        disabled={googleAuthorizing}
                        className="w-full py-2.5 px-4 rounded-xl font-medium text-xs bg-emerald-600 hover:bg-emerald-700 text-white shadow-xs flex items-center justify-center space-x-2 transition disabled:opacity-50"
                      >
                        {googleAuthorizing ? (
                          <>
                            <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                            <span>Awaiting Google Authorization...</span>
                          </>
                        ) : (
                          <>
                            <Sparkles className="w-3.5 h-3.5" />
                            <span>
                              {selectedProvider.status_state === 'missing_permission'
                                ? 'Authorize & Expand Google Permissions'
                                : 'Authorize with Google'}
                            </span>
                          </>
                        )}
                      </button>
                    </div>

                    {googleAuthMessage && (
                      <div className="p-2 text-[11px] font-mono text-center text-blue-700 dark:text-blue-300 bg-blue-500/10 border border-blue-500/20 rounded-lg">
                        {googleAuthMessage}
                      </div>
                    )}
                  </div>

                  {/* Prerequisites Guide */}
                  <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/20 text-[11px] text-amber-900 dark:text-amber-200 space-y-1.5">
                    <div className="font-semibold flex items-center space-x-1.5">
                      <Info className="w-3.5 h-3.5 text-amber-600" />
                      <span>Google Cloud Console Prerequisites</span>
                    </div>
                    <ul className="list-disc pl-4 space-y-0.5 text-[10.5px]">
                      <li>Enable APIs: Gmail, Calendar, Drive, Docs, and Sheets.</li>
                      <li>In OAuth Consent Screen: Add your Google email under <strong>Test Users</strong>.</li>
                      <li>Desktop Client JSON is stored at <code className="font-mono bg-amber-500/20 px-1 py-0.2 rounded">.taskpilot_private/google_oauth_client.json</code>.</li>
                    </ul>
                  </div>

                  {/* Collapsible Advanced Custom Token */}
                  <div className="pt-1">
                    <button
                      type="button"
                      onClick={() => setShowAdvancedGoogleToken(!showAdvancedGoogleToken)}
                      className="text-[11px] text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white flex items-center space-x-1 transition-colors"
                    >
                      <span>Advanced: Enter custom OAuth Bearer Token</span>
                      {showAdvancedGoogleToken ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                    </button>

                    {showAdvancedGoogleToken && (
                      <div className="mt-2 space-y-1">
                        <input
                          type={showSecret ? 'text' : 'password'}
                          value={configValue}
                          onChange={e => setConfigValue(e.target.value)}
                          placeholder="Optional Bearer Token (e.g. ya29....)"
                          className="w-full px-3 py-2 text-xs font-mono rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                        />
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* ------------------------------------------------------------- */}
              {/* 2. GITHUB */}
              {/* ------------------------------------------------------------- */}
              {selectedProvider.provider_id === 'github' && (
                <div className="space-y-3.5">
                  {selectedProvider.connected && (
                    <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-between text-xs text-emerald-800 dark:text-emerald-300">
                      <div className="flex items-center space-x-2.5">
                        <Check className="w-4 h-4 text-emerald-600 shrink-0" />
                        <div>
                          <div className="font-semibold text-emerald-900 dark:text-emerald-200">Currently Connected &amp; Active</div>
                          <div className="font-mono text-[11px] text-emerald-700 dark:text-emerald-400 mt-0.5">
                            {selectedProvider.account || 'Configured GitHub PAT'}
                          </div>
                        </div>
                      </div>
                      <span className="text-[10.5px] font-medium px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-800 dark:text-emerald-200 border border-emerald-500/30">
                        Connected
                      </span>
                    </div>
                  )}

                  <div className="p-3.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-xs text-[#4B5563] dark:text-[#B1BDCA] space-y-2">
                    <div className="font-semibold text-[#0D1117] dark:text-[#F5F7FA] flex items-center justify-between">
                      <span className="flex items-center space-x-1.5">
                        <Github className="w-4 h-4 text-[#0D1117] dark:text-[#F5F7FA]" />
                        <span>Fine-Grained Personal Access Token (Recommended)</span>
                      </span>
                      <a
                        href="https://github.com/settings/tokens?type=beta"
                        target="_blank"
                        rel="noreferrer"
                        className="text-[11px] text-blue-600 dark:text-blue-400 hover:underline flex items-center space-x-1"
                      >
                        <span>Create Token</span>
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    </div>
                    <p className="text-[11px] text-[#6B7280] dark:text-[#B1BDCA] leading-relaxed">
                      Generate a fine-grained token with minimum required permissions:
                    </p>
                    <ul className="list-disc pl-4 space-y-0.5 text-[10.5px] text-[#6B7280] dark:text-[#B1BDCA]">
                      <li><strong>Repository Access:</strong> "Only select repositories" (recommended)</li>
                      <li><strong>Contents:</strong> Read-only (to inspect codebase &amp; files)</li>
                      <li><strong>Issues &amp; Pull Requests:</strong> Read &amp; write only if managing issues/PRs</li>
                    </ul>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA] mb-1">
                      {selectedProvider.connected
                        ? 'Update Personal Access Token (Leave empty to keep current)'
                        : 'Personal Access Token'}
                    </label>
                    <div className="relative">
                      <input
                        type={showSecret ? 'text' : 'password'}
                        value={configValue}
                        onChange={e => setConfigValue(e.target.value)}
                        placeholder={selectedProvider.connected ? '•••••••••••••••• (Leave blank to keep active token)' : 'github_pat_... or ghp_...'}
                        className="w-full px-3 py-2 text-xs font-mono rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500 pr-10"
                        required={!selectedProvider.connected}
                      />
                      <button
                        type="button"
                        onClick={() => setShowSecret(!showSecret)}
                        className="absolute right-2.5 top-2.5 text-[#9CA3AF] hover:text-[#0D1117] dark:hover:text-white"
                      >
                        {showSecret ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                      </button>
                    </div>
                  </div>
                </div>
              )}

              {/* ------------------------------------------------------------- */}
              {/* 3. NOTION */}
              {/* ------------------------------------------------------------- */}
              {selectedProvider.provider_id === 'notion' && (
                <div className="space-y-3.5">
                  <div className="p-3.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-xs text-[#4B5563] dark:text-[#B1BDCA] space-y-2">
                    <div className="font-semibold text-[#0D1117] dark:text-[#F5F7FA] flex items-center justify-between">
                      <span className="flex items-center space-x-1.5">
                        <BookOpen className="w-4 h-4 text-[#0D1117] dark:text-[#F5F7FA]" />
                        <span>Notion Internal Integration Setup</span>
                      </span>
                      <a
                        href="https://www.notion.so/my-integrations"
                        target="_blank"
                        rel="noreferrer"
                        className="text-[11px] text-blue-600 dark:text-blue-400 hover:underline flex items-center space-x-1"
                      >
                        <span>Integrations</span>
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    </div>
                    <ol className="list-decimal pl-4 space-y-1 text-[10.5px] text-[#6B7280] dark:text-[#B1BDCA]">
                      <li>Create an integration named "OMNIACT" at notion.so/my-integrations.</li>
                      <li>Copy the Internal Integration Secret below.</li>
                      <li>
                        <strong>Critical:</strong> In Notion, open the pages you want OMNIACT to access → Click{' '}
                        <code>...</code> → <strong>Add connections</strong> → Select OMNIACT.
                      </li>
                    </ol>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA] mb-1">
                      Internal Integration Secret
                    </label>
                    <div className="relative">
                      <input
                        type={showSecret ? 'text' : 'password'}
                        value={configValue}
                        onChange={e => setConfigValue(e.target.value)}
                        placeholder="secret_xxxxxxxxxxxxxxxxxxxxxxxx or ntn_..."
                        className="w-full px-3 py-2 text-xs font-mono rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500 pr-10"
                        required
                      />
                      <button
                        type="button"
                        onClick={() => setShowSecret(!showSecret)}
                        className="absolute right-2.5 top-2.5 text-[#9CA3AF] hover:text-[#0D1117] dark:hover:text-white"
                      >
                        {showSecret ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                      </button>
                    </div>
                  </div>
                </div>
              )}

              {/* ------------------------------------------------------------- */}
              {/* 4. SLACK */}
              {/* ------------------------------------------------------------- */}
              {selectedProvider.provider_id === 'slack' && (
                <div className="space-y-3.5">
                  <div className="p-3.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-xs text-[#4B5563] dark:text-[#B1BDCA] space-y-2">
                    <div className="font-semibold text-[#0D1117] dark:text-[#F5F7FA] flex items-center justify-between">
                      <span className="flex items-center space-x-1.5">
                        <MessageSquare className="w-4 h-4 text-purple-600" />
                        <span>Slack Bot User OAuth Token Setup</span>
                      </span>
                      <a
                        href="https://api.slack.com/apps"
                        target="_blank"
                        rel="noreferrer"
                        className="text-[11px] text-blue-600 dark:text-blue-400 hover:underline flex items-center space-x-1"
                      >
                        <span>Slack Apps</span>
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    </div>
                    <ol className="list-decimal pl-4 space-y-1 text-[10.5px] text-[#6B7280] dark:text-[#B1BDCA]">
                      <li>Create an app in your Slack workspace.</li>
                      <li>Under <strong>OAuth &amp; Permissions</strong> → <strong>Bot Token Scopes</strong>, add <code>channels:read</code>, <code>channels:history</code>, <code>chat:write</code>.</li>
                      <li>Install the app to your workspace and copy the Bot Token below.</li>
                      <li>Invite the bot to target channels with <code>/invite @OMNIACT</code>.</li>
                    </ol>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA] mb-1">
                      Bot User OAuth Token
                    </label>
                    <div className="relative">
                      <input
                        type={showSecret ? 'text' : 'password'}
                        value={configValue}
                        onChange={e => setConfigValue(e.target.value)}
                        placeholder="xoxb-xxxxxxxxxxxxxxxxxxxx"
                        className="w-full px-3 py-2 text-xs font-mono rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500 pr-10"
                        required
                      />
                      <button
                        type="button"
                        onClick={() => setShowSecret(!showSecret)}
                        className="absolute right-2.5 top-2.5 text-[#9CA3AF] hover:text-[#0D1117] dark:hover:text-white"
                      >
                        {showSecret ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                      </button>
                    </div>
                  </div>
                </div>
              )}

              {/* ------------------------------------------------------------- */}
              {/* 5. MCP ECOSYSTEM */}
              {/* ------------------------------------------------------------- */}
              {selectedProvider.provider_id === 'mcp' && (
                <div className="space-y-3.5">
                  {/* Transport Selector Tabs */}
                  <div className="flex rounded-xl bg-[#F1F5F9] dark:bg-[#2E3A48] p-1 text-xs border border-[#E2E8F0] dark:border-[#354252]">
                    <button
                      type="button"
                      onClick={() => setMcpTransport('stdio')}
                      className={`flex-1 py-1.5 rounded-lg font-medium transition flex items-center justify-center space-x-1.5 ${
                        mcpTransport === 'stdio'
                          ? 'bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-white shadow-xs'
                          : 'text-[#6B7280] dark:text-[#B1BDCA]'
                      }`}
                    >
                      <Terminal className="w-3.5 h-3.5" />
                      <span>Local Stdio Process</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => setMcpTransport('http')}
                      className={`flex-1 py-1.5 rounded-lg font-medium transition flex items-center justify-center space-x-1.5 ${
                        mcpTransport === 'http'
                          ? 'bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-white shadow-xs'
                          : 'text-[#6B7280] dark:text-[#B1BDCA]'
                      }`}
                    >
                      <Globe className="w-3.5 h-3.5" />
                      <span>Remote HTTPS (SSRF Protected)</span>
                    </button>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA] mb-1">
                      Server Identifier
                    </label>
                    <input
                      type="text"
                      value={mcpServerName}
                      onChange={e => setMcpServerName(e.target.value)}
                      placeholder="e.g. reference-mcp"
                      className="w-full px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                      required
                    />
                  </div>

                  {mcpTransport === 'stdio' ? (
                    <div className="space-y-3">
                      <div>
                        <div className="flex items-center justify-between mb-1">
                          <label className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA]">
                            Executable Command
                          </label>
                          <button
                            type="button"
                            onClick={() => {
                              setMcpServerName('reference-mcp');
                              setMcpCommand('python3');
                              setMcpArgs('tests/reference_mcp_server.py');
                            }}
                            className="text-[11px] text-blue-600 dark:text-blue-400 hover:underline flex items-center space-x-1"
                          >
                            <Sparkles className="w-3 h-3" />
                            <span>Load Reference Server</span>
                          </button>
                        </div>
                        <input
                          type="text"
                          value={mcpCommand}
                          onChange={e => setMcpCommand(e.target.value)}
                          placeholder="e.g. python3, node, or binary path"
                          className="w-full px-3 py-2 text-xs font-mono rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                          required
                        />
                      </div>

                      <div>
                        <label className="block text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA] mb-1">
                          Process Arguments
                        </label>
                        <input
                          type="text"
                          value={mcpArgs}
                          onChange={e => setMcpArgs(e.target.value)}
                          placeholder="e.g. tests/reference_mcp_server.py"
                          className="w-full px-3 py-2 text-xs font-mono rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                        />
                        <p className="text-[10.5px] text-[#9CA3AF] mt-1 font-mono">
                          Structured process arguments; executed directly without arbitrary shell expansion.
                        </p>
                      </div>
                    </div>
                  ) : (
                    <div>
                      <label className="block text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA] mb-1">
                        HTTPS Server Endpoint
                      </label>
                      <input
                        type="url"
                        value={configValue}
                        onChange={e => setConfigValue(e.target.value)}
                        placeholder="https://mcp-server.example.com/mcp"
                        className="w-full px-3 py-2 text-xs font-mono rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                        required
                      />
                      <p className="text-[10.5px] text-[#9CA3AF] mt-1">
                        Must resolve to a public HTTPS endpoint. Private/loopback networks are rejected by SSRF defense.
                      </p>
                    </div>
                  )}
                </div>
              )}

              {/* Security Banner in Modal */}
              <div className="pt-2 flex items-center space-x-1.5 text-[10.5px] text-[#6B7280] dark:text-[#B1BDCA]">
                <Lock className="w-3 h-3 text-emerald-600 dark:text-emerald-400" />
                <span>Credentials are protected with AES-128-CBC encryption and POSIX 0600 file permissions.</span>
              </div>

              {/* Action Buttons */}
              <div className="pt-3 flex items-center justify-end space-x-2 border-t border-[#E2E8F0] dark:border-[#354252]">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-3.5 py-1.5 rounded-xl text-xs font-medium text-[#6B7280] dark:text-[#B1BDCA] hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={connecting || googleAuthorizing}
                  className="px-4 py-1.5 rounded-xl text-xs font-medium bg-[#0D1117] dark:bg-white text-white dark:text-[#0D1117] hover:bg-black dark:hover:bg-zinc-100 flex items-center space-x-1.5 disabled:opacity-50 transition-colors shadow-xs"
                >
                  {connecting || googleAuthorizing ? (
                    <>
                      <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      <span>Verifying...</span>
                    </>
                  ) : (
                    <span>
                      {['gmail', 'google_calendar', 'google_drive', 'google_docs', 'google_sheets'].includes(selectedProvider.provider_id)
                        ? 'Authorize Provider'
                        : 'Connect & Validate'}
                    </span>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
