import React, { useEffect, useState } from 'react';
import {
  CalendarClock,
  Clock,
  Play,
  Pause,
  Trash2,
  Plus,
  RefreshCw,
  CheckCircle2,
  AlertCircle,
  Bell,
  Mail,
  Cpu,
  History,
  ShieldCheck,
  X,
} from 'lucide-react';
import { api } from '../../api/client';
import { JobExecution, ScheduledJob } from '../../types';

export const AutomationsView: React.FC = () => {
  const [jobs, setJobs] = useState<ScheduledJob[]>([]);
  const [executions, setExecutions] = useState<JobExecution[]>([]);
  const [statusInfo, setStatusInfo] = useState<any>(null);
  const [activeTab, setActiveTab] = useState<'jobs' | 'history'>('jobs');
  const [filter, setFilter] = useState<'all' | 'active' | 'paused'>('all');
  const [loading, setLoading] = useState(false);
  const [runningJobId, setRunningJobId] = useState<string | null>(null);

  // Modal State
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newType, setNewType] = useState<'reminder' | 'workflow' | 'email'>('workflow');
  const [newSchedule, setNewSchedule] = useState<'once' | 'daily' | 'weekly' | 'interval'>('daily');
  const [newTimeOfDay, setNewTimeOfDay] = useState('08:00');
  const [newDayOfWeek, setNewDayOfWeek] = useState(0);
  const [newInterval, setNewInterval] = useState('60');
  const [newRunAt, setNewRunAt] = useState('');
  const [newEmailTo, setNewEmailTo] = useState('');
  const [newInstruction, setNewInstruction] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [feedbackMsg, setFeedbackMsg] = useState<{ text: string; type: 'success' | 'error' } | null>(null);

  const fetchStatus = async () => {
    try {
      const res = await api.getSchedulerStatus();
      setStatusInfo(res);
    } catch (err) {
      console.warn('Could not fetch scheduler status:', err);
    }
  };

  const fetchJobs = async () => {
    setLoading(true);
    try {
      const res = await api.getScheduledJobs(filter);
      setJobs(res.jobs || []);
    } catch (err) {
      console.error('Failed to fetch scheduled jobs:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchExecutions = async () => {
    try {
      const res = await api.getJobExecutions(undefined, 30);
      setExecutions(res.executions || []);
    } catch (err) {
      console.error('Failed to fetch execution history:', err);
    }
  };

  const refreshAll = () => {
    fetchStatus();
    fetchJobs();
    if (activeTab === 'history') fetchExecutions();
  };

  useEffect(() => {
    refreshAll();
    const interval = setInterval(() => {
      fetchStatus();
      if (activeTab === 'jobs') fetchJobs();
      else fetchExecutions();
    }, 8000);
    return () => clearInterval(interval);
  }, [filter, activeTab]);

  const handlePause = async (id: string) => {
    try {
      await api.pauseScheduledJob(id);
      fetchJobs();
      fetchStatus();
    } catch (err) {
      console.error('Failed to pause job:', err);
    }
  };

  const handleResume = async (id: string) => {
    try {
      await api.resumeScheduledJob(id);
      fetchJobs();
      fetchStatus();
    } catch (err) {
      console.error('Failed to resume job:', err);
    }
  };

  const handleDelete = async (id: string) => {
    if (confirm('Permanently cancel and delete this scheduled automation?')) {
      try {
        await api.deleteScheduledJob(id);
        fetchJobs();
        fetchStatus();
      } catch (err) {
        console.error('Failed to delete job:', err);
      }
    }
  };

  const handleRunNow = async (id: string) => {
    setRunningJobId(id);
    try {
      await api.runJobNow(id);
      setFeedbackMsg({ text: 'Triggered execution immediately. Inspect results below.', type: 'success' });
      fetchJobs();
      fetchExecutions();
      fetchStatus();
      setTimeout(() => setFeedbackMsg(null), 4000);
    } catch (err: any) {
      setFeedbackMsg({ text: `Execution failed: ${err.message}`, type: 'error' });
    } finally {
      setRunningJobId(null);
    }
  };

  const handleCreateSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;
    setSubmitting(true);
    try {
      const payload: Record<string, any> = {};
      if (newType === 'email') {
        payload.to = newEmailTo.trim();
        payload.subject = newTitle.trim();
        payload.body = newInstruction.trim() || newTitle.trim();
      } else if (newType === 'workflow') {
        payload.instruction = newInstruction.trim() || newTitle.trim();
      } else {
        payload.message = newTitle.trim();
      }

      await api.createScheduledJob({
        title: newTitle.trim(),
        job_type: newType,
        schedule_type: newSchedule,
        time_of_day: newSchedule === 'daily' || newSchedule === 'weekly' ? `${newTimeOfDay}:00` : undefined,
        day_of_week: newSchedule === 'weekly' ? newDayOfWeek : undefined,
        interval_seconds: newSchedule === 'interval' ? parseInt(newInterval, 10) * 60 : undefined,
        run_at_iso: newSchedule === 'once' ? newRunAt : undefined,
        timezone_name: 'Asia/Kolkata',
        payload,
      });

      setIsModalOpen(false);
      setNewTitle('');
      setNewInstruction('');
      setNewEmailTo('');
      fetchJobs();
      fetchStatus();
    } catch (err: any) {
      alert(`Could not create job: ${err.message}`);
    } finally {
      setSubmitting(false);
    }
  };

  const formatIsoDate = (isoStr?: string) => {
    if (!isoStr) return 'Not scheduled';
    try {
      const dt = new Date(isoStr);
      return dt.toLocaleString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        hour12: true,
      });
    } catch {
      return isoStr;
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-[#F8FAFC] dark:bg-[#1B222B] overflow-hidden">
      {/* Top Header */}
      <div className="px-6 py-4 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between bg-white dark:bg-[#242D38] backdrop-blur-md">
        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-2">
            <CalendarClock className="w-5 h-5 text-[#2563EB] dark:text-[#3B82F6]" />
            <h1 className="text-sm font-bold tracking-tight text-[#0D1117] dark:text-[#F5F7FA]">
              Autonomous Automations
            </h1>
          </div>

          <div className="flex items-center space-x-1.5 bg-[#F1F5F9] dark:bg-[#2E3A48] p-1 rounded-xl border border-[#E2E8F0] dark:border-[#354252] text-xs">
            <button
              onClick={() => setActiveTab('jobs')}
              className={`px-3 py-1 rounded-lg font-semibold transition-all ${
                activeTab === 'jobs'
                  ? 'bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] shadow-2xs'
                  : 'text-[#475569] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white'
              }`}
            >
              Scheduled Jobs ({jobs.length})
            </button>
            <button
              onClick={() => {
                setActiveTab('history');
                fetchExecutions();
              }}
              className={`px-3 py-1 rounded-lg font-semibold transition-all ${
                activeTab === 'history'
                  ? 'bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] shadow-2xs'
                  : 'text-[#475569] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white'
              }`}
            >
              Execution History
            </button>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          {/* Daemon Status indicator */}
          <div className="hidden sm:flex items-center space-x-2 text-xs bg-[#F1F5F9] dark:bg-[#2E3A48] px-3 py-1.5 rounded-xl border border-[#E2E8F0] dark:border-[#354252]">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
            </span>
            <span className="font-medium text-[#0D1117] dark:text-[#F5F7FA]">
              Daemon Active <span className="text-[#8C959F] font-normal">(Asia/Kolkata)</span>
            </span>
          </div>

          <button
            onClick={() => setIsModalOpen(true)}
            className="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] text-white transition-colors flex items-center space-x-1.5 shadow-2xs"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>New Automation</span>
          </button>
        </div>
      </div>

      {feedbackMsg && (
        <div
          className={`px-6 py-2 text-xs font-medium flex items-center space-x-2 border-b ${
            feedbackMsg.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800 dark:bg-emerald-950/40 dark:border-emerald-900/60 dark:text-emerald-300'
              : 'bg-rose-50 border-rose-200 text-rose-800 dark:bg-rose-950/40 dark:border-rose-900/60 dark:text-rose-300'
          }`}
        >
          {feedbackMsg.type === 'success' ? <CheckCircle2 className="w-3.5 h-3.5" /> : <AlertCircle className="w-3.5 h-3.5" />}
          <span>{feedbackMsg.text}</span>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-6">
        <div className="max-w-4xl mx-auto space-y-4">
          {activeTab === 'jobs' && (
            <>
              {/* Filter Sub-bar */}
              <div className="flex items-center justify-between pb-2 border-b border-[#E2E8F0] dark:border-[#354252] text-xs">
                <div className="flex items-center space-x-2 text-[#475569] dark:text-[#B1BDCA]">
                  <span>Filter:</span>
                  {(['all', 'active', 'paused'] as const).map(f => (
                    <button
                      key={f}
                      onClick={() => setFilter(f)}
                      className={`px-2.5 py-0.5 rounded-md font-medium capitalize transition ${
                        filter === f
                          ? 'bg-[#0D1117] text-white dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)]'
                          : 'hover:text-[#0D1117] dark:hover:text-white'
                      }`}
                    >
                      {f}
                    </button>
                  ))}
                </div>

                <button
                  onClick={refreshAll}
                  className="p-1 rounded text-[#475569] hover:text-[#0D1117] dark:text-[#B1BDCA] dark:hover:text-white transition-colors"
                  title="Refresh status"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
                </button>
              </div>

              {/* Jobs Cards */}
              {loading && jobs.length === 0 ? (
                <div className="text-center py-16 text-xs text-[#8C959F]">Loading verified jobs from SQLite...</div>
              ) : jobs.length === 0 ? (
                <div className="text-center py-16 bg-white dark:bg-[#242D38] rounded-2xl border border-[#E2E8F0] dark:border-[#354252] p-8 shadow-2xs">
                  <CalendarClock className="w-10 h-10 text-[#D1D5DB] dark:text-zinc-700 mx-auto mb-3" />
                  <h3 className="text-sm font-bold text-[#0D1117] dark:text-[#F5F7FA] mb-1">No scheduled automations</h3>
                  <p className="text-xs text-[#475569] dark:text-[#B1BDCA] max-w-sm mx-auto mb-4">
                    OMNIACT can execute reminders, daily email digests, and autonomous report compilation on a persistent schedule.
                  </p>
                  <button
                    onClick={() => setIsModalOpen(true)}
                    className="px-4 py-2 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] text-white shadow-2xs"
                  >
                    Create Your First Automation
                  </button>
                </div>
              ) : (
                <div className="space-y-3">
                  {jobs.map(job => {
                    const isEnabled = job.enabled === 1;
                    const isRunning = runningJobId === job.id;

                    return (
                      <div
                        key={job.id}
                        className={`p-4 rounded-xl border transition-all text-xs bg-white dark:bg-[#242D38] ${
                          isEnabled
                            ? 'border-[#E2E8F0] dark:border-[#354252] shadow-subtle hover:border-[#2563EB]/40'
                            : 'border-[#E2E8F0] dark:border-[#354252] opacity-65 bg-[#F8FAFC]/60'
                        }`}
                      >
                        <div className="flex items-start justify-between gap-4">
                          <div className="flex items-start space-x-3 min-w-0">
                            <div className="p-2 rounded-xl bg-[#F1F5F9] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] flex-shrink-0 mt-0.5">
                              {job.job_type === 'reminder' && <Bell className="w-4 h-4 text-amber-600 dark:text-amber-400" />}
                              {job.job_type === 'email' && <Mail className="w-4 h-4 text-[#2563EB] dark:text-[#3B82F6]" />}
                              {job.job_type === 'workflow' && <Cpu className="w-4 h-4 text-purple-600 dark:text-purple-400" />}
                              {job.job_type === 'task_trigger' && <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />}
                            </div>

                            <div className="min-w-0">
                              <div className="flex items-center space-x-2 flex-wrap">
                                <h4 className="font-bold text-[#0D1117] dark:text-[#F5F7FA] text-xs sm:text-sm truncate">
                                  {job.title}
                                </h4>
                                <span
                                  className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                                    isEnabled
                                      ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-400'
                                      : 'bg-zinc-100 text-zinc-600 dark:bg-zinc-800 dark:text-zinc-400'
                                  }`}
                                >
                                  {isEnabled ? 'Active' : 'Paused'}
                                </span>
                                <span className="text-[11px] text-[#8C959F] font-mono">ID: {job.id}</span>
                              </div>

                              <div className="flex items-center space-x-3 mt-2 text-[11px] text-[#475569] dark:text-[#B1BDCA] flex-wrap gap-y-1">
                                <span className="flex items-center space-x-1 font-medium text-[#0D1117] dark:text-[#B1BDCA]">
                                  <Clock className="w-3 h-3 text-[#2563EB]" />
                                  <span>Next Run: {formatIsoDate(job.next_run_iso)}</span>
                                </span>
                                <span>•</span>
                                <span className="capitalize">
                                  Schedule: <strong>{job.schedule_type}</strong>{' '}
                                  {job.time_of_day ? `at ${job.time_of_day.slice(0, 5)}` : ''}
                                </span>
                                <span>•</span>
                                <span>Total Runs: {job.total_runs}</span>
                              </div>

                              {job.last_run_iso && (
                                <p className="text-[10px] text-[#8C959F] mt-1">
                                  Last executed: {formatIsoDate(job.last_run_iso)}
                                </p>
                              )}
                            </div>
                          </div>

                          {/* Quick Action Controls */}
                          <div className="flex items-center space-x-1.5 flex-shrink-0">
                            <button
                              onClick={() => handleRunNow(job.id)}
                              disabled={isRunning}
                              className="px-2.5 py-1 rounded-lg bg-[#F1F5F9] dark:bg-[#2E3A48] hover:bg-[#F1F5F9] dark:hover:bg-[#232630] text-[#0D1117] dark:text-[#F5F7FA] transition-colors flex items-center space-x-1 font-medium text-[11px] disabled:opacity-40"
                              title="Run immediately out of band"
                            >
                              <Play className={`w-3 h-3 ${isRunning ? 'animate-spin' : ''}`} />
                              <span>{isRunning ? 'Running...' : 'Run Now'}</span>
                            </button>

                            {isEnabled ? (
                              <button
                                onClick={() => handlePause(job.id)}
                                className="p-1.5 rounded-lg text-[#475569] hover:text-amber-600 hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors"
                                title="Pause automation"
                              >
                                <Pause className="w-3.5 h-3.5" />
                              </button>
                            ) : (
                              <button
                                onClick={() => handleResume(job.id)}
                                className="p-1.5 rounded-lg text-[#475569] hover:text-emerald-600 hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors"
                                title="Resume automation"
                              >
                                <Play className="w-3.5 h-3.5" />
                              </button>
                            )}

                            <button
                              onClick={() => handleDelete(job.id)}
                              className="p-1.5 rounded-lg text-[#8C959F] hover:text-rose-600 hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors"
                              title="Delete automation"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </>
          )}

          {activeTab === 'history' && (
            <div className="space-y-3">
              <div className="flex items-center justify-between pb-2 border-b border-[#E2E8F0] dark:border-[#354252] text-xs">
                <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA]">
                  Autonomous Execution Records (Last {executions.length})
                </span>
                <button
                  onClick={fetchExecutions}
                  className="p-1 rounded text-[#475569] hover:text-[#0D1117] dark:text-[#B1BDCA] dark:hover:text-white"
                  title="Refresh history"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                </button>
              </div>

              {executions.length === 0 ? (
                <div className="text-center py-16 bg-white dark:bg-[#242D38] rounded-2xl border border-[#E2E8F0] dark:border-[#354252] p-8 shadow-2xs">
                  <History className="w-10 h-10 text-[#D1D5DB] dark:text-zinc-700 mx-auto mb-3" />
                  <p className="text-xs text-[#475569] dark:text-[#B1BDCA]">No execution records yet. Scheduled jobs will log their verified outcomes here.</p>
                </div>
              ) : (
                <div className="space-y-2">
                  {executions.map(exec => (
                    <div
                      key={exec.id}
                      className="p-3.5 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] text-xs shadow-2xs"
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-2">
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                              exec.status === 'success'
                                ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-400'
                                : exec.status === 'running'
                                ? 'bg-blue-50 text-blue-700 dark:bg-blue-950/60 dark:text-blue-400'
                                : 'bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-400'
                            }`}
                          >
                            {exec.status}
                          </span>
                          <span className="font-mono text-[#8C959F]">{exec.job_id}</span>
                        </div>

                        <div className="text-[11px] text-[#475569] dark:text-[#B1BDCA]">
                          <span>{formatIsoDate(exec.started_at_iso)}</span>
                          {exec.duration_ms !== undefined && (
                            <span className="ml-2 font-mono">({exec.duration_ms} ms)</span>
                          )}
                        </div>
                      </div>

                      <p className="mt-2 text-xs text-[#0D1117] dark:text-[#F5F7FA] font-medium">
                        {exec.result_summary || exec.error_message || 'Completed.'}
                      </p>

                      {exec.error_message && (
                        <p className="mt-1 text-[11px] text-rose-600 dark:text-rose-400 font-mono">
                          {exec.error_message}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Operational Clarity Notice */}
          <div className="mt-8 p-4 rounded-2xl border border-blue-200/60 dark:border-blue-900/40 bg-blue-50/50 dark:bg-blue-950/20 text-xs text-blue-950 dark:text-blue-200 flex items-start space-x-3">
            <ShieldCheck className="w-5 h-5 text-[#2563EB] dark:text-[#3B82F6] flex-shrink-0 mt-0.5" />
            <div>
              <p className="font-bold">Persistent macOS Background Execution</p>
              <p className="text-[11px] text-blue-800 dark:text-blue-300 mt-0.5 leading-relaxed">
                All scheduled jobs and automations are safely persisted in SQLite and run automatically via the background scheduler daemon.
                Scheduled triggers require your Mac and local services to remain active and awake. Jobs will not execute while your computer is completely powered off.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* New Automation Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-xs p-4">
          <div className="w-full max-w-lg bg-white dark:bg-[#242D38] rounded-2xl border border-[#E2E8F0] dark:border-[#354252] shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-150">
            <div className="px-6 py-4 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <CalendarClock className="w-4 h-4 text-[#2563EB]" />
                <h3 className="text-sm font-bold text-[#0D1117] dark:text-[#F5F7FA]">Schedule New Automation</h3>
              </div>
              <button
                onClick={() => setIsModalOpen(false)}
                className="p-1 rounded text-[#475569] hover:text-[#0D1117] dark:text-[#B1BDCA] dark:hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateSubmit} className="p-6 space-y-4 text-xs">
              <div>
                <label className="block font-bold text-[#0D1117] dark:text-[#F5F7FA] mb-1">Automation Title</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. 'Daily Morning Email Summary' or 'Study Java'"
                  value={newTitle}
                  onChange={e => setNewTitle(e.target.value)}
                  className="w-full px-3.5 py-2 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none focus:border-[#2563EB]"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-bold text-[#0D1117] dark:text-[#F5F7FA] mb-1">Action Type</label>
                  <select
                    value={newType}
                    onChange={e => setNewType(e.target.value as any)}
                    className="w-full px-3 py-2 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none"
                  >
                    <option value="workflow">Autonomous Workflow</option>
                    <option value="reminder">Reminder Notification</option>
                    <option value="email">Scheduled Email Delivery</option>
                  </select>
                </div>

                <div>
                  <label className="block font-bold text-[#0D1117] dark:text-[#F5F7FA] mb-1">Cadence / Schedule</label>
                  <select
                    value={newSchedule}
                    onChange={e => setNewSchedule(e.target.value as any)}
                    className="w-full px-3 py-2 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none"
                  >
                    <option value="daily">Daily at Fixed Time</option>
                    <option value="weekly">Weekly on Fixed Day</option>
                    <option value="interval">Repeating Interval</option>
                    <option value="once">One-Time Specific Date</option>
                  </select>
                </div>
              </div>

              {/* Time Configuration based on schedule type */}
              {(newSchedule === 'daily' || newSchedule === 'weekly') && (
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block font-bold text-[#0D1117] dark:text-[#F5F7FA] mb-1">Execution Time</label>
                    <input
                      type="time"
                      value={newTimeOfDay}
                      onChange={e => setNewTimeOfDay(e.target.value)}
                      className="w-full px-3 py-2 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none"
                    />
                  </div>

                  {newSchedule === 'weekly' && (
                    <div>
                      <label className="block font-bold text-[#0D1117] dark:text-[#F5F7FA] mb-1">Day of Week</label>
                      <select
                        value={newDayOfWeek}
                        onChange={e => setNewDayOfWeek(parseInt(e.target.value, 10))}
                        className="w-full px-3 py-2 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none"
                      >
                        <option value={0}>Monday</option>
                        <option value={1}>Tuesday</option>
                        <option value={2}>Wednesday</option>
                        <option value={3}>Thursday</option>
                        <option value={4}>Friday</option>
                        <option value={5}>Saturday</option>
                        <option value={6}>Sunday</option>
                      </select>
                    </div>
                  )}
                </div>
              )}

              {newSchedule === 'interval' && (
                <div>
                  <label className="block font-bold text-[#0D1117] dark:text-[#F5F7FA] mb-1">Repeat Every (Minutes)</label>
                  <input
                    type="number"
                    min="1"
                    max="1440"
                    value={newInterval}
                    onChange={e => setNewInterval(e.target.value)}
                    className="w-full px-3.5 py-2 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none"
                  />
                </div>
              )}

              {newSchedule === 'once' && (
                <div>
                  <label className="block font-bold text-[#0D1117] dark:text-[#F5F7FA] mb-1">Target Date & Time</label>
                  <input
                    type="datetime-local"
                    value={newRunAt}
                    onChange={e => setNewRunAt(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none"
                  />
                </div>
              )}

              {newType === 'email' && (
                <div>
                  <label className="block font-bold text-[#0D1117] dark:text-[#F5F7FA] mb-1">Recipient Email</label>
                  <input
                    type="email"
                    required
                    placeholder="recipient@example.com"
                    value={newEmailTo}
                    onChange={e => setNewEmailTo(e.target.value)}
                    className="w-full px-3.5 py-2 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none"
                  />
                </div>
              )}

              {newType === 'workflow' && (
                <div>
                  <label className="block font-bold text-[#0D1117] dark:text-[#F5F7FA] mb-1">Workflow Prompt / Instructions</label>
                  <textarea
                    rows={2}
                    placeholder="e.g. 'Search unread emails and compile top priority items into a workspace summary'"
                    value={newInstruction}
                    onChange={e => setNewInstruction(e.target.value)}
                    className="w-full px-3.5 py-2 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none resize-none"
                  />
                </div>
              )}

              <div className="pt-3 border-t border-[#E2E8F0] dark:border-[#354252] flex items-center justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="px-4 py-2 rounded-xl border border-[#E2E8F0] dark:border-[#354252] hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] text-[#475569] dark:text-[#B1BDCA] font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting || !newTitle.trim()}
                  className="px-4 py-2 rounded-xl bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] text-white font-semibold shadow-2xs disabled:opacity-40"
                >
                  {submitting ? 'Registering...' : 'Register Automation'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
