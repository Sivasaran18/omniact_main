import React, { useState, useEffect } from 'react';
import { useApp } from './context/AppContext';
import { Sidebar } from './components/Sidebar';
import { Header } from './components/Header';
import { StatusModal } from './components/StatusModal';
import { DocumentPreviewModal } from './components/chat/DocumentPreviewModal';
import { LandingPage } from './landing/LandingPage';

import { ChatView } from './components/chat/ChatView';
import { EmailView } from './components/email/EmailView';
import { TasksView } from './components/tasks/TasksView';
import { AutomationsView } from './components/automations/AutomationsView';
import { FilesView } from './components/files/FilesView';
import { KnowledgeView } from './components/knowledge/KnowledgeView';
import { MemoryView } from './components/memory/MemoryView';
import { ResearchView } from './components/research/ResearchView';
import { CalendarView } from './components/calendar/CalendarView';
import { ApprovalsView } from './components/approvals/ApprovalsView';
import { ConnectedAppsView } from './components/connectors/ConnectedAppsView';
import { DeveloperModeView } from './components/developer/DeveloperModeView';
import { WorkflowStudioView } from './components/studio/WorkflowStudioView';
import { PerformanceDashboardView } from './components/performance/PerformanceDashboardView';

export const AppContent: React.FC = () => {
  const { currentView } = useApp();

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#F4F6F8] dark:bg-[#101419] text-[#0D1117] dark:text-[#F5F7FA] select-none transition-colors duration-200">
      {/* Navigation Sidebar */}
      <Sidebar />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col h-full min-w-0 overflow-hidden bg-[#F8FAFC] dark:bg-[#1B222B]">
        <Header />

        <main className="flex-1 flex flex-col h-full min-h-0 overflow-hidden bg-[#F8FAFC] dark:bg-[#1B222B]">
          {currentView === 'chat' && <ChatView />}
          {currentView === 'email' && <EmailView />}
          {currentView === 'tasks' && <TasksView />}
          {currentView === 'automations' && <AutomationsView />}
          {currentView === 'files' && <FilesView />}
          {currentView === 'knowledge' && <KnowledgeView />}
          {currentView === 'memory' && <MemoryView />}
          {currentView === 'research' && <ResearchView />}
          {currentView === 'calendar' && <CalendarView />}
          {currentView === 'approvals' && <ApprovalsView />}
          {currentView === 'connectors' && <ConnectedAppsView />}
          {currentView === 'developer' && <DeveloperModeView />}
          {currentView === 'studio' && <WorkflowStudioView />}
          {currentView === 'performance' && <PerformanceDashboardView />}
        </main>
      </div>

      {/* Global Modals */}
      <StatusModal />
      <DocumentPreviewModal />
    </div>
  );
};

export const App: React.FC = () => {
  const [route, setRoute] = useState<'landing' | 'app'>(() => {
    if (typeof window === 'undefined') return 'landing';
    const path = window.location.pathname.toLowerCase();
    const hash = window.location.hash.toLowerCase();
    const search = window.location.search.toLowerCase();
    if (path.startsWith('/app') || hash.includes('/app') || search.includes('route=app') || search.includes('view=app')) {
      return 'app';
    }
    return 'landing';
  });

  useEffect(() => {
    const handlePopState = () => {
      const path = window.location.pathname.toLowerCase();
      const hash = window.location.hash.toLowerCase();
      const search = window.location.search.toLowerCase();
      if (path.startsWith('/app') || hash.includes('/app') || search.includes('route=app') || search.includes('view=app')) {
        setRoute('app');
      } else {
        setRoute('landing');
      }
    };

    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  const handleLaunchApp = () => {
    if (typeof window !== 'undefined') {
      window.history.pushState({}, '', '/app');
      setRoute('app');
      window.scrollTo({ top: 0, behavior: 'instant' });
    }
  };

  if (route === 'landing') {
    return <LandingPage onLaunchApp={handleLaunchApp} />;
  }

  return <AppContent />;
};

export default App;
