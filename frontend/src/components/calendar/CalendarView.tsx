import React, { useEffect, useState } from 'react';
import { Calendar as CalendarIcon, Plus, Clock, Loader2, AlertCircle } from 'lucide-react';
import { api } from '../../api/client';
import { CalendarItem } from '../../types';
import { useApp } from '../../context/AppContext';

export const CalendarView: React.FC = () => {
  const { status } = useApp();
  const [events, setEvents] = useState<CalendarItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [desc, setDesc] = useState('');
  const [saving, setSaving] = useState(false);
  const [saveResult, setSaveResult] = useState<string | null>(null);

  const fetchEvents = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getCalendarEvents(15);
      if (res.ok) {
        setEvents(res.events || []);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to fetch calendar events');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEvents();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title || !startDate || !endDate) return;
    setSaving(true);
    setSaveResult(null);
    try {
      const startIso = startDate.includes('+') ? startDate : `${startDate}:00+05:30`;
      const endIso = endDate.includes('+') ? endDate : `${endDate}:00+05:30`;
      const res = await api.createCalendarEvent(title, startIso, endIso, desc);
      if (res.ok) {
        setSaveResult('Event created successfully in Google Calendar!');
        setTimeout(() => {
          setCreateOpen(false);
          setTitle('');
          setStartDate('');
          setEndDate('');
          setDesc('');
          setSaveResult(null);
          fetchEvents();
        }, 1500);
      }
    } catch (err: any) {
      setSaveResult(`Error: ${err.message || 'Failed to create event'}`);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-[#F8FAFC] dark:bg-[#1B222B] overflow-hidden">
      {/* Header toolbar */}
      <div className="px-6 py-4 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between bg-white dark:bg-[#242D38]">
        <div>
          <h2 className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2">
            <CalendarIcon className="w-4 h-4 text-[#2563EB] dark:text-[#3B82F6]" />
            <span>Google Calendar Agenda</span>
          </h2>
          <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA]">
            {status?.google.connected ? 'Connected with verified Google Calendar OAuth' : 'OAuth connection needed'}
          </p>
        </div>

        <button
          onClick={() => setCreateOpen(true)}
          className="flex items-center space-x-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] text-white transition-colors shadow-2xs"
        >
          <Plus className="w-3.5 h-3.5" />
          <span>New Event</span>
        </button>
      </div>

      {/* Events List */}
      <div className="flex-1 overflow-y-auto p-6">
        <div className="max-w-3xl mx-auto space-y-3">
          {error && (
            <div className="p-3 rounded-xl text-xs bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-400 border border-rose-200 dark:border-rose-900 flex items-center space-x-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0 text-rose-600 dark:text-rose-400" />
              <span>{error}</span>
            </div>
          )}

          {loading ? (
            <div className="text-center py-16 text-xs text-[#475569] dark:text-[#B1BDCA] flex items-center justify-center space-x-2">
              <Loader2 className="w-4 h-4 animate-spin text-[#2563EB]" />
              <span>Retrieving calendar agenda...</span>
            </div>
          ) : events.length === 0 ? (
            <div className="text-center py-16">
              <CalendarIcon className="w-9 h-9 text-[#D1D5DB] dark:text-zinc-700 mx-auto mb-2" />
              <p className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA]">No upcoming calendar events scheduled.</p>
            </div>
          ) : (
            events.map(ev => (
              <div
                key={ev.id}
                className="p-4 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between text-xs shadow-subtle hover:border-[#2563EB]/40 transition-all"
              >
                <div>
                  <h3 className="font-semibold text-[#0D1117] dark:text-[#F5F7FA] mb-1 sm:text-sm">{ev.summary}</h3>
                  <div className="flex items-center space-x-2 text-[11px] text-[#475569] dark:text-[#B1BDCA]">
                    <Clock className="w-3.5 h-3.5 text-[#2563EB] dark:text-[#3B82F6]" />
                    <span>
                      {ev.start?.dateTime || ev.start?.date || 'Unspecified'} — {ev.end?.dateTime || ev.end?.date || ''}
                    </span>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Create Event Modal */}
      {createOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-xs">
          <div className="bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] rounded-2xl max-w-md w-full shadow-2xl p-6 text-xs">
            <h3 className="text-sm font-bold text-[#0D1117] dark:text-[#F5F7FA] mb-4 flex items-center space-x-2">
              <CalendarIcon className="w-4 h-4 text-[#2563EB] dark:text-[#3B82F6]" />
              <span>Schedule Calendar Event</span>
            </h3>

            <form onSubmit={handleCreate} className="space-y-3.5">
              <div>
                <label className="block text-[11px] font-semibold text-[#475569] dark:text-[#B1BDCA] mb-1">Event Title</label>
                <input
                  type="text"
                  placeholder="OMNIACT Team Briefing"
                  value={title}
                  onChange={e => setTitle(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-[#F8FAFC] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none focus:border-[#2563EB]"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label className="block text-[11px] font-semibold text-[#475569] dark:text-[#B1BDCA] mb-1">Start Time</label>
                  <input
                    type="datetime-local"
                    value={startDate}
                    onChange={e => setStartDate(e.target.value)}
                    className="w-full px-2.5 py-2 rounded-lg bg-[#F8FAFC] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none focus:border-[#2563EB] text-[11px]"
                    required
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-[#475569] dark:text-[#B1BDCA] mb-1">End Time</label>
                  <input
                    type="datetime-local"
                    value={endDate}
                    onChange={e => setEndDate(e.target.value)}
                    className="w-full px-2.5 py-2 rounded-lg bg-[#F8FAFC] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none focus:border-[#2563EB] text-[11px]"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-[11px] font-semibold text-[#475569] dark:text-[#B1BDCA] mb-1">Description (optional)</label>
                <textarea
                  rows={2}
                  placeholder="Meeting agenda notes..."
                  value={desc}
                  onChange={e => setDesc(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-[#F8FAFC] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none focus:border-[#2563EB] resize-none"
                />
              </div>

              {saveResult && (
                <div className="p-3 rounded-lg text-xs bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-900">
                  {saveResult}
                </div>
              )}

              <div className="flex justify-end space-x-2 pt-3 border-t border-[#E2E8F0] dark:border-[#354252]">
                <button
                  type="button"
                  onClick={() => setCreateOpen(false)}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium text-[#475569] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving || !title || !startDate || !endDate}
                  className="px-4 py-1.5 rounded-lg text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] text-white disabled:opacity-40 transition-colors shadow-2xs"
                >
                  {saving ? 'Creating...' : 'Create Event'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
