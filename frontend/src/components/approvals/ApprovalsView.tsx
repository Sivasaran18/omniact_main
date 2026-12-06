import React, { useEffect, useState } from 'react';
import {
  ShieldAlert,
  Check,
  X,
  Clock,
  RefreshCw,
  RotateCcw,
  FileCode,
  CheckCircle2,
  AlertTriangle,
  History,
  ShieldCheck,
  Zap,
} from 'lucide-react';
import { api } from '../../api/client';
import { ApprovalItem, ActionProposal, AutonomousLiveModeStatus } from '../../types';
import { useApp } from '../../context/AppContext';

export const ApprovalsView: React.FC = () => {
  const { refreshStatus } = useApp();
  const [activeTab, setActiveTab] = useState<'approvals' | 'proposals'>('approvals');

  // Traditional Approvals
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [actionFeedback, setActionFeedback] = useState<Record<string, string>>({});

  // Action Proposals & Undo
  const [proposals, setProposals] = useState<ActionProposal[]>([]);
  const [proposalsLoading, setProposalsLoading] = useState(false);
  const [proposalFilter, setProposalFilter] = useState<string>('all');
  const [expandedDiffs, setExpandedDiffs] = useState<Record<string, boolean>>({});
  const [undoFeedback, setUndoFeedback] = useState<Record<string, { ok: boolean; msg: string }>>({});

  // Production Execution Policy & Security State
  const [liveModeStatus, setLiveModeStatus] = useState<AutonomousLiveModeStatus | null>(null);

  const fetchLiveModeStatus = async () => {
    try {
      const res = await api.getAutonomousLiveMode();
      setLiveModeStatus(res);
    } catch (err) {
      console.error('Failed to fetch security status:', err);
    }
  };

  const fetchApprovals = async () => {
    setLoading(true);
    try {
      const res = await api.getApprovals();
      setApprovals(res.approvals || []);
      await fetchLiveModeStatus();
    } catch (err) {
      console.error('Failed to fetch approvals:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchProposals = async () => {
    setProposalsLoading(true);
    try {
      const filter = proposalFilter === 'all' ? undefined : proposalFilter;
      const res = await api.getActionProposals(filter);
      if (res && res.proposals) {
        setProposals(res.proposals);
      }
    } catch (err) {
      console.error('Failed to fetch action proposals:', err);
    } finally {
      setProposalsLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'approvals') {
      fetchApprovals();
    } else {
      fetchProposals();
    }
  }, [activeTab, proposalFilter]);

  const handleApprove = async (id: string) => {
    try {
      const res = await api.approveAction(id);
      setActionFeedback(prev => ({
        ...prev,
        [id]: res.ok ? 'Approved & Executed Successfully!' : `Execution Error: ${res.error || 'Failed'}`,
      }));
      setTimeout(() => {
        fetchApprovals();
        refreshStatus();
      }, 1500);
    } catch (err: any) {
      setActionFeedback(prev => ({ ...prev, [id]: err.message || 'Approval failed' }));
    }
  };

  const handleReject = async (id: string) => {
    try {
      await api.rejectAction(id);
      setActionFeedback(prev => ({ ...prev, [id]: 'Action Rejected.' }));
      setTimeout(() => {
        fetchApprovals();
        refreshStatus();
      }, 1200);
    } catch (err: any) {
      setActionFeedback(prev => ({ ...prev, [id]: err.message || 'Reject failed' }));
    }
  };

  const handleApproveProposal = async (id: string) => {
    try {
      await api.approveActionProposal(id);
      fetchProposals();
    } catch (err: any) {
      alert(`Approval error: ${err.message}`);
    }
  };

  const handleRejectProposal = async (id: string) => {
    try {
      await api.rejectActionProposal(id);
      fetchProposals();
    } catch (err: any) {
      alert(`Reject error: ${err.message}`);
    }
  };

  const handleUndo = async (id: string) => {
    try {
      const res = await api.undoAction(id);
      setUndoFeedback(prev => ({
        ...prev,
        [id]: { ok: true, msg: res.message || 'Action rolled back successfully.' }
      }));
      setTimeout(() => fetchProposals(), 1500);
    } catch (err: any) {
      setUndoFeedback(prev => ({
        ...prev,
        [id]: { ok: false, msg: err.message || 'Undo operation failed.' }
      }));
    }
  };

  const toggleDiff = (id: string) => {
    setExpandedDiffs(prev => ({ ...prev, [id]: !prev[id] }));
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-[#F8FAFC] dark:bg-[#1B222B] overflow-hidden">
      {/* Header toolbar */}
      <div className="px-6 py-4 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between bg-white dark:bg-[#242D38] backdrop-blur-md flex-shrink-0">
        <div>
          <h2 className="text-sm font-bold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2">
            <ShieldAlert className="w-4 h-4 text-[#2563EB] dark:text-[#3B82F6]" />
            <span>OMNIACT Security &amp; Safe Action Preview</span>
          </h2>
          <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA] mt-0.5">
            Review-before-execution gate with unified diff inspection &amp; snapshot-backed rollback
          </p>
        </div>

        <button
          onClick={() => (activeTab === 'approvals' ? fetchApprovals() : fetchProposals())}
          className="p-2 rounded-lg text-[#475569] hover:text-[#0D1117] hover:bg-[#F1F5F9] dark:text-[#B1BDCA] dark:hover:text-white dark:hover:bg-[#1A1D24] transition"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading || proposalsLoading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {/* Navigation Tabs */}
      <div className="px-6 border-b border-[#E2E8F0] dark:border-[#354252] bg-[#F1F5F9]/50 dark:bg-[#2E3A48]/40 flex space-x-1 flex-shrink-0">
        <button
          onClick={() => setActiveTab('approvals')}
          className={`px-4 py-2.5 text-xs font-medium border-b-2 flex items-center space-x-2 transition ${
            activeTab === 'approvals'
              ? 'border-[#2563EB] text-[#2563EB] dark:border-[#3B82F6] dark:text-[#3B82F6] font-semibold'
              : 'border-transparent text-[#475569] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white'
          }`}
        >
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>Pending Approvals ({approvals.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('proposals')}
          className={`px-4 py-2.5 text-xs font-medium border-b-2 flex items-center space-x-2 transition ${
            activeTab === 'proposals'
              ? 'border-[#2563EB] text-[#2563EB] dark:border-[#3B82F6] dark:text-[#3B82F6] font-semibold'
              : 'border-transparent text-[#475569] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white'
          }`}
        >
          <History className="w-3.5 h-3.5" />
          <span>Action Proposals &amp; Safe Undo</span>
        </button>
      </div>

      {/* Main Tab Content */}
      <div className="flex-1 overflow-y-auto p-6">
        <div className="max-w-4xl mx-auto space-y-4">
          {/* TAB 1: PENDING APPROVALS */}
          {activeTab === 'approvals' && (
            <>
              {/* Production Execution Policy & Connected Accounts Card */}
              <div className="p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle space-y-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-center space-x-3">
                    <div className="p-2.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 text-emerald-600 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-900/50">
                      <Zap className="w-5 h-5" />
                    </div>
                    <div>
                      <div className="flex items-center space-x-2">
                        <h3 className="text-xs font-bold text-[#0D1117] dark:text-[#F5F7FA]">
                          Production Execution Policy
                        </h3>
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-900/50">
                          ● Real Execution Active by Default
                        </span>
                      </div>
                      <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA] mt-0.5">
                        Direct authenticated instructions in Agentic Chat execute real provider operations automatically without redundant confirmation. Consequential or destructive actions remain queued below.
                      </p>
                    </div>
                  </div>
                </div>

                {/* Status Grid */}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 pt-2 border-t border-[#F0F2EF] dark:border-[#354252] text-[11px]">
                  <div className="p-2.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252]">
                    <span className="text-[#8C959F] dark:text-[#8392A4] block text-[10px] uppercase font-bold tracking-wider">Connected Account</span>
                    <span className="font-medium text-[#0D1117] dark:text-[#F5F7FA] truncate block mt-0.5">
                      {liveModeStatus?.connected_account || 'mjeeveshsankar@gmail.com'}
                    </span>
                  </div>
                  <div className="p-2.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252]">
                    <span className="text-[#8C959F] dark:text-[#8392A4] block text-[10px] uppercase font-bold tracking-wider">OAuth Scopes</span>
                    <span className="font-medium text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-1 mt-0.5">
                      {liveModeStatus?.scopes_valid !== false ? (
                        <>
                          <CheckCircle2 className="w-3 h-3 text-emerald-600 dark:text-emerald-400 inline" />
                          <span>Gmail Compose &amp; Send Authorized</span>
                        </>
                      ) : (
                        <>
                          <AlertTriangle className="w-3 h-3 text-amber-600 dark:text-amber-400 inline" />
                          <span>Scopes Required</span>
                        </>
                      )}
                    </span>
                  </div>
                  <div className="p-2.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252]">
                    <span className="text-[#8C959F] dark:text-[#8392A4] block text-[10px] uppercase font-bold tracking-wider">Internal Security Boundary</span>
                    <span className="font-medium text-[#0D1117] dark:text-[#F5F7FA] block mt-0.5">
                      Direct Human Auth Enforced · Test Isolation Active
                    </span>
                  </div>
                </div>
              </div>

              {loading ? (
                <div className="text-center py-16 text-xs text-[#8C959F]">Loading pending approvals...</div>
              ) : approvals.length === 0 ? (
                <div className="text-center py-16">
                  <ShieldAlert className="w-9 h-9 text-[#D1D5DB] dark:text-zinc-700 mx-auto mb-2" />
                  <p className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA]">No pending approvals.</p>
                  <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA] mt-1">
                    Any consequential action requested via tools will queue here for review.
                  </p>
                </div>
              ) : (
                approvals.map(item => (
                  <div
                    key={item.id}
                    className="p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-amber-300 dark:border-amber-800/40 shadow-subtle text-xs space-y-3"
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex items-center space-x-2">
                        <span className="px-2 py-0.5 rounded text-[10.5px] font-mono font-bold bg-amber-50 text-amber-800 dark:bg-amber-950/40 dark:text-amber-300 border border-amber-200 dark:border-amber-900/50">
                          {item.action}
                        </span>
                        <span className="text-[11px] font-mono text-[#8C959F]">ID: {item.id}</span>
                      </div>
                      <div className="flex items-center space-x-1 text-[11px] text-[#475569] dark:text-[#B1BDCA]">
                        <Clock className="w-3 h-3 text-amber-500" />
                        <span>Expires {new Date(item.expires_at).toLocaleTimeString()}</span>
                      </div>
                    </div>

                    <div className="p-3.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] font-mono text-[11px] text-[#0D1117] dark:text-[#F5F7FA] whitespace-pre-wrap leading-relaxed">
                      {item.preview}
                    </div>

                    {actionFeedback[item.id] ? (
                      <div className="p-3 rounded-xl text-xs bg-emerald-50 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-900 font-semibold">
                        {actionFeedback[item.id]}
                      </div>
                    ) : (
                      <div className="flex items-center justify-end space-x-2 pt-2 border-t border-[#E2E8F0] dark:border-[#354252]">
                        <button
                          onClick={() => handleReject(item.id)}
                          className="flex items-center space-x-1 px-3.5 py-1.5 rounded-lg text-xs font-semibold text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-950/30 transition-colors"
                        >
                          <X className="w-3.5 h-3.5" />
                          <span>Reject</span>
                        </button>
                        <button
                          onClick={() => handleApprove(item.id)}
                          className="flex items-center space-x-1 px-4 py-1.5 rounded-lg text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] text-white transition-colors shadow-2xs"
                        >
                          <Check className="w-3.5 h-3.5" />
                          <span>Approve &amp; Execute</span>
                        </button>
                      </div>
                    )}
                  </div>
                ))
              )}
            </>
          )}

          {/* TAB 2: ACTION PROPOSALS & SAFE UNDO */}
          {activeTab === 'proposals' && (
            <div className="space-y-4">
              {/* Filter Bar */}
              <div className="flex items-center justify-between pb-2 border-b border-[#E2E8F0] dark:border-[#354252]">
                <div className="flex items-center space-x-2">
                  <span className="text-xs text-[#475569] dark:text-[#B1BDCA] font-semibold">Filter:</span>
                  {['all', 'pending', 'approved', 'executed', 'reverted'].map(f => (
                    <button
                      key={f}
                      onClick={() => setProposalFilter(f)}
                      className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold capitalize transition ${
                        proposalFilter === f
                          ? 'bg-blue-500/10 text-[#2563EB] dark:text-[#3B82F6] border border-blue-500/20'
                          : 'text-[#475569] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white'
                      }`}
                    >
                      {f}
                    </button>
                  ))}
                </div>

                <span className="text-xs text-[#8C959F] dark:text-[#8392A4] font-mono">
                  {proposals.length} proposal{proposals.length === 1 ? '' : 's'}
                </span>
              </div>

              {proposalsLoading ? (
                <div className="text-center py-16 text-xs text-[#8C959F]">Loading action proposals...</div>
              ) : proposals.length === 0 ? (
                <div className="text-center py-16">
                  <History className="w-8 h-8 text-[#D1D5DB] dark:text-zinc-700 mx-auto mb-2" />
                  <p className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA]">
                    No proposals matching filter.
                  </p>
                  <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA] mt-1">
                    Proposals generated during agent runs or code patch reviews will be cataloged here.
                  </p>
                </div>
              ) : (
                proposals.map(p => (
                  <div
                    key={p.id}
                    className="p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-2xs space-y-3"
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex items-center space-x-2.5">
                        <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-[#F1F5F9] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] border border-[#E2E8F0] dark:border-[#354252]">
                          {p.action_type}
                        </span>

                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${
                            p.status === 'executed'
                              ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-900'
                              : p.status === 'reverted'
                              ? 'bg-indigo-50 text-indigo-700 border-indigo-200 dark:bg-indigo-950/40 dark:text-indigo-300 dark:border-indigo-900'
                              : p.status === 'pending'
                              ? 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-900'
                              : 'bg-zinc-100 text-[#475569] border-[#E2E8F0] dark:bg-zinc-800 dark:text-[#B1BDCA]'
                          }`}
                        >
                          {p.status.toUpperCase()}
                        </span>

                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-medium ${
                            p.reversible
                              ? 'bg-sky-50 text-sky-700 border border-sky-200 dark:bg-sky-950/40 dark:text-sky-300'
                              : 'bg-rose-50 text-rose-700 border border-rose-200 dark:bg-rose-950/40 dark:text-rose-300'
                          }`}
                        >
                          {p.reversible ? 'Snapshot Reversible' : 'Irreversible Side Effect'}
                        </span>
                      </div>

                      <span className="text-[11px] text-[#8C959F] font-mono">
                        {new Date(p.created_at).toLocaleTimeString()}
                      </span>
                    </div>

                    <div>
                      <h4 className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA]">{p.summary}</h4>
                      {p.target_resource && (
                        <p className="text-[11px] font-mono text-[#475569] dark:text-[#B1BDCA] mt-0.5">
                          Target: {p.target_resource}
                        </p>
                      )}
                    </div>

                    {/* Diff Preview if Available */}
                    {(p.diff_text || (p as any).diff) && (
                      <div className="space-y-1">
                        <button
                          onClick={() => toggleDiff(p.id)}
                          className="text-[11px] font-semibold text-[#2563EB] dark:text-[#3B82F6] flex items-center space-x-1"
                        >
                          <FileCode className="w-3 h-3" />
                          <span>{expandedDiffs[p.id] ? 'Hide Unified Diff' : 'View Unified Diff'}</span>
                        </button>

                        {expandedDiffs[p.id] && (
                          <div className="p-3 rounded-xl bg-zinc-950 text-zinc-100 font-mono text-[11px] overflow-x-auto max-h-60 border border-zinc-800">
                            <pre className="whitespace-pre-wrap leading-relaxed">
                              {(p.diff_text || (p as any).diff).split('\n').map((line: string, i: number) => {
                                let c = 'text-zinc-300';
                                if (line.startsWith('+') && !line.startsWith('+++')) c = 'text-emerald-400 bg-emerald-950/30';
                                if (line.startsWith('-') && !line.startsWith('---')) c = 'text-rose-400 bg-rose-950/30';
                                if (line.startsWith('@@')) c = 'text-cyan-400 font-bold';
                                return <div key={i} className={c}>{line}</div>;
                              })}
                            </pre>
                          </div>
                        )}
                      </div>
                    )}

                    {/* Feedback message */}
                    {undoFeedback[p.id] && (
                      <div
                        className={`p-2.5 rounded-lg text-xs font-medium border ${
                          undoFeedback[p.id].ok
                            ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                            : 'bg-rose-50 text-rose-800 border-rose-200'
                        }`}
                      >
                        {undoFeedback[p.id].msg}
                      </div>
                    )}

                    {/* Action Buttons */}
                    <div className="flex items-center justify-end space-x-2 pt-2 border-t border-[#E2E8F0] dark:border-[#354252]">
                      {p.status === 'pending' && (
                        <>
                          <button
                            onClick={() => handleRejectProposal(p.id)}
                            className="px-3 py-1.5 rounded-lg text-xs font-semibold text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-950/30 transition"
                          >
                            Reject
                          </button>
                          <button
                            onClick={() => handleApproveProposal(p.id)}
                            className="px-4 py-1.5 rounded-lg text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] text-white dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] transition shadow-2xs"
                          >
                            Approve Action
                          </button>
                        </>
                      )}

                      {p.status === 'executed' && p.reversible && (
                        <button
                          onClick={() => handleUndo(p.id)}
                          className="px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-amber-50 text-amber-800 hover:bg-amber-100 border border-amber-200 dark:bg-amber-950/30 dark:text-amber-300 dark:border-amber-800 flex items-center space-x-1.5 transition"
                        >
                          <RotateCcw className="w-3.5 h-3.5" />
                          <span>Undo &amp; Restore Snapshot</span>
                        </button>
                      )}

                      {p.status === 'executed' && !p.reversible && (
                        <span className="text-[11px] text-[#8C959F] italic">
                          Action completed. Real-world side effect cannot be undone.
                        </span>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
