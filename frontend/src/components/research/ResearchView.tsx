import React, { useState } from 'react';
import { Search, Globe, ExternalLink, Loader2, Sparkles, BookOpen, AlertCircle } from 'lucide-react';
import { api } from '../../api/client';
import { SearchResultItem } from '../../types';
import { useApp } from '../../context/AppContext';

export const ResearchView: React.FC = () => {
  const { sendPromptToChat } = useApp();
  const [query, setQuery] = useState('');
  const [url, setUrl] = useState('');
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [browserContent, setBrowserContent] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<'search' | 'browse'>('search');

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    setBrowserContent(null);
    try {
      const res = await api.searchWeb(query.trim());
      setResults(res.results || []);
    } catch (err: any) {
      setError(err.message || 'Search failed');
    } finally {
      setLoading(false);
    }
  };

  const handleBrowse = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;
    setLoading(true);
    setError(null);
    setResults([]);
    try {
      const res = await api.browsePage(url.trim());
      if (res.ok) {
        setBrowserContent(res.text || 'Page loaded without text content');
      } else {
        setError(res.error || 'Failed to read page');
      }
    } catch (err: any) {
      setError(err.message || 'Browse failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-[#F8FAFC] dark:bg-[#1B222B] overflow-hidden">
      {/* Search Header */}
      <div className="p-6 border-b border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] backdrop-blur-md">
        <div className="max-w-3xl mx-auto space-y-4">
          <div className="flex items-center space-x-2">
            <button
              onClick={() => { setMode('search'); setError(null); }}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                mode === 'search'
                  ? 'bg-[#0D1117] dark:bg-white text-white dark:text-[#0D1117] shadow-2xs'
                  : 'bg-[#F1F5F9] dark:bg-[#2E3A48] text-[#475569] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white'
              }`}
            >
              Live Web Search
            </button>
            <button
              onClick={() => { setMode('browse'); setError(null); }}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                mode === 'browse'
                  ? 'bg-[#0D1117] dark:bg-white text-white dark:text-[#0D1117] shadow-2xs'
                  : 'bg-[#F1F5F9] dark:bg-[#2E3A48] text-[#475569] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white'
              }`}
            >
              Browse Webpage
            </button>
          </div>

          {mode === 'search' ? (
            <form onSubmit={handleSearch} className="flex items-center space-x-2">
              <div className="relative flex-1">
                <Search className="w-4 h-4 absolute left-3.5 top-3 text-[#8C959F]" />
                <input
                  type="text"
                  placeholder="Enter search query (e.g. 'deepseek v3 benchmarks' or 'mac mini m4 review')..."
                  value={query}
                  onChange={e => setQuery(e.target.value)}
                  className="w-full text-xs sm:text-sm pl-10 pr-3 py-2.5 rounded-xl bg-white dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] focus:border-[#2563EB] text-[#0D1117] dark:text-[#F5F7FA] placeholder-[#8A9096] focus:outline-none shadow-subtle"
                />
              </div>
              <button
                type="submit"
                disabled={loading || !query.trim()}
                className="px-5 py-2.5 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] disabled:opacity-40 text-white transition-colors flex items-center space-x-1.5 flex-shrink-0 shadow-2xs"
              >
                {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Search className="w-3.5 h-3.5" />}
                <span>Search</span>
              </button>
            </form>
          ) : (
            <form onSubmit={handleBrowse} className="flex items-center space-x-2">
              <div className="relative flex-1">
                <Globe className="w-4 h-4 absolute left-3.5 top-3 text-[#8C959F]" />
                <input
                  type="url"
                  placeholder="https://example.com/article"
                  value={url}
                  onChange={e => setUrl(e.target.value)}
                  className="w-full text-xs sm:text-sm pl-10 pr-3 py-2.5 rounded-xl bg-white dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] focus:border-[#2563EB] text-[#0D1117] dark:text-[#F5F7FA] placeholder-[#8A9096] focus:outline-none shadow-subtle"
                />
              </div>
              <button
                type="submit"
                disabled={loading || !url.trim()}
                className="px-5 py-2.5 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] disabled:opacity-40 text-white transition-colors flex items-center space-x-1.5 flex-shrink-0 shadow-2xs"
              >
                {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <BookOpen className="w-3.5 h-3.5" />}
                <span>Fetch Page</span>
              </button>
            </form>
          )}

          {error && (
            <div className="p-3 rounded-xl text-xs bg-rose-50 text-rose-700 dark:bg-rose-950/40 dark:text-rose-400 border border-rose-200 dark:border-rose-900 flex items-center space-x-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0 text-rose-600 dark:text-rose-400" />
              <span>{error}</span>
            </div>
          )}
        </div>
      </div>

      {/* Results View */}
      <div className="flex-1 overflow-y-auto p-6">
        <div className="max-w-3xl mx-auto space-y-3.5">
          {loading ? (
            <div className="text-center py-16 text-xs text-[#475569] dark:text-[#B1BDCA] flex items-center justify-center space-x-2">
              <Loader2 className="w-4 h-4 animate-spin text-[#2563EB]" />
              <span>Querying live web sources...</span>
            </div>
          ) : results.length > 0 ? (
            <>
              <div className="flex items-center justify-between pb-2">
                <span className="text-xs font-semibold text-[#475569] dark:text-[#B1BDCA]">{results.length} live results found</span>
                <button
                  onClick={() =>
                    sendPromptToChat(`Analyze and synthesize these live web results for "${query}":\n` +
                      results.map(r => `- ${r.title}: ${r.body}`).join('\n')
                    )
                  }
                  className="flex items-center space-x-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-blue-50 text-blue-700 hover:bg-blue-100 dark:bg-blue-950/40 dark:text-blue-400 border border-blue-200 dark:border-blue-900 transition-colors shadow-2xs"
                >
                  <Sparkles className="w-3.5 h-3.5 text-[#2563EB] dark:text-[#3B82F6]" />
                  <span>Synthesize in Chat</span>
                </button>
              </div>

              {results.map((item, idx) => (
                <div
                  key={idx}
                  className="p-4 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] hover:border-[#2563EB]/40 transition-all text-xs shadow-2xs hover:shadow-card"
                >
                  <a
                    href={item.href}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-semibold text-[#2563EB] dark:text-[#3B82F6] hover:underline flex items-center space-x-1 mb-1 text-xs sm:text-sm"
                  >
                    <span>{item.title}</span>
                    <ExternalLink className="w-3 h-3 flex-shrink-0" />
                  </a>
                  <p className="text-[11px] font-mono text-[#8C959F] mb-2 truncate">{item.href}</p>
                  <p className="text-[#0D1117] dark:text-[#F5F7FA] leading-relaxed font-normal">{item.body}</p>
                </div>
              ))}
            </>
          ) : browserContent ? (
            <div className="p-6 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-xs shadow-subtle">
              <div className="flex items-center justify-between pb-3 border-b border-[#E2E8F0] dark:border-[#354252] mb-3">
                <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA]">Page Content</span>
                <button
                  onClick={() =>
                    sendPromptToChat(`Summarize this webpage content from ${url}:\n\n` + browserContent.slice(0, 3000))
                  }
                  className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-blue-50 text-blue-700 hover:bg-blue-100 dark:bg-blue-950/40 dark:text-blue-400 border border-blue-200 dark:border-blue-900 shadow-2xs"
                >
                  <Sparkles className="w-3.5 h-3.5 text-[#2563EB]" />
                  <span>Summarize in Chat</span>
                </button>
              </div>
              <pre className="whitespace-pre-wrap font-sans leading-relaxed text-[#0D1117] dark:text-[#B1BDCA] max-h-[60vh] overflow-y-auto">
                {browserContent}
              </pre>
            </div>
          ) : (
            <div className="text-center py-20">
              <Globe className="w-9 h-9 text-[#D1D5DB] dark:text-zinc-700 mx-auto mb-2" />
              <p className="text-xs font-medium text-[#8C959F]">Search the live web or browse allowed URLs.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
