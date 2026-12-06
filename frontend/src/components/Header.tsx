import React from 'react';
import { Moon, Sun, Cpu, Plus, Menu, ArrowLeft } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import { useApp } from '../context/AppContext';
import { OmniactLogo } from './brand/OmniactLogo';

export const Header: React.FC = () => {
  const { theme, toggleTheme } = useTheme();
  const {
    currentView,
    setCurrentView,
    status,
    setStatusModalOpen,
    toggleSidebar,
    createNewConversation,
  } = useApp();

  const viewTitles: Record<string, { title: string; category: string }> = {
    chat: { title: 'Workspace', category: 'Workspace' },
    email: { title: 'Gmail & Communications', category: 'Connected & Intelligence' },
    tasks: { title: 'Task Execution & Schedule', category: 'Workspace' },
    automations: { title: 'Autonomous Schedules & Jobs', category: 'Automation' },
    files: { title: 'Documents & File Intelligence', category: 'Workspace' },
    knowledge: { title: 'Project Knowledge & RAG', category: 'Workspace' },
    memory: { title: 'Persistent Agent Memory', category: 'Administration' },
    research: { title: 'Web Intelligence & Browsing', category: 'Connected & Intelligence' },
    calendar: { title: 'Google Calendar Agenda', category: 'Workspace' },
    connectors: { title: 'Connected Apps & MCP', category: 'Connected & Intelligence' },
    approvals: { title: 'Action Security & Safe Undo', category: 'Administration' },
    developer: { title: 'AI Developer Mode', category: 'Automation' },
    studio: { title: 'Autonomous Workflow Studio', category: 'Automation' },
    performance: { title: 'Agent Telemetry & Metrics', category: 'Connected & Intelligence' },
  };

  const currentMeta = viewTitles[currentView] || { title: 'Workspace', category: 'Workspace' };
  const isChat = currentView === 'chat';

  return (
    <header className="h-14 border-b border-[#E2E8F0] dark:border-[#2D3748] bg-white/80 dark:bg-[#161C24]/85 backdrop-blur-md px-4 sm:px-6 flex items-center justify-between z-10 transition-colors flex-shrink-0 select-none">
      {/* Left: Subtle Menu Drawer Trigger & Exact Original OMNIACT Logo */}
      <div className="flex items-center space-x-3 min-w-0">
        <button
          onClick={toggleSidebar}
          aria-label="Toggle navigation drawer"
          title="Open Navigation Menu"
          className="p-1.5 rounded-lg text-[#64748B] hover:text-[#0D1117] dark:text-[#94A3B8] dark:hover:text-[#F8FAFC] hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
        >
          <Menu className="w-4 h-4 stroke-[2]" />
        </button>

        <div
          onClick={() => {
            if (!isChat) setCurrentView('chat');
          }}
          className={`flex items-center space-x-2.5 ${!isChat ? 'cursor-pointer hover:opacity-85 transition-opacity' : ''}`}
          title={!isChat ? "Return to Workspace" : undefined}
        >
          <OmniactLogo size="sm" />
          <span className="font-bold text-sm tracking-[0.16em] text-[#0D1117] dark:text-[#F8FAFC]">
            OMNIACT
          </span>
        </div>

        {/* View breadcrumb when in secondary view */}
        {!isChat && (
          <div className="flex items-center space-x-2 ml-1 truncate">
            <span className="text-[#CBD5E1] dark:text-[#475569]">/</span>
            <span className="text-xs font-medium text-[#475569] dark:text-[#94A3B8] truncate">
              {currentMeta.title}
            </span>
            <button
              onClick={() => setCurrentView('chat')}
              className="hidden sm:inline-flex items-center space-x-1 ml-2 px-2 py-0.5 rounded text-[11px] font-medium text-[#2563EB] dark:text-[#719CF5] hover:bg-blue-500/10 transition-colors"
              title="Return to Workspace Chat"
            >
              <ArrowLeft className="w-3 h-3" />
              <span>Workspace</span>
            </button>
          </div>
        )}
      </div>

      {/* Right: Minimal Essential Controls */}
      <div className="flex items-center space-x-1 sm:space-x-2">
        {/* New Session Button */}
        <button
          onClick={() => {
            createNewConversation();
            if (!isChat) setCurrentView('chat');
          }}
          title="New Session"
          className="flex items-center space-x-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium text-[#475569] hover:text-[#0D1117] dark:text-[#94A3B8] dark:hover:text-[#F8FAFC] hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
        >
          <Plus className="w-3.5 h-3.5 stroke-[2]" />
          <span className="hidden sm:inline">New</span>
        </button>

        {/* Model Status Pill */}
        <button
          onClick={() => setStatusModalOpen(true)}
          title="Inspect System & Model Diagnostics"
          className="flex items-center space-x-1.5 px-2.5 py-1.5 rounded-lg text-xs font-mono font-medium text-[#475569] hover:text-[#0D1117] dark:text-[#94A3B8] dark:hover:text-[#F8FAFC] hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
        >
          <Cpu className="w-3.5 h-3.5 text-[#2563EB] dark:text-[#719CF5]" />
          <span className="text-[11px]">{status?.ollama?.model || 'qwen3:8b'}</span>
          <span
            className={`w-1.5 h-1.5 rounded-full ${
              status?.ollama?.connected ? 'bg-emerald-500' : 'bg-amber-500'
            }`}
          />
        </button>

        {/* Theme Toggle */}
        <button
          onClick={toggleTheme}
          title={theme === 'light' ? 'Switch to Dark Mode' : 'Switch to Light Mode'}
          className="p-1.5 rounded-lg text-[#64748B] hover:text-[#0D1117] dark:text-[#94A3B8] dark:hover:text-[#F8FAFC] hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
        >
          {theme === 'light' ? <Moon className="w-3.5 h-3.5" /> : <Sun className="w-3.5 h-3.5 text-amber-400" />}
        </button>
      </div>
    </header>
  );
};
