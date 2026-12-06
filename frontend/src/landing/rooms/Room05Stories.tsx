import React, { useEffect, useRef, useState } from 'react';
import {
  BookOpen,
  GraduationCap,
  Wrench,
  Briefcase,
  Calendar,
  Users,
  Cpu,
  Search,
  CheckCircle2,
  FileCode2,
  Mail,
  Clock,
  Database,
  ArrowRight,
  Sparkles,
} from 'lucide-react';

export const Room05Stories: React.FC = () => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [scrollProgress, setScrollProgress] = useState(0);
  const [activeStoryIdx, setActiveStoryIdx] = useState(0);

  const stories = [
    {
      num: '01',
      role: 'The Researcher',
      headline: 'Follow the evidence.',
      description: 'Abstract fragments of live web data, corporate registries, and citation filings merge seamlessly into a verified executive briefing with zero hallucinations.',
      icon: BookOpen,
      tag: 'GROUNDED WEB INVESTIGATION',
    },
    {
      num: '02',
      role: 'The Student',
      headline: 'Turn knowledge into something you can present.',
      description: 'Complex lecture syllabi and research papers expand in depth into structured, 16:9 presentation slides with custom themes and boardroom typography.',
      icon: GraduationCap,
      tag: 'PRESENTATION SYNTHESIS (PPTX)',
    },
    {
      num: '03',
      role: 'The Builder',
      headline: 'From possibility to execution.',
      description: 'Blueprint lines draw a directed acyclic execution graph, translating technical specifications into terminal commands and verified repository commits.',
      icon: Wrench,
      tag: 'DAG ORCHESTRATION & MCP',
    },
    {
      num: '04',
      role: 'The Professional',
      headline: 'Create. Connect. Communicate.',
      description: 'Formulate financial projections in Excel, review the verified deliverable, and dispatch an executive summary via authorized Google Workspace connectors.',
      icon: Briefcase,
      tag: 'SPREADSHEET & GMAIL WORKSPACE',
    },
    {
      num: '05',
      role: 'The Planner',
      headline: 'Give tomorrow a structure.',
      description: 'A flowing timeline organizes ambiguous priorities, recurring calendar audits, and early morning briefings into an autonomous daily routine.',
      icon: Calendar,
      tag: 'PERSISTENT CRON SCHEDULER',
    },
    {
      num: '06',
      role: 'The Team',
      headline: 'Knowledge that moves together.',
      description: 'Multiple distributed sources—Google Drive files, local documentation, and team notes—converge into a unified, privacy-first vector knowledge network.',
      icon: Users,
      tag: 'TEAM RAG REPOSITORY',
    },
    {
      num: '07',
      role: 'The Operator',
      headline: 'Many capabilities. One intention.',
      description: 'All previous capabilities converge. Local neural models, automated workflows, and human control gates unite into one cohesive spatial intelligence operating system.',
      icon: Cpu,
      tag: 'SPATIAL INTELLIGENCE OS',
    },
  ];

  useEffect(() => {
    const handleScroll = () => {
      if (!containerRef.current) return;
      const rect = containerRef.current.getBoundingClientRect();
      const totalScrollable = rect.height - window.innerHeight;
      if (totalScrollable <= 0) return;

      const scrolled = -rect.top;
      const progress = Math.max(0, Math.min(1, scrolled / totalScrollable));
      setScrollProgress(progress);

      const idx = Math.min(stories.length - 1, Math.floor(progress * stories.length));
      setActiveStoryIdx(idx);
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    handleScroll();
    return () => window.removeEventListener('scroll', handleScroll);
  }, [stories.length]);

  // Horizontal travel distance: 7 scenes, so translate up to 600vw (6 viewports)
  const translateX = -(scrollProgress * 600);

  return (
    <section
      id="room-05"
      ref={containerRef}
      className="relative h-[500vh] w-full bg-[#090C10] text-[#F5F7FA] border-t border-[#354252]/40"
    >
      {/* Pinned 100vh Viewport */}
      <div className="sticky top-0 h-screen w-full flex flex-col justify-between py-10 px-6 sm:px-12 lg:px-20 overflow-hidden">
        
        {/* Top Header & Precision Mechanical Odometer Counter */}
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 max-w-7xl mx-auto w-full z-20">
          <div>
            <div className="flex items-center space-x-3 mb-2">
              <span className="font-mono text-xs text-[#719CF5] tracking-[0.25em] uppercase">
                ROOM 05 — POSSIBILITIES IN MOTION
              </span>
              <span className="w-12 h-px bg-[#354252]" />
              <span className="font-mono text-[11px] text-[#8392A4] uppercase tracking-wider">
                SEVEN CINEMATIC STORIES
              </span>
            </div>
            <h2 className="font-serif text-3xl sm:text-5xl text-[#F5F7FA] font-normal tracking-tight">
              Seven lives. One intelligence.
            </h2>
          </div>

          {/* Precision Odometer Counter */}
          <div className="font-mono text-xs text-[#719CF5] px-4 py-2 rounded-full bg-[#171D25] border border-[#354252] shadow-2xs self-start sm:self-auto flex items-center space-x-3">
            <div className="flex items-center">
              <span className="font-bold text-sm text-[#F5F7FA]">0{activeStoryIdx + 1}</span>
              <span className="text-[#8392A4] mx-1">/</span>
              <span className="text-[#8392A4]">07</span>
            </div>
            <span className="w-px h-3 bg-[#354252]" />
            <span className="text-[#719CF5] uppercase tracking-wider font-semibold">
              {stories[activeStoryIdx].role}
            </span>
          </div>
        </div>

        {/* =========================================================================
            HORIZONTAL SCROLL CANVAS (700vw Track)
            Translates horizontally based on vertical scroll progress
            ========================================================================= */}
        <div className="w-full flex-1 flex items-center my-auto overflow-visible">
          <div
            className="flex items-center transition-transform duration-75 will-change-transform"
            style={{
              transform: `translateX(${translateX}vw)`,
            }}
          >
            {/* ----------------------------------------------------
                SCENE 01: The Researcher (Evidence fragments into doc, headline on left)
                ---------------------------------------------------- */}
            <div className="w-[100vw] flex-shrink-0 px-6 sm:px-16 lg:px-24 flex items-center justify-center">
              <div className="max-w-6xl w-full grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
                <div className="lg:col-span-5 space-y-6">
                  <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
                    01 // THE RESEARCHER
                  </span>
                  <h3 className="font-serif text-4xl sm:text-6xl text-[#F5F7FA] font-normal tracking-tight leading-tight">
                    Follow the evidence.
                  </h3>
                  <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
                    Abstract fragments of web data, registry filings, and source citations merge into a verified executive briefing with zero hallucinations.
                  </p>
                </div>
                <div className="lg:col-span-7 relative p-8 sm:p-10 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated">
                  <div className="font-mono text-xs text-[#719CF5] pb-3 mb-4 border-b border-[#354252]/60">
                    EVIDENCE CONVERGENCE ENGINE
                  </div>
                  <div className="space-y-3 font-mono text-xs">
                    <div className="p-3 rounded-xl bg-[#101419] border border-[#354252] text-[#B1BDCA] flex items-center justify-between">
                      <span>Source: Ministry of Corporate Affairs</span>
                      <span className="text-emerald-400">99.8% Grounded</span>
                    </div>
                    <div className="p-3 rounded-xl bg-[#101419] border border-[#354252] text-[#B1BDCA] flex items-center justify-between">
                      <span>Source: Verified SEC EDGAR Disclosures</span>
                      <span className="text-emerald-400">100% Corroborated</span>
                    </div>
                    <div className="p-4 rounded-xl bg-[#242D38] border border-[#719CF5] text-[#F5F7FA] shadow-glow-cobalt/20">
                      <div className="text-[#719CF5] font-bold mb-1">Synthesized Executive Briefing</div>
                      <div className="text-[11px] text-[#8392A4]">All assertions linked directly to authenticated URLs.</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* ----------------------------------------------------
                SCENE 02: The Student (Expanding presentation slides in depth, headline on right)
                ---------------------------------------------------- */}
            <div className="w-[100vw] flex-shrink-0 px-6 sm:px-16 lg:px-24 flex items-center justify-center">
              <div className="max-w-6xl w-full grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
                <div className="lg:col-span-7 relative p-8 sm:p-10 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated order-2 lg:order-1">
                  <div className="font-mono text-xs text-[#719CF5] pb-3 mb-4 border-b border-[#354252]/60">
                    SLIDE DECK SYNTHESIS (PPTX)
                  </div>
                  <div className="grid grid-cols-3 gap-3">
                    <div className="aspect-video rounded-xl bg-[#101419] border border-[#719CF5] p-3 flex flex-col justify-between shadow-glow-cobalt/20">
                      <div className="w-1/2 h-1.5 bg-[#719CF5] rounded" />
                      <div className="font-mono text-[9px] text-[#F5F7FA]">SLIDE 01 · THESIS</div>
                    </div>
                    <div className="aspect-video rounded-xl bg-[#101419] border border-[#354252] p-3 flex flex-col justify-between">
                      <div className="w-3/4 h-1.5 bg-[#354252] rounded" />
                      <div className="font-mono text-[9px] text-[#8392A4]">SLIDE 02 · DATA</div>
                    </div>
                    <div className="aspect-video rounded-xl bg-[#101419] border border-[#354252] p-3 flex flex-col justify-between">
                      <div className="w-2/3 h-1.5 bg-[#354252] rounded" />
                      <div className="font-mono text-[9px] text-[#8392A4]">SLIDE 03 · SUMMARY</div>
                    </div>
                  </div>
                </div>
                <div className="lg:col-span-5 space-y-6 order-1 lg:order-2">
                  <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
                    02 // THE STUDENT
                  </span>
                  <h3 className="font-serif text-4xl sm:text-6xl text-[#F5F7FA] font-normal tracking-tight leading-tight">
                    Turn knowledge into something you can present.
                  </h3>
                  <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
                    Transform lecture notes and syllabus outlines into an executive 8-slide PowerPoint deck ready for the podium.
                  </p>
                </div>
              </div>
            </div>

            {/* ----------------------------------------------------
                SCENE 03: The Builder (Diagonal blueprint diagram, technical specs)
                ---------------------------------------------------- */}
            <div className="w-[100vw] flex-shrink-0 px-6 sm:px-16 lg:px-24 flex items-center justify-center">
              <div className="max-w-6xl w-full grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
                <div className="lg:col-span-5 space-y-6">
                  <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
                    03 // THE BUILDER
                  </span>
                  <h3 className="font-serif text-4xl sm:text-6xl text-[#F5F7FA] font-normal tracking-tight leading-tight">
                    From possibility to execution.
                  </h3>
                  <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
                    Blueprint-like lines trace an architectural DAG system diagram, connecting local tools, GitHub repos, and MCP services into verified builds.
                  </p>
                </div>
                <div className="lg:col-span-7 relative p-8 sm:p-10 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated font-mono text-xs space-y-4">
                  <div className="text-[#719CF5] pb-3 border-b border-[#354252]/60">
                    ARCHITECTURAL BLUEPRINT // MCP PROTOCOL
                  </div>
                  <div className="p-4 rounded-xl bg-[#101419] border border-[#354252] space-y-2">
                    <div className="text-[#8392A4]">&gt; Model Context Protocol connected: stdio</div>
                    <div className="text-emerald-400">&gt; Building dependency tree: 14 nodes resolved</div>
                    <div className="text-[#719CF5]">&gt; Output verified: tests passing [306 / 306]</div>
                  </div>
                </div>
              </div>
            </div>

            {/* ----------------------------------------------------
                SCENE 04: The Professional (Document crosses to Gmail transmission)
                ---------------------------------------------------- */}
            <div className="w-[100vw] flex-shrink-0 px-6 sm:px-16 lg:px-24 flex items-center justify-center">
              <div className="max-w-6xl w-full grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
                <div className="lg:col-span-7 relative p-8 sm:p-10 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated font-mono text-xs space-y-4 order-2 lg:order-1">
                  <div className="text-[#719CF5] pb-3 border-b border-[#354252]/60">
                    ONE-CLICK WORKSPACE DISPATCH
                  </div>
                  <div className="space-y-2">
                    <div className="p-3 rounded-xl bg-[#101419] border border-[#354252] flex items-center justify-between text-[#B1BDCA]">
                      <span>Model: Financial_Forecast_2025.xlsx</span>
                      <span className="text-emerald-400">Formulas Validated</span>
                    </div>
                    <div className="p-3 rounded-xl bg-[#242D38] border border-[#719CF5] flex items-center justify-between text-[#F5F7FA]">
                      <span>Gmail Draft: Executive Financial Overview</span>
                      <span className="text-[#719CF5]">Ready to Send</span>
                    </div>
                  </div>
                </div>
                <div className="lg:col-span-5 space-y-6 order-1 lg:order-2">
                  <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
                    04 // THE PROFESSIONAL
                  </span>
                  <h3 className="font-serif text-4xl sm:text-6xl text-[#F5F7FA] font-normal tracking-tight leading-tight">
                    Create. Connect. Communicate.
                  </h3>
                  <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
                    Build complex financial models in Excel, verify integrity, and deliver formatted updates to your stakeholders through authorized connectors.
                  </p>
                </div>
              </div>
            </div>

            {/* ----------------------------------------------------
                SCENE 05: The Planner (Flowing timeline transforms activity into routine)
                ---------------------------------------------------- */}
            <div className="w-[100vw] flex-shrink-0 px-6 sm:px-16 lg:px-24 flex items-center justify-center">
              <div className="max-w-6xl w-full space-y-8">
                <div className="max-w-2xl space-y-4">
                  <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
                    05 // THE PLANNER
                  </span>
                  <h3 className="font-serif text-4xl sm:text-6xl text-[#F5F7FA] font-normal tracking-tight leading-tight">
                    Give tomorrow a structure.
                  </h3>
                  <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
                    A persistent cron engine audits calendars, monitors deadlines, and compiles morning briefing packages before you sit at your desk.
                  </p>
                </div>
                <div className="p-6 sm:p-8 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated">
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 font-mono text-xs">
                    <div className="p-4 rounded-xl bg-[#101419] border border-[#354252] space-y-1">
                      <div className="text-[#719CF5]">08:00 AM · DAILY CRON</div>
                      <div className="text-[#F5F7FA] font-bold">Inbox &amp; Agenda Scan</div>
                      <div className="text-[10px] text-[#8392A4]">Zero unread surprises</div>
                    </div>
                    <div className="p-4 rounded-xl bg-[#101419] border border-[#354252] space-y-1">
                      <div className="text-[#719CF5]">08:05 AM · SYNTHESIS</div>
                      <div className="text-[#F5F7FA] font-bold">Priority Triage Matrix</div>
                      <div className="text-[10px] text-[#8392A4]">High impact items first</div>
                    </div>
                    <div className="p-4 rounded-xl bg-[#242D38] border border-[#719CF5] space-y-1 shadow-glow-cobalt/20">
                      <div className="text-emerald-400">READY · PROACTIVE</div>
                      <div className="text-[#F5F7FA] font-bold">Executive Morning Digest</div>
                      <div className="text-[10px] text-emerald-400">Delivered silently</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* ----------------------------------------------------
                SCENE 06: The Team (Knowledge nodes converge into shared RAG core)
                ---------------------------------------------------- */}
            <div className="w-[100vw] flex-shrink-0 px-6 sm:px-16 lg:px-24 flex items-center justify-center">
              <div className="max-w-6xl w-full grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
                <div className="lg:col-span-5 space-y-6">
                  <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
                    06 // THE TEAM
                  </span>
                  <h3 className="font-serif text-4xl sm:text-6xl text-[#F5F7FA] font-normal tracking-tight leading-tight">
                    Knowledge that moves together.
                  </h3>
                  <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
                    Index shared Drive repositories, architectural specs, and meeting records into durable vector memory that every query respects.
                  </p>
                </div>
                <div className="lg:col-span-7 relative p-8 sm:p-10 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated font-mono text-xs">
                  <div className="text-[#719CF5] pb-3 mb-4 border-b border-[#354252]/60">
                    TEAM VECTOR RETRIEVAL MESH
                  </div>
                  <div className="grid grid-cols-2 gap-3 text-center">
                    <div className="p-3 rounded-xl bg-[#101419] border border-[#354252]">
                      <span className="text-[#8392A4] block text-[10px]">INDEXED DOCS</span>
                      <span className="font-bold text-sm text-[#F5F7FA]">1,280 files</span>
                    </div>
                    <div className="p-3 rounded-xl bg-[#101419] border border-[#354252]">
                      <span className="text-[#8392A4] block text-[10px]">RETRIEVAL LATENCY</span>
                      <span className="font-bold text-sm text-emerald-400">&lt; 18ms</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* ----------------------------------------------------
                SCENE 07: The Operator (All elements assemble into unified OMNIACT OS)
                ---------------------------------------------------- */}
            <div className="w-[100vw] flex-shrink-0 px-6 sm:px-16 lg:px-24 flex items-center justify-center">
              <div className="max-w-5xl w-full text-center space-y-8">
                <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.25em] block">
                  07 // THE OPERATOR
                </span>
                <h3 className="font-serif text-4xl sm:text-7xl text-[#F5F7FA] font-normal tracking-tight leading-none">
                  Many capabilities. One intention.
                </h3>
                <p className="text-base sm:text-lg text-[#B1BDCA] max-w-2xl mx-auto leading-relaxed">
                  Every tool, model, integration, and security guardrail unites into a single spatial intelligence operating system.
                </p>
                <div className="pt-4 inline-flex items-center space-x-2 font-mono text-xs text-[#719CF5]">
                  <Sparkles className="w-4 h-4" />
                  <span>Entering the final threshold</span>
                </div>
              </div>
            </div>

          </div>
        </div>

        {/* Bottom Pinned Footer Indicator */}
        <div className="max-w-7xl mx-auto w-full flex items-center justify-between text-xs font-mono text-[#8392A4] pt-4 border-t border-[#354252]/40 z-20">
          <span>Scroll to travel horizontally across stories</span>
          <span>Story 0{activeStoryIdx + 1} of 07</span>
        </div>

      </div>
    </section>
  );
};
