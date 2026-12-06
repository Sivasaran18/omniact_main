import React, { useState } from 'react';
import { Check, ChevronDown, ChevronUp, Loader2, Sparkles, AlertTriangle, Clock, FileText, ShieldCheck, Mail } from 'lucide-react';
import { AgentStep } from '../../types';

interface StepperProps {
  steps: AgentStep[];
  isStreaming?: boolean;
  status?: 'completed' | 'failed' | 'blocked' | 'awaiting_approval' | 'partially_completed' | 'running' | 'draft_ready' | 'scheduled' | 'simulated' | 'actually_sent';
  messageContent?: string;
}

export const AgentActivityStepper: React.FC<StepperProps> = ({
  steps,
  isStreaming = false,
  status,
  messageContent = '',
}) => {
  const [expanded, setExpanded] = useState(isStreaming);

  React.useEffect(() => {
    if (isStreaming) {
      setExpanded(true);
    }
  }, [isStreaming]);

  if (!steps || steps.length === 0) return null;

  // Truthful status determination
  const contentLower = messageContent.toLowerCase();
  const isBlocked =
    status === 'blocked' ||
    (!isStreaming &&
      /not connected to omniact|open connected apps|not currently connected|is not connected|connection required|cannot directly access|do not have access|token expired|unauthorized|please configure your|missing required permission|permission required:/i.test(
        contentLower
      ));
  const isFailed =
    status === 'failed' ||
    (!isStreaming &&
      /execution error|tool failed|creation failed|failed to read|not sent:|no action executed:|no email sent:|could not interpret|schedule conflict detected|verification failed|verification error|deliverable verification|mandatory verification|research failed|research incomplete|could not verify|unable to verify|web search unavailable|verification unavailable/i.test(
        contentLower
      ));
  const isAwaiting =
    status === 'awaiting_approval' ||
    (!isStreaming && /queued approval|awaiting approval|awaiting user approval|\/approve|proposal queued|approval id:/i.test(contentLower));
  const isSimulated =
    status === 'simulated' ||
    (!isStreaming &&
      /simulated mock delivery|simulated execution|simulated mock id|safe mock mode/i.test(
        contentLower
      ));
  const isActuallySent =
    status === 'actually_sent' ||
    (!isStreaming &&
      /actually sent|real email dispatched|genuine gmail message id/i.test(
        contentLower
      ));
  const isDraftReady =
    status === 'draft_ready' ||
    (!isStreaming &&
      /draft ready|saved as draft|saved directly in your gmail drafts|email draft prepared|gmail draft created|draft email preview/i.test(
        contentLower
      ));
  const isScheduled =
    status === 'scheduled' ||
    (!isStreaming &&
      /autonomous schedule registered|registered autonomous scheduled|scheduled email delivery/i.test(
        contentLower
      ));
  const isInboxQuery =
    !isStreaming &&
    (/gmail search|inbox messages|recent emails|emails found|found \d+ messages|inbox query|search results for email/i.test(
      contentLower
    ) || steps.some(s => /search.*email|inbox/i.test(s.label || '')));
  const isDeliverableCreated =
    !isStreaming &&
    /deliverable location|verified pdf location|google doc created|google sheet created|pdf created & verified/i.test(
      contentLower
    );
  const isPartial =
    status === 'partially_completed' ||
    (!isStreaming && /partially completed|limited live coverage|limited research coverage/i.test(contentLower));

  let statusLabel = `Execution Complete (${steps.length} steps)`;
  let HeaderIcon = Sparkles;
  let iconColor = 'text-emerald-600 dark:text-emerald-400';

  if (isStreaming) {
    statusLabel = 'Agent Active Execution...';
    HeaderIcon = Loader2;
    iconColor = 'text-[#2563EB] animate-spin';
  } else if (isBlocked) {
    statusLabel = `Execution Blocked / Connection Required (${steps.length} steps)`;
    HeaderIcon = AlertTriangle;
    iconColor = 'text-amber-600 dark:text-amber-500';
  } else if (isFailed) {
    const isResearchFail = /research|search|verify/i.test(contentLower);
    statusLabel = isResearchFail
      ? `Research Incomplete / Verification Unavailable (${steps.length} steps)`
      : `Execution Incomplete / Failed (${steps.length} steps)`;
    HeaderIcon = AlertTriangle;
    iconColor = 'text-rose-600 dark:text-rose-500';
  } else if (isAwaiting) {
    statusLabel = `Awaiting User Approval (${steps.length} steps)`;
    HeaderIcon = Clock;
    iconColor = 'text-amber-600 dark:text-amber-500';
  } else if (isSimulated) {
    statusLabel = `Simulated Delivery (Safe Mock Mode) (${steps.length} steps)`;
    HeaderIcon = ShieldCheck;
    iconColor = 'text-indigo-600 dark:text-indigo-400';
  } else if (isActuallySent) {
    statusLabel = `Actually Sent via Gmail API (${steps.length} verified steps)`;
    HeaderIcon = Check;
    iconColor = 'text-emerald-600 dark:text-emerald-400';
  } else if (isDraftReady) {
    statusLabel = `Draft Ready for Review (${steps.length} steps)`;
    HeaderIcon = FileText;
    iconColor = 'text-[#2563EB] dark:text-[#3B82F6]';
  } else if (isScheduled) {
    statusLabel = `Scheduled Automation Active (${steps.length} steps)`;
    HeaderIcon = Clock;
    iconColor = 'text-purple-600 dark:text-purple-400';
  } else if (isDeliverableCreated) {
    statusLabel = `Deliverable Created & Verified (${steps.length} verified steps)`;
    HeaderIcon = Sparkles;
    iconColor = 'text-emerald-600 dark:text-emerald-400';
  } else if (isInboxQuery) {
    statusLabel = `Inbox Query Complete (${steps.length} steps)`;
    HeaderIcon = Mail;
    iconColor = 'text-[#2563EB] dark:text-[#3B82F6]';
  } else if (isPartial) {
    statusLabel = `Research Completed (Authoritative Sources & Limited Live Coverage)`;
    HeaderIcon = Sparkles;
    iconColor = 'text-[#2563EB] dark:text-[#3B82F6]';
  }

  const isWarningState = isBlocked || isFailed || isAwaiting;

  return (
    <div
      className={`mb-3.5 rounded-xl border ${
        isWarningState
          ? 'border-amber-200/80 dark:border-amber-900/40 bg-amber-50/30 dark:bg-amber-950/20'
          : isSimulated
          ? 'border-indigo-200/80 dark:border-indigo-900/40 bg-indigo-50/20 dark:bg-indigo-950/20'
          : 'border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC]/90 dark:bg-[#242D38]/90'
      } overflow-hidden text-xs transition-all shadow-subtle`}
    >
      {/* Header */}
      <button
        onClick={() => setExpanded(prev => !prev)}
        className="w-full px-3.5 py-2.5 flex items-center justify-between text-left hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors"
      >
        <div className="flex items-center space-x-2">
          <HeaderIcon className={`w-3.5 h-3.5 ${iconColor}`} />
          <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA]">{statusLabel}</span>
        </div>
        <div className="flex items-center space-x-1.5 text-[#475569] dark:text-[#B1BDCA]">
          <span className="text-[10.5px] font-mono font-medium">{steps.length} steps</span>
          {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
        </div>
      </button>

      {/* Steps List */}
      {expanded && (
        <div className="px-4 pb-3 pt-1 space-y-2 border-t border-[#E2E8F0] dark:border-[#354252]">
          {steps.map((step, idx) => {
            const isLast = idx === steps.length - 1;
            const isCurrentActive = isStreaming && isLast;
            const stepBlocked = !isStreaming && isLast && (isBlocked || isFailed);
            const stepAwaiting = !isStreaming && isLast && isAwaiting;
            const stepSimulated = !isStreaming && isLast && isSimulated;
            const stepActuallySent = !isStreaming && isLast && isActuallySent;
            const stepDraft = !isStreaming && isLast && isDraftReady;
            const stepScheduled = !isStreaming && isLast && isScheduled;

            return (
              <div key={step.id || idx} className="flex items-start space-x-2.5 text-[11.5px]">
                <div className="mt-0.5 flex-shrink-0">
                  {isCurrentActive ? (
                    <div className="w-3.5 h-3.5 rounded-full border-2 border-[#2563EB] border-t-transparent animate-spin" />
                  ) : stepBlocked ? (
                    <div className="w-3.5 h-3.5 rounded-full bg-amber-500/15 text-amber-600 dark:text-amber-400 flex items-center justify-center">
                      <AlertTriangle className="w-2.5 h-2.5 stroke-[2.5]" />
                    </div>
                  ) : stepAwaiting ? (
                    <div className="w-3.5 h-3.5 rounded-full bg-amber-500/15 text-amber-600 dark:text-amber-400 flex items-center justify-center">
                      <Clock className="w-2.5 h-2.5 stroke-[2.5]" />
                    </div>
                  ) : stepSimulated ? (
                    <div className="w-3.5 h-3.5 rounded-full bg-indigo-500/15 text-indigo-600 dark:text-indigo-400 flex items-center justify-center">
                      <ShieldCheck className="w-2.5 h-2.5 stroke-[2.5]" />
                    </div>
                  ) : stepActuallySent ? (
                    <div className="w-3.5 h-3.5 rounded-full bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 flex items-center justify-center">
                      <Check className="w-2.5 h-2.5 stroke-[2.5]" />
                    </div>
                  ) : stepDraft ? (
                    <div className="w-3.5 h-3.5 rounded-full bg-blue-500/15 text-blue-600 dark:text-blue-400 flex items-center justify-center">
                      <FileText className="w-2.5 h-2.5 stroke-[2.5]" />
                    </div>
                  ) : stepScheduled ? (
                    <div className="w-3.5 h-3.5 rounded-full bg-purple-500/15 text-purple-600 dark:text-purple-400 flex items-center justify-center">
                      <Clock className="w-2.5 h-2.5 stroke-[2.5]" />
                    </div>
                  ) : (
                    <div className="w-3.5 h-3.5 rounded-full bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 flex items-center justify-center">
                      <Check className="w-2.5 h-2.5 stroke-[2.5]" />
                    </div>
                  )}
                </div>
                <div className="flex-1 leading-snug">
                  <span
                    className={`${
                      isCurrentActive
                        ? 'text-[#2563EB] dark:text-[#3B82F6] font-semibold'
                        : stepBlocked || stepAwaiting
                        ? 'text-amber-700 dark:text-amber-400 font-medium'
                        : stepSimulated
                        ? 'text-indigo-700 dark:text-indigo-400 font-medium'
                        : stepActuallySent
                        ? 'text-emerald-700 dark:text-emerald-400 font-medium'
                        : stepDraft
                        ? 'text-[#2563EB] dark:text-[#3B82F6] font-medium'
                        : stepScheduled
                        ? 'text-purple-700 dark:text-purple-400 font-medium'
                        : 'text-[#475569] dark:text-[#B1BDCA]'
                    }`}
                  >
                    {step.label || step.phase}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
