import React, { useEffect, useState } from 'react';
import { Mail, Send, Search, CheckCircle2, AlertCircle, RefreshCw, PenSquare, Loader2, Sparkles, Inbox } from 'lucide-react';
import { api } from '../../api/client';
import { EmailItem } from '../../types';
import { useApp } from '../../context/AppContext';

export const EmailView: React.FC = () => {
  const { sendPromptToChat } = useApp();
  const [emails, setEmails] = useState<EmailItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedEmail, setSelectedEmail] = useState<EmailItem | null>(null);

  // Compose state
  const [composeOpen, setComposeOpen] = useState(false);
  const [to, setTo] = useState('');
  const [subject, setSubject] = useState('');
  const [body, setBody] = useState('');
  const [sending, setSending] = useState(false);
  const [sendResult, setSendResult] = useState<{ ok: boolean; msg: string } | null>(null);

  const fetchEmails = async (query = '') => {
    setLoading(true);
    try {
      const res = await api.searchEmails(query, 12);
      if (res.ok) {
        setEmails(res.messages || []);
        if (res.messages && res.messages.length > 0 && !selectedEmail) {
          setSelectedEmail(res.messages[0]);
        }
      }
    } catch (err: any) {
      console.error('Failed to fetch emails:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEmails();
  }, []);

  const handleSend = async () => {
    if (!to || !subject || !body) return;
    setSending(true);
    setSendResult(null);
    try {
      const res = await api.sendEmail(to, subject, body);
      if (res.ok) {
        setSendResult({ ok: true, msg: `Email sent via Gmail API! Message ID: ${res.message_id}` });
        setTimeout(() => {
          setComposeOpen(false);
          setTo('');
          setSubject('');
          setBody('');
          setSendResult(null);
          fetchEmails();
        }, 1500);
      } else {
        setSendResult({ ok: false, msg: 'Send not confirmed by Gmail API.' });
      }
    } catch (err: any) {
      setSendResult({ ok: false, msg: err.message || 'Failed to send email' });
    } finally {
      setSending(false);
    }
  };

  const handleDraft = async () => {
    if (!to || !subject || !body) return;
    setSending(true);
    setSendResult(null);
    try {
      const res = await api.draftEmail(to, subject, body);
      if (res.ok) {
        setSendResult({ ok: true, msg: `Draft created in Gmail! ID: ${res.draft_id}` });
        setTimeout(() => {
          setComposeOpen(false);
          setSendResult(null);
        }, 1500);
      }
    } catch (err: any) {
      setSendResult({ ok: false, msg: err.message || 'Failed to create draft' });
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-[#F8FAFC] dark:bg-[#1B222B] overflow-hidden">
      {/* Top action toolbar */}
      <div className="px-6 py-3.5 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between bg-white dark:bg-[#242D38] backdrop-blur-md">
        <div className="flex items-center space-x-3 flex-1 max-w-md">
          <div className="relative w-full">
            <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-[#8C959F]" />
            <input
              type="text"
              placeholder="Search Gmail messages..."
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && fetchEmails(searchQuery)}
              className="w-full text-xs pl-8 pr-3 py-1.5 rounded-lg bg-[#F1F5F9] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] focus:border-[#2563EB] text-[#0D1117] dark:text-[#F5F7FA] placeholder-[#8A9096] focus:outline-none"
            />
          </div>
          <button
            onClick={() => fetchEmails(searchQuery)}
            className="p-2 rounded-lg text-[#475569] hover:text-[#0D1117] hover:bg-[#F1F5F9] dark:text-[#B1BDCA] dark:hover:text-white dark:hover:bg-[#1A1D24] transition-colors"
            title="Refresh"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>

        <div className="flex items-center space-x-2.5">
          <button
            onClick={() => sendPromptToChat("Show my latest five Gmail messages and summarize them.")}
            className="hidden sm:flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-[#F1F5F9] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] hover:border-[#2563EB]/40 transition-all shadow-2xs"
          >
            <Sparkles className="w-3.5 h-3.5 text-[#2563EB] dark:text-[#3B82F6]" />
            <span>AI Inbox Summary</span>
          </button>

          <button
            onClick={() => setComposeOpen(true)}
            className="flex items-center space-x-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] text-white transition-colors shadow-2xs"
          >
            <PenSquare className="w-3.5 h-3.5" />
            <span>Compose Email</span>
          </button>
        </div>
      </div>

      {/* Main split view */}
      <div className="flex-1 flex overflow-hidden">
        {/* Email list */}
        <div className="w-full md:w-96 border-r border-[#E2E8F0] dark:border-[#354252] overflow-y-auto divide-y divide-[#E5E7EB] dark:divide-[#232630] bg-white dark:bg-[#242D38]">
          {loading ? (
            <div className="flex items-center justify-center p-8 text-xs text-[#475569] dark:text-[#B1BDCA] space-x-2">
              <Loader2 className="w-4 h-4 animate-spin text-[#2563EB]" />
              <span>Fetching from Gmail API...</span>
            </div>
          ) : emails.length === 0 ? (
            <div className="text-center p-12">
              <Inbox className="w-8 h-8 text-[#D1D5DB] dark:text-zinc-600 mx-auto mb-2" />
              <p className="text-xs text-[#475569] dark:text-[#B1BDCA]">No emails found.</p>
            </div>
          ) : (
            emails.map(msg => {
              const isSelected = selectedEmail?.id === msg.id;
              return (
                <div
                  key={msg.id}
                  onClick={() => setSelectedEmail(msg)}
                  className={`p-4 cursor-pointer transition-colors text-xs ${
                    isSelected
                      ? 'bg-blue-50/70 dark:bg-blue-600/10 border-l-2 border-[#2563EB] dark:border-[#3B82F6]'
                      : 'hover:bg-[#F8FAFC] dark:hover:bg-[#181A22]'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA] truncate pr-2">
                      {msg.from.replace(/<.*>/, '').trim() || msg.from}
                    </span>
                    <span className="text-[10px] text-[#8C959F] dark:text-[#8392A4] flex-shrink-0">{msg.date.split(' ').slice(0, 4).join(' ')}</span>
                  </div>
                  <h4 className="font-medium text-[#0D1117] dark:text-[#F5F7FA] truncate mb-1">{msg.subject || '(No Subject)'}</h4>
                  <p className="text-[11.5px] text-[#475569] dark:text-[#B1BDCA] line-clamp-2 leading-relaxed">
                    {msg.snippet}
                  </p>
                </div>
              );
            })
          )}
        </div>

        {/* Selected message viewer */}
        <div className="hidden md:flex flex-1 flex-col overflow-y-auto p-6 bg-[#F8FAFC] dark:bg-[#1B222B]">
          {selectedEmail ? (
            <div className="max-w-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] rounded-2xl p-6 shadow-subtle">
              <div className="border-b border-[#E2E8F0] dark:border-[#354252] pb-4 mb-4">
                <h2 className="text-base font-semibold text-[#0D1117] dark:text-[#F5F7FA] mb-2">
                  {selectedEmail.subject || '(No Subject)'}
                </h2>
                <div className="flex items-center justify-between text-xs text-[#475569] dark:text-[#B1BDCA]">
                  <div>
                    <span className="font-semibold text-[#0D1117] dark:text-[#B1BDCA]">From: </span>
                    <span>{selectedEmail.from}</span>
                  </div>
                  <span>{selectedEmail.date}</span>
                </div>
              </div>

              <div className="text-xs text-[#0D1117] dark:text-[#B1BDCA] whitespace-pre-wrap leading-relaxed">
                {selectedEmail.snippet}
              </div>

              <div className="mt-6 pt-4 border-t border-[#E2E8F0] dark:border-[#354252] flex items-center space-x-2">
                <button
                  onClick={() => {
                    setTo(selectedEmail.from.match(/<([^>]+)>/)?.[1] || selectedEmail.from);
                    setSubject(`Re: ${selectedEmail.subject}`);
                    setComposeOpen(true);
                  }}
                  className="px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] text-white transition-colors shadow-2xs"
                >
                  Reply
                </button>
                <button
                  onClick={() =>
                    sendPromptToChat(`Summarize this email from ${selectedEmail.from}: ${selectedEmail.snippet}`)
                  }
                  className="px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-[#F1F5F9] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] border border-[#E2E8F0] dark:border-[#354252] hover:border-[#2563EB]/40 transition-all shadow-2xs"
                >
                  Ask OMNIACT to Analyze
                </button>
              </div>
            </div>
          ) : (
            <div className="h-full flex items-center justify-center text-xs text-[#8C959F]">
              Select an email to view details
            </div>
          )}
        </div>
      </div>

      {/* Compose Email Modal */}
      {composeOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-xs">
          <div className="bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] rounded-2xl max-w-lg w-full shadow-2xl overflow-hidden">
            <div className="px-5 py-4 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between bg-[#F8FAFC] dark:bg-[#1B222B]">
              <span className="text-xs font-bold tracking-wide text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2">
                <Mail className="w-4 h-4 text-[#2563EB] dark:text-[#3B82F6]" />
                <span>Compose Gmail Message</span>
              </span>
              <button
                onClick={() => setComposeOpen(false)}
                className="text-[#475569] hover:text-[#0D1117] dark:text-[#B1BDCA] dark:hover:text-white text-xs p-1 rounded-md"
              >
                ✕
              </button>
            </div>

            <div className="p-5 space-y-3.5 text-xs">
              <div>
                <label className="block text-[11px] font-semibold text-[#475569] dark:text-[#B1BDCA] mb-1">To</label>
                <input
                  type="email"
                  placeholder="recipient@example.com"
                  value={to}
                  onChange={e => setTo(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-[#F8FAFC] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none focus:border-[#2563EB]"
                />
              </div>

              <div>
                <label className="block text-[11px] font-semibold text-[#475569] dark:text-[#B1BDCA] mb-1">Subject</label>
                <input
                  type="text"
                  placeholder="Subject line"
                  value={subject}
                  onChange={e => setSubject(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-[#F8FAFC] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none focus:border-[#2563EB]"
                />
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="block text-[11px] font-semibold text-[#475569] dark:text-[#B1BDCA]">Message Body</label>
                  <button
                    onClick={() => {
                      setComposeOpen(false);
                      sendPromptToChat(`Draft an email to ${to || 'colleague'} about: ${subject || 'project update'}`);
                    }}
                    className="text-[10.5px] font-medium text-[#2563EB] dark:text-[#3B82F6] hover:underline flex items-center space-x-1"
                  >
                    <Sparkles className="w-3 h-3" />
                    <span>Help compose with OMNIACT</span>
                  </button>
                </div>
                <textarea
                  rows={6}
                  placeholder="Write your email here..."
                  value={body}
                  onChange={e => setBody(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-[#F8FAFC] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none focus:border-[#2563EB] leading-relaxed resize-none"
                />
              </div>

              {sendResult && (
                <div
                  className={`p-3 rounded-xl text-xs flex items-center space-x-2 ${
                    sendResult.ok
                      ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-900'
                      : 'bg-rose-50 text-rose-700 dark:bg-rose-950/40 dark:text-rose-400 border border-rose-200 dark:border-rose-900'
                  }`}
                >
                  {sendResult.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
                  <span>{sendResult.msg}</span>
                </div>
              )}
            </div>

            <div className="px-5 py-3.5 border-t border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#1B222B] flex justify-between items-center">
              <button
                onClick={handleDraft}
                disabled={sending || !to || !subject || !body}
                className="px-3.5 py-1.5 rounded-lg text-xs font-medium text-[#475569] dark:text-[#B1BDCA] hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors disabled:opacity-50"
              >
                Save as Draft
              </button>
              <div className="flex items-center space-x-2">
                <button
                  onClick={() => setComposeOpen(false)}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium text-[#475569] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSend}
                  disabled={sending || !to || !subject || !body}
                  className="flex items-center space-x-1.5 px-4 py-1.5 rounded-lg text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] text-white transition-colors disabled:opacity-50 shadow-2xs"
                >
                  {sending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
                  <span>Send via Gmail</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
