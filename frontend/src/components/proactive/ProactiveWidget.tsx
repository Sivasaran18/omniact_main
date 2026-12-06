import React, { useState, useEffect } from 'react';
import {
  Sparkles,
  Clock,
  RefreshCw,
  Sun,
  Flame,
  X,
  ChevronDown,
  ChevronUp,
  ArrowRight
} from 'lucide-react';
import { ProactiveRecommendation, DailyBriefing } from '../../types';
import { api } from '../../api/client';

interface ProactiveWidgetProps {
  onActionClick?: (actionType: string, payload?: any) => void;
}

export const ProactiveWidget: React.FC<ProactiveWidgetProps> = ({ onActionClick }) => {
  const [recommendations, setRecommendations] = useState<ProactiveRecommendation[]>([]);
  const [briefing, setBriefing] = useState<DailyBriefing | null>(null);
  const [showBriefingModal, setShowBriefingModal] = useState(false);
  const [isExpanded, setIsExpanded] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [dismissedIds, setDismissedIds] = useState<Set<string>>(new Set());

  const fetchInsights = async () => {
    setIsLoading(true);
    try {
      const recRes = await api.getProactiveRecommendations(10);
      if (recRes && recRes.recommendations) {
        setRecommendations(recRes.recommendations);
      }
    } catch (err) {
      console.warn('Failed to load proactive recommendations:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleOpenBriefing = async () => {
    setShowBriefingModal(true);
    if (!briefing) {
      try {
        const b = await api.getDailyBriefing();
        setBriefing(b);
      } catch (err) {
        console.error('Failed to load daily briefing:', err);
      }
    }
  };

  const handleDismiss = async (recId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await api.dismissProactiveRecommendation(recId);
      setDismissedIds(prev => new Set(prev).add(recId));
      setRecommendations(prev => prev.filter(r => r.id !== recId));
    } catch (err) {
      console.error('Failed to dismiss recommendation:', err);
    }
  };

  const handleSnooze = async (recId: string, hours: number, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await api.snoozeProactiveRecommendation(recId, hours);
      setDismissedIds(prev => new Set(prev).add(recId));
      setRecommendations(prev => prev.filter(r => r.id !== recId));
    } catch (err) {
      console.error('Failed to snooze recommendation:', err);
    }
  };

  useEffect(() => {
    fetchInsights();
    const interval = setInterval(fetchInsights, 60000); // refresh every 60s
    return () => clearInterval(interval);
  }, []);

  const activeRecs = recommendations.filter(r => !dismissedIds.has(r.id));
  const urgentCount = activeRecs.filter(r => r.priority === 'urgent' || r.priority === 'high').length;

  if (activeRecs.length === 0 && !briefing) {
    return null;
  }

  const getPriorityStyle = (priority: string) => {
    switch (priority) {
      case 'urgent':
        return 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/40 dark:text-rose-300 dark:border-rose-900/50';
      case 'high':
        return 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-900/50';
      case 'medium':
        return 'bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-950/40 dark:text-blue-300 dark:border-blue-900/50';
      default:
        return 'bg-zinc-50 text-zinc-700 border-zinc-200 dark:bg-zinc-800/60 dark:text-[#B1BDCA] dark:border-zinc-700';
    }
  };

  return (
    <>
      <div className="w-full border-b border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] px-4 py-2 transition-all">
        <div className="max-w-4xl mx-auto flex items-center justify-between gap-3 text-xs">
          {/* Proactive Bar Header */}
          <div className="flex items-center space-x-2.5 min-w-0">
            <div className="w-5 h-5 rounded-md bg-blue-500/10 text-[#2563EB] dark:text-[#3B82F6] flex items-center justify-center flex-shrink-0">
              <Sparkles className="w-3.5 h-3.5" />
            </div>

            <div className="flex items-center space-x-2 truncate">
              <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA]">
                Proactive Intelligence:
              </span>
              <span className="text-[#475569] dark:text-[#B1BDCA] truncate">
                {activeRecs.length > 0 ? (
                  <span>
                    {urgentCount > 0 && (
                      <span className="text-rose-600 dark:text-rose-400 font-semibold mr-1">
                        {urgentCount} urgent alert{urgentCount > 1 ? 's' : ''}
                      </span>
                    )}
                    {activeRecs[0].title}
                  </span>
                ) : (
                  <span>All commitments and calendar syncs are on track.</span>
                )}
              </span>
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex items-center space-x-2 flex-shrink-0">
            <button
              onClick={handleOpenBriefing}
              className="px-2.5 py-1 rounded-md text-[11px] font-semibold bg-[#F1F5F9] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] border border-[#E2E8F0] dark:border-[#354252] hover:bg-[#F1F5F9] dark:hover:bg-[#232630] shadow-2xs flex items-center space-x-1 transition"
            >
              <Sun className="w-3 h-3 text-amber-500" />
              <span>Daily Briefing</span>
            </button>

            {activeRecs.length > 0 && (
              <button
                onClick={() => setIsExpanded(!isExpanded)}
                className="px-2 py-1 rounded-md text-[11px] font-medium text-[#475569] dark:text-[#B1BDCA] hover:bg-black/5 dark:hover:bg-white/5 flex items-center space-x-1"
              >
                <span>{activeRecs.length} item{activeRecs.length > 1 ? 's' : ''}</span>
                {isExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
              </button>
            )}

            <button
              onClick={fetchInsights}
              disabled={isLoading}
              title="Refresh proactive recommendations"
              className="p-1 text-[#8C959F] hover:text-[#0D1117] dark:hover:text-white transition"
            >
              <RefreshCw className={`w-3 h-3 ${isLoading ? 'animate-spin text-[#2563EB]' : ''}`} />
            </button>
          </div>
        </div>

        {/* Collapsible Expanded Recommendations List */}
        {isExpanded && activeRecs.length > 0 && (
          <div className="max-w-4xl mx-auto mt-2.5 pt-2 border-t border-[#E2E8F0] dark:border-[#354252] space-y-2">
            {activeRecs.map(rec => (
              <div
                key={rec.id}
                className="p-2.5 rounded-xl bg-[#F8FAFC] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] shadow-2xs flex items-start justify-between gap-3 text-xs"
              >
                <div className="flex items-start space-x-2.5 min-w-0">
                  <span
                    className={`px-1.5 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wider border ${getPriorityStyle(
                      rec.priority
                    )}`}
                  >
                    {rec.priority}
                  </span>
                  <div>
                    <h4 className="font-semibold text-[#0D1117] dark:text-[#F5F7FA]">{rec.title}</h4>
                    <p className="text-[#475569] dark:text-[#B1BDCA] text-[11px] mt-0.5 leading-relaxed">
                      {rec.reasoning}
                    </p>
                  </div>
                </div>

                <div className="flex items-center space-x-1.5 flex-shrink-0">
                  {rec.suggested_action && (
                    <button
                      onClick={() => onActionClick && onActionClick('action', rec.action_payload)}
                      className="px-2 py-0.5 rounded text-[11px] font-medium bg-blue-500/10 text-[#2563EB] dark:text-[#3B82F6] hover:bg-blue-500/20 transition flex items-center space-x-1"
                    >
                      <span>{rec.suggested_action}</span>
                      <ArrowRight className="w-2.5 h-2.5" />
                    </button>
                  )}

                  <button
                    onClick={e => handleSnooze(rec.id, 4, e)}
                    title="Snooze for 4 hours"
                    className="p-1 text-[#8C959F] hover:text-[#0D1117] dark:hover:text-white rounded hover:bg-black/5 transition"
                  >
                    <Clock className="w-3 h-3" />
                  </button>

                  <button
                    onClick={e => handleDismiss(rec.id, e)}
                    title="Dismiss recommendation"
                    className="p-1 text-[#8C959F] hover:text-rose-600 dark:hover:text-rose-400 rounded hover:bg-black/5 transition"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Daily Briefing Modal */}
      {showBriefingModal && (
        <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] rounded-2xl shadow-2xl max-w-2xl w-full p-6 max-h-[85vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-4 border-b border-[#E2E8F0] dark:border-[#354252]">
              <div className="flex items-center space-x-2.5">
                <div className="w-8 h-8 rounded-xl bg-amber-500/10 text-amber-600 flex items-center justify-center">
                  <Sun className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-[#0D1117] dark:text-white">
                    OMNIACT Daily Executive Briefing
                  </h3>
                  <p className="text-xs text-[#475569] dark:text-[#B1BDCA]">
                    Autonomous intelligence synthesis of agenda, deadlines & priority actions
                  </p>
                </div>
              </div>
              <button
                onClick={() => setShowBriefingModal(false)}
                className="p-1.5 rounded-lg text-[#8C959F] hover:text-[#0D1117] dark:hover:text-white hover:bg-black/5 dark:hover:bg-white/5 transition"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {briefing ? (
              <div className="mt-4 space-y-4">
                {/* Greeting banner */}
                <div className="p-4 rounded-xl bg-gradient-to-r from-blue-50/60 to-indigo-50/60 dark:from-blue-950/20 dark:to-indigo-950/20 border border-blue-200/60 dark:border-blue-900/40">
                  <h4 className="font-semibold text-sm text-[#0D1117] dark:text-[#F5F7FA]">
                    {briefing.greeting}
                  </h4>
                  <p className="text-xs text-[#475569] dark:text-[#B1BDCA] mt-1 leading-relaxed whitespace-pre-wrap">
                    {briefing.briefing_text}
                  </p>
                </div>

                {/* Metrics Grid */}
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3 rounded-xl bg-[#F8FAFC] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] text-center">
                    <span className="text-xl font-bold text-[#0D1117] dark:text-white">
                      {briefing.active_recommendations_count ?? 0}
                    </span>
                    <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA] mt-0.5">Active Insights</p>
                  </div>
                  <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900/50 text-center">
                    <span className="text-xl font-bold text-rose-600 dark:text-rose-400">
                      {briefing.urgent_count ?? 0}
                    </span>
                    <p className="text-[11px] text-rose-600 dark:text-rose-400 mt-0.5">Urgent Actions</p>
                  </div>
                </div>

                {/* Top Priorities */}
                {briefing.recommendations && briefing.recommendations.length > 0 && (
                  <div>
                    <h5 className="text-xs font-bold uppercase tracking-wider text-[#8C959F] dark:text-[#8392A4] mb-2">
                      Immediate Priorities
                    </h5>
                    <ul className="space-y-1.5">
                      {briefing.recommendations.slice(0, 5).map((rec, idx) => (
                        <li
                          key={idx}
                          className="flex items-center space-x-2 text-xs text-[#0D1117] dark:text-[#F5F7FA]"
                        >
                          <Flame className="w-3.5 h-3.5 text-amber-500 flex-shrink-0" />
                          <span>{rec.title}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ) : (
              <div className="py-12 flex flex-col items-center justify-center space-y-2 text-[#8C959F]">
                <RefreshCw className="w-6 h-6 animate-spin text-[#2563EB]" />
                <span className="text-xs">Synthesizing executive briefing...</span>
              </div>
            )}

            <div className="mt-6 pt-4 border-t border-[#E2E8F0] dark:border-[#354252] flex justify-end">
              <button
                onClick={() => setShowBriefingModal(false)}
                className="px-4 py-1.5 rounded-lg bg-[#0D1117] hover:bg-[#1E293B] text-white dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] text-xs font-semibold shadow-2xs transition"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
