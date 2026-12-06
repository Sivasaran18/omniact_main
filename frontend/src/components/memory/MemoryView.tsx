import React, { useEffect, useState } from 'react';
import { Brain, Plus, Trash2, Search } from 'lucide-react';
import { api } from '../../api/client';
import { MemoryItem } from '../../types';

export const MemoryView: React.FC = () => {
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState('');
  const [key, setKey] = useState('');
  const [value, setValue] = useState('');
  const [saving, setSaving] = useState(false);

  const fetchMemories = async (q = '') => {
    setLoading(true);
    try {
      const res = await api.getMemories(q);
      setMemories(res.memories || []);
    } catch (err) {
      console.error('Failed to fetch memories:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMemories();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!key.trim() || !value.trim()) return;
    setSaving(true);
    try {
      await api.saveMemory(key.trim(), value.trim());
      setKey('');
      setValue('');
      fetchMemories();
    } catch (err) {
      console.error('Failed to save memory:', err);
    } finally {
      setSaving(false);
    }
  };

  const handleForget = async (memKey: string) => {
    try {
      await api.forgetMemory(memKey);
      fetchMemories();
    } catch (err) {
      console.error('Failed to forget memory:', err);
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-[#F8FAFC] dark:bg-[#1B222B] overflow-hidden">
      {/* Header bar */}
      <div className="px-6 py-4 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between bg-white dark:bg-[#242D38] backdrop-blur-md">
        <div>
          <h2 className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2">
            <Brain className="w-4 h-4 text-[#2563EB] dark:text-[#3B82F6]" />
            <span>OMNIACT Persistent Memory</span>
          </h2>
          <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA]">
            Durable preferences and facts stored in SQLite across sessions.
          </p>
        </div>

        <div className="relative w-64">
          <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-[#8C959F]" />
          <input
            type="text"
            placeholder="Search memory..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && fetchMemories(search)}
            className="w-full text-xs pl-8 pr-3 py-1.5 rounded-lg bg-[#F1F5F9] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] focus:border-[#2563EB] text-[#0D1117] dark:text-[#F5F7FA] placeholder-[#8A9096] focus:outline-none"
          />
        </div>
      </div>

      {/* Memory Form */}
      <div className="p-6 border-b border-[#E2E8F0] dark:border-[#354252] bg-white/60 dark:bg-[#242D38]/60 backdrop-blur-xs">
        <form onSubmit={handleSave} className="max-w-3xl mx-auto flex flex-col sm:flex-row items-center gap-2.5">
          <input
            type="text"
            placeholder="Preference key (e.g. 'work_hours' or 'favorite_airline')..."
            value={key}
            onChange={e => setKey(e.target.value)}
            className="w-full sm:w-1/3 text-xs sm:text-sm px-4 py-2.5 rounded-xl bg-white dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] focus:border-[#2563EB] text-[#0D1117] dark:text-[#F5F7FA] placeholder-[#8A9096] focus:outline-none shadow-subtle"
          />
          <input
            type="text"
            placeholder="Value or fact (e.g. '9 AM - 6 PM IST')..."
            value={value}
            onChange={e => setValue(e.target.value)}
            className="w-full sm:flex-1 text-xs sm:text-sm px-4 py-2.5 rounded-xl bg-white dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] focus:border-[#2563EB] text-[#0D1117] dark:text-[#F5F7FA] placeholder-[#8A9096] focus:outline-none shadow-subtle"
          />
          <button
            type="submit"
            disabled={saving || !key.trim() || !value.trim()}
            className="w-full sm:w-auto px-4 py-2.5 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] disabled:opacity-40 text-white transition-colors flex items-center justify-center space-x-1.5 flex-shrink-0 shadow-2xs"
          >
            <Plus className="w-4 h-4" />
            <span>Store Fact</span>
          </button>
        </form>
      </div>

      {/* Memory Cards */}
      <div className="flex-1 overflow-y-auto p-6">
        <div className="max-w-3xl mx-auto space-y-2.5">
          {loading ? (
            <div className="text-center py-12 text-xs text-[#8C959F]">Loading memory records...</div>
          ) : memories.length === 0 ? (
            <div className="text-center py-16">
              <Brain className="w-9 h-9 text-[#D1D5DB] dark:text-zinc-700 mx-auto mb-2" />
              <p className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA]">No stored preferences yet.</p>
              <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA] mt-1">
                Tell OMNIACT "Remember that I prefer morning flights" in chat or add above!
              </p>
            </div>
          ) : (
            memories.map((mem, idx) => (
              <div
                key={idx}
                className="p-4 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between shadow-subtle hover:border-[#2563EB]/40 transition-all text-xs"
              >
                <div className="truncate mr-4 flex items-center space-x-2">
                  <span className="font-mono text-[11px] font-semibold text-[#2563EB] dark:text-[#3B82F6] bg-blue-50 dark:bg-blue-600/10 px-2 py-0.5 rounded-md border border-blue-200 dark:border-blue-500/20">
                    {mem.key}
                  </span>
                  <span className="text-[#0D1117] dark:text-[#F5F7FA] font-medium">{mem.value}</span>
                </div>
                <button
                  onClick={() => handleForget(mem.key)}
                  className="p-1.5 rounded-lg text-[#8C959F] hover:text-rose-600 hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
                  title="Forget memory"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
