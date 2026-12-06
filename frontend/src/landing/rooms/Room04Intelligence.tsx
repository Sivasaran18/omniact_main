import React, { useEffect, useRef, useState } from 'react';
import {
  Cpu,
  GitFork,
  FileCode2,
  Plug,
  CalendarClock,
  ShieldCheck,
  CheckCircle2,
  Lock,
  ArrowRight,
  Sparkles,
  Layers,
  Terminal,
} from 'lucide-react';

interface Room04Props {
  onExploreClick?: () => void;
}

export const Room04Intelligence: React.FC<Room04Props> = ({ onExploreClick }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [scrollProgress, setScrollProgress] = useState(0);

  // Figure scroll states for individual figure animation tracking
  const fig1Ref = useRef<HTMLDivElement>(null);
  const fig2Ref = useRef<HTMLDivElement>(null);
  const fig3Ref = useRef<HTMLDivElement>(null);
  const fig4Ref = useRef<HTMLDivElement>(null);
  const fig5Ref = useRef<HTMLDivElement>(null);
  const fig6Ref = useRef<HTMLDivElement>(null);

  const [fig1Progress, setFig1Progress] = useState(0);
  const [fig2Progress, setFig2Progress] = useState(0);
  const [fig3Progress, setFig3Progress] = useState(0);
  const [fig4Progress, setFig4Progress] = useState(0);
  const [fig5Progress, setFig5Progress] = useState(0);
  const [fig6Progress, setFig6Progress] = useState(0);

  useEffect(() => {
    const calcProgress = (el: HTMLElement | null) => {
      if (!el) return 0;
      const rect = el.getBoundingClientRect();
      const windowH = window.innerHeight;
      // Start animating when element top enters viewport from bottom
      const totalDist = windowH + rect.height;
      const currentDist = windowH - rect.top;
      return Math.max(0, Math.min(1, currentDist / totalDist));
    };

    const handleScroll = () => {
      setFig1Progress(calcProgress(fig1Ref.current));
      setFig2Progress(calcProgress(fig2Ref.current));
      setFig3Progress(calcProgress(fig3Ref.current));
      setFig4Progress(calcProgress(fig4Ref.current));
      setFig5Progress(calcProgress(fig5Ref.current));
      setFig6Progress(calcProgress(fig6Ref.current));
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    handleScroll();
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  return (
    <section id="room-04" ref={containerRef} className="relative w-full bg-[#0D1117] text-[#F5F7FA] overflow-hidden">
      
      {/* =========================================================================
          OPENING HEADLINE: OVERSIZED EDITORIAL MASKED REVEAL
          "Intelligence isn't one feature." / "It's everything working together."
          ========================================================================= */}
      <div className="pt-44 sm:pt-48 pb-24 px-6 sm:px-12 lg:px-20 max-w-7xl mx-auto border-b border-[#354252]/40">
        <div className="flex items-center space-x-3 mb-6">
          <span className="font-mono text-xs text-[#719CF5] tracking-[0.25em] uppercase">
            ROOM 04 — THE INTELLIGENCE SYSTEM
          </span>
          <span className="w-12 h-px bg-[#354252]" />
          <span className="font-mono text-[11px] text-[#8392A4] uppercase tracking-wider">
            A KINETIC EXHIBITION OF SIX CAPABILITIES
          </span>
        </div>

        <div className="space-y-3 max-w-5xl">
          <h2 className="font-serif text-4xl sm:text-6xl lg:text-7xl font-normal tracking-tight text-[#F5F7FA] leading-[1.08]">
            Intelligence isn&rsquo;t one feature.
          </h2>
          <h2 className="font-serif text-4xl sm:text-6xl lg:text-7xl font-normal tracking-tight text-[#719CF5] italic leading-[1.08]">
            It&rsquo;s everything working together.
          </h2>
        </div>

        <p className="mt-8 text-base sm:text-lg text-[#B1BDCA] max-w-3xl font-normal leading-relaxed">
          Six architectural pillars engineered to turn raw artificial intelligence into verifiable, autonomous real-world capability.
        </p>
      </div>

      {/* =========================================================================
          FIGURE 01: LOCAL INTELLIGENCE (CENTERED SPATIAL COMPOSITION)
          Neural particle formation, large "01" watermark, horizontal title mask
          ========================================================================= */}
      <div
        ref={fig1Ref}
        className="relative py-32 px-6 sm:px-12 lg:px-20 border-b border-[#354252]/30 flex flex-col items-center justify-center text-center overflow-hidden"
      >
        {/* Subtle Giant "01" Watermark */}
        <div
          className="absolute font-serif text-[20rem] sm:text-[28rem] font-normal text-white/[0.03] select-none pointer-events-none transition-transform duration-700 leading-none -z-0"
          style={{ transform: `scale(${0.9 + fig1Progress * 0.2}) translateY(${30 - fig1Progress * 60}px)` }}
        >
          01
        </div>

        <div className="relative z-10 max-w-4xl mx-auto space-y-8">
          <div className="inline-flex items-center space-x-2 font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] px-3.5 py-1.5 rounded-full bg-[#171D25] border border-[#354252]">
            <Cpu className="w-3.5 h-3.5" />
            <span>FIG. 01 // PRIVATE LOCAL RUNTIME</span>
          </div>

          <h3 className="font-serif text-4xl sm:text-6xl text-[#F5F7FA] font-normal tracking-tight">
            A mind closer to your work.
          </h3>

          <p className="text-sm sm:text-base text-[#B1BDCA] max-w-2xl mx-auto leading-relaxed font-normal">
            OMNIACT interfaces directly with local neural model runtimes (such as Qwen 2.5 via Ollama) and device hardware acceleration. Your files, proprietary code, and database records remain strictly on your local machine.
          </p>

          {/* Centered Neural Point Constellation Graphic */}
          <div className="relative w-72 h-72 sm:w-96 sm:h-96 mx-auto mt-6 flex items-center justify-center">
            <svg className="w-full h-full" viewBox="0 0 300 300">
              {/* Connecting Neural Axons */}
              <line x1="150" y1="150" x2="60" y2="80" stroke="#719CF5" strokeWidth="1.5" strokeDasharray="4 4" opacity={fig1Progress} />
              <line x1="150" y1="150" x2="240" y2="80" stroke="#719CF5" strokeWidth="1.5" strokeDasharray="4 4" opacity={fig1Progress} />
              <line x1="150" y1="150" x2="70" y2="220" stroke="#719CF5" strokeWidth="1.5" strokeDasharray="4 4" opacity={fig1Progress} />
              <line x1="150" y1="150" x2="230" y2="220" stroke="#719CF5" strokeWidth="1.5" strokeDasharray="4 4" opacity={fig1Progress} />
              <line x1="60" y1="80" x2="240" y2="80" stroke="#354252" strokeWidth="1" opacity={fig1Progress * 0.7} />
              <line x1="70" y1="220" x2="230" y2="220" stroke="#354252" strokeWidth="1" opacity={fig1Progress * 0.7} />

              {/* Central Neural Hub */}
              <circle cx="150" cy="150" r="32" fill="#171D25" stroke="#719CF5" strokeWidth="2" />
              <circle cx="150" cy="150" r="16" fill="#719CF5" fillOpacity="0.25" />
              
              {/* Surrounding Nodes */}
              <circle cx="60" cy="80" r="12" fill="#171D25" stroke="#719CF5" strokeWidth="1.5" />
              <circle cx="240" cy="80" r="12" fill="#171D25" stroke="#719CF5" strokeWidth="1.5" />
              <circle cx="70" cy="220" r="12" fill="#171D25" stroke="#719CF5" strokeWidth="1.5" />
              <circle cx="230" cy="220" r="12" fill="#171D25" stroke="#719CF5" strokeWidth="1.5" />
            </svg>

            {/* Hub Badge */}
            <div className="absolute font-mono text-[9px] text-[#719CF5] uppercase tracking-wider font-bold">
              LOCAL CORE
            </div>
          </div>
        </div>
      </div>

      {/* =========================================================================
          FIGURE 02: AGENTIC EXECUTION (LEFT-TO-RIGHT PATH DRAWING, EDITORIAL ON RIGHT)
          Continuous SVG path construction with connected execution nodes
          ========================================================================= */}
      <div
        ref={fig2Ref}
        className="relative py-32 px-6 sm:px-12 lg:px-20 border-b border-[#354252]/30 overflow-hidden"
      >
        <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          
          {/* Animated Path Canvas (Left Column) */}
          <div className="lg:col-span-7 relative p-8 sm:p-10 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated">
            <div className="flex items-center justify-between pb-4 mb-6 border-b border-[#354252]/60 font-mono text-xs">
              <span className="text-[#719CF5]">DAG EXECUTION PIPELINE</span>
              <span className="text-emerald-400">Autonomous Branching</span>
            </div>

            {/* Continuous SVG Line Drawing */}
            <div className="relative h-64 w-full">
              <svg className="w-full h-full" viewBox="0 0 600 240" fill="none">
                {/* Background Guide Line */}
                <path d="M 40 120 L 200 120 L 320 60 L 460 60 M 200 120 L 320 180 L 460 180 M 460 60 L 560 120 M 460 180 L 560 120" stroke="#354252" strokeWidth="2" strokeDasharray="4 4" />
                
                {/* Animated Growing Path */}
                <path
                  d="M 40 120 L 200 120 L 320 60 L 460 60 M 200 120 L 320 180 L 460 180 M 460 60 L 560 120 M 460 180 L 560 120"
                  stroke="#719CF5"
                  strokeWidth="2.5"
                  strokeDasharray="1200"
                  strokeDashoffset={1200 - Math.min(1, fig2Progress * 1.5) * 1200}
                  className="transition-all duration-300"
                />

                {/* Nodes along path */}
                <circle cx="40" cy="120" r="8" fill="#171D25" stroke="#719CF5" strokeWidth="2" />
                <circle cx="200" cy="120" r="10" fill="#242D38" stroke="#719CF5" strokeWidth="2" />
                <circle cx="320" cy="60" r="8" fill="#171D25" stroke="#719CF5" strokeWidth="2" />
                <circle cx="320" cy="180" r="8" fill="#171D25" stroke="#719CF5" strokeWidth="2" />
                <circle cx="460" cy="60" r="8" fill="#171D25" stroke="#719CF5" strokeWidth="2" />
                <circle cx="460" cy="180" r="8" fill="#171D25" stroke="#719CF5" strokeWidth="2" />
                <circle cx="560" cy="120" r="10" fill="#719CF5" stroke="#F5F7FA" strokeWidth="2" />
              </svg>

              {/* Floating Labels */}
              <div className="absolute top-8 left-2 font-mono text-[9px] text-[#8392A4]">
                INTENT
              </div>
              <div className="absolute top-2 left-1/2 -translate-x-1/2 font-mono text-[9px] text-[#719CF5]">
                SUBTASK: WEB RESEARCH
              </div>
              <div className="absolute bottom-2 left-1/2 -translate-x-1/2 font-mono text-[9px] text-cyan-400">
                SUBTASK: PPTX SYNTHESIS
              </div>
              <div className="absolute top-8 right-2 font-mono text-[9px] text-emerald-400 font-bold">
                VERIFIED DELIVERABLE
              </div>
            </div>
          </div>

          {/* Editorial Content (Right Column) */}
          <div className="lg:col-span-5 space-y-6">
            <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
              FIG. 02 // AGENTIC EXECUTION
            </span>
            <h3 className="font-serif text-3xl sm:text-5xl text-[#F5F7FA] font-normal tracking-tight leading-tight">
              One intention. Many coordinated steps.
            </h3>
            <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
              Complex goals are decomposed into a verified directed acyclic graph (DAG). The agent plans subtasks, resolves tool dependencies, executes system operations, and verifies deliverables before reporting completion.
            </p>
          </div>

        </div>
      </div>

      {/* =========================================================================
          FIGURE 03: DOCUMENT INTELLIGENCE (TYPOGRAPHIC TRANSFORMATION)
          PDF / PPTX / DOCX / XLSX align from 3D depths into an architectural layout
          ========================================================================= */}
      <div
        ref={fig3Ref}
        className="relative py-32 px-6 sm:px-12 lg:px-20 border-b border-[#354252]/30 overflow-hidden"
      >
        <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          
          {/* Editorial Text (Left Column) */}
          <div className="lg:col-span-5 space-y-6">
            <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
              FIG. 03 // DOCUMENT INTELLIGENCE
            </span>
            <h3 className="font-serif text-3xl sm:text-5xl text-[#F5F7FA] font-normal tracking-tight leading-tight">
              Typographic transformation into four native formats.
            </h3>
            <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
              OMNIACT constructs native, structurally verified artifacts. From executive PowerPoint presentations to formula-driven Excel models and density-verified PDFs, documents are generated without third-party converters.
            </p>
          </div>

          {/* Typographic Architectural Composition (Right Column) */}
          <div className="lg:col-span-7 relative p-8 sm:p-12 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              
              {/* PDF Node */}
              <div
                className="p-5 rounded-2xl bg-[#101419] border border-[#354252] flex flex-col justify-between h-48 transition-all duration-500 hover:border-[#719CF5]"
                style={{
                  transform: `translateY(${Math.sin(fig3Progress * 3) * 6}px)`,
                }}
              >
                <span className="font-mono text-[9px] uppercase tracking-wider text-[#8392A4]">PDF/A-1b</span>
                <div className="font-serif text-4xl text-[#F5F7FA] font-normal">PDF</div>
                <div className="space-y-1">
                  <div className="w-full h-1 bg-[#354252] rounded" />
                  <div className="w-3/4 h-1 bg-[#354252] rounded" />
                  <span className="font-mono text-[8.5px] text-[#719CF5] block pt-1">Vector Typography</span>
                </div>
              </div>

              {/* PPTX Node */}
              <div
                className="p-5 rounded-2xl bg-[#101419] border border-[#719CF5]/60 flex flex-col justify-between h-48 transition-all duration-500 shadow-glow-cobalt/20"
                style={{
                  transform: `translateY(${Math.sin(fig3Progress * 3 + 1) * -6}px)`,
                }}
              >
                <span className="font-mono text-[9px] uppercase tracking-wider text-[#719CF5]">PresentationML</span>
                <div className="font-serif text-4xl text-[#719CF5] font-normal">PPTX</div>
                <div className="space-y-1">
                  <div className="w-full h-1 bg-[#719CF5]/40 rounded" />
                  <div className="w-1/2 h-1 bg-[#719CF5]/40 rounded" />
                  <span className="font-mono text-[8.5px] text-cyan-300 block pt-1">16:9 Custom Deck</span>
                </div>
              </div>

              {/* DOCX Node */}
              <div
                className="p-5 rounded-2xl bg-[#101419] border border-[#354252] flex flex-col justify-between h-48 transition-all duration-500 hover:border-[#719CF5]"
                style={{
                  transform: `translateY(${Math.sin(fig3Progress * 3 + 2) * 6}px)`,
                }}
              >
                <span className="font-mono text-[9px] uppercase tracking-wider text-[#8392A4]">WordprocessingML</span>
                <div className="font-serif text-4xl text-[#F5F7FA] font-normal">DOCX</div>
                <div className="space-y-1">
                  <div className="w-full h-1 bg-[#354252] rounded" />
                  <div className="w-4/5 h-1 bg-[#354252] rounded" />
                  <span className="font-mono text-[8.5px] text-[#719CF5] block pt-1">Styled Hierarchies</span>
                </div>
              </div>

              {/* XLSX Node */}
              <div
                className="p-5 rounded-2xl bg-[#101419] border border-[#354252] flex flex-col justify-between h-48 transition-all duration-500 hover:border-emerald-500/60"
                style={{
                  transform: `translateY(${Math.sin(fig3Progress * 3 + 3) * -6}px)`,
                }}
              >
                <span className="font-mono text-[9px] uppercase tracking-wider text-emerald-400">SpreadsheetML</span>
                <div className="font-serif text-4xl text-emerald-400 font-normal">XLSX</div>
                <div className="space-y-1">
                  <div className="w-full h-1 bg-emerald-950/60 rounded" />
                  <div className="w-2/3 h-1 bg-emerald-950/60 rounded" />
                  <span className="font-mono text-[8.5px] text-emerald-400 block pt-1">Live SUM Formulas</span>
                </div>
              </div>

            </div>
          </div>

        </div>
      </div>

      {/* =========================================================================
          FIGURE 04: CONNECTED ECOSYSTEM (ORBITAL SPATIAL NETWORK)
          Central OMNIACT hub with rotating perspective and authenticated connectors
          ========================================================================= */}
      <div
        ref={fig4Ref}
        className="relative py-32 px-6 sm:px-12 lg:px-20 border-b border-[#354252]/30 overflow-hidden"
      >
        <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          
          {/* Orbital Network Visual (Left Column) */}
          <div className="lg:col-span-7 relative p-8 sm:p-12 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated flex items-center justify-center">
            <div className="relative w-72 h-72 sm:w-96 sm:h-96 flex items-center justify-center">
              {/* Elliptical Orbit Track */}
              <div className="absolute inset-4 rounded-full border border-[#354252]/60 animate-spin-slow" />
              <div className="absolute inset-16 rounded-full border border-[#719CF5]/30" />

              {/* Center Core */}
              <div className="w-24 h-24 rounded-full bg-[#242D38] border-2 border-[#719CF5] flex flex-col items-center justify-center shadow-glow-cobalt z-10 text-center">
                <Plug className="w-6 h-6 text-[#719CF5]" />
                <span className="font-mono text-[8px] text-[#F5F7FA] font-bold mt-1">OMNIACT HUB</span>
              </div>

              {/* Supported Connected Nodes */}
              <div className="absolute top-2 left-8 px-3 py-1.5 rounded-xl bg-[#101419] border border-[#354252] font-mono text-xs text-[#F5F7FA] flex items-center space-x-1.5 shadow-2xs">
                <span className="w-1.5 h-1.5 rounded-full bg-red-400" />
                <span>Gmail</span>
              </div>
              <div className="absolute top-6 right-6 px-3 py-1.5 rounded-xl bg-[#101419] border border-[#354252] font-mono text-xs text-[#F5F7FA] flex items-center space-x-1.5 shadow-2xs">
                <span className="w-1.5 h-1.5 rounded-full bg-blue-400" />
                <span>Google Calendar</span>
              </div>
              <div className="absolute bottom-6 left-6 px-3 py-1.5 rounded-xl bg-[#101419] border border-[#354252] font-mono text-xs text-[#F5F7FA] flex items-center space-x-1.5 shadow-2xs">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                <span>Google Drive</span>
              </div>
              <div className="absolute bottom-2 right-8 px-3 py-1.5 rounded-xl bg-[#101419] border border-[#354252] font-mono text-xs text-[#F5F7FA] flex items-center space-x-1.5 shadow-2xs">
                <span className="w-1.5 h-1.5 rounded-full bg-purple-400" />
                <span>GitHub &amp; MCP</span>
              </div>
            </div>
          </div>

          {/* Editorial Text (Right Column) */}
          <div className="lg:col-span-5 space-y-6">
            <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
              FIG. 04 // CONNECTED ECOSYSTEM
            </span>
            <h3 className="font-serif text-3xl sm:text-5xl text-[#F5F7FA] font-normal tracking-tight leading-tight">
              An ecosystem bound by least-privilege security.
            </h3>
            <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
              Standardized connectors bridge OMNIACT with Google Workspace (Gmail, Calendar, Drive), local developer repositories, and the universal Model Context Protocol. All credentials stay encrypted locally.
            </p>
          </div>

        </div>
      </div>

      {/* =========================================================================
          FIGURE 05: AUTOMATION & CONTINUITY (MOVING TIME ARCHITECTURE)
          Horizontal timeline that flows past camera as user scrolls
          ========================================================================= */}
      <div
        ref={fig5Ref}
        className="relative py-32 px-6 sm:px-12 lg:px-20 border-b border-[#354252]/30 overflow-hidden"
      >
        <div className="max-w-7xl mx-auto space-y-12">
          <div className="max-w-3xl space-y-4">
            <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
              FIG. 05 // AUTOMATION &amp; CONTINUITY
            </span>
            <h3 className="font-serif text-3xl sm:text-5xl text-[#F5F7FA] font-normal tracking-tight">
              A moving timeline that never sleeps.
            </h3>
            <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
              Native persistent background cron scheduler. Recurring calendar audits, automated triage routines, and email monitoring continue silently while you focus on high-leverage work.
            </p>
          </div>

          {/* Timeline Bar with Scrolling Parallax */}
          <div className="relative p-8 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated overflow-x-auto">
            <div className="min-w-[700px] flex items-center justify-between relative py-6">
              {/* Continuous Guide Line */}
              <div className="absolute inset-x-0 h-0.5 bg-[#354252] top-1/2 -translate-y-1/2 z-0" />
              
              {/* Milestone 1 */}
              <div className="relative z-10 flex flex-col items-center text-center space-y-2">
                <div className="w-10 h-10 rounded-full bg-[#101419] border-2 border-[#719CF5] flex items-center justify-center">
                  <CalendarClock className="w-4 h-4 text-[#719CF5]" />
                </div>
                <span className="font-mono text-xs text-[#F5F7FA] font-bold">08:00 AM</span>
                <span className="font-mono text-[9px] text-[#8392A4]">CRON RECURRING WAKEUP</span>
              </div>

              {/* Milestone 2 */}
              <div className="relative z-10 flex flex-col items-center text-center space-y-2">
                <div className="w-10 h-10 rounded-full bg-[#101419] border-2 border-[#354252] flex items-center justify-center">
                  <Layers className="w-4 h-4 text-[#8392A4]" />
                </div>
                <span className="font-mono text-xs text-[#F5F7FA] font-bold">CALENDAR AUDIT</span>
                <span className="font-mono text-[9px] text-[#8392A4]">RESOLVE CONFLICTS</span>
              </div>

              {/* Milestone 3 */}
              <div className="relative z-10 flex flex-col items-center text-center space-y-2">
                <div className="w-10 h-10 rounded-full bg-[#101419] border-2 border-[#354252] flex items-center justify-center">
                  <Terminal className="w-4 h-4 text-[#8392A4]" />
                </div>
                <span className="font-mono text-xs text-[#F5F7FA] font-bold">TRIAGE &amp; RESEARCH</span>
                <span className="font-mono text-[9px] text-[#8392A4]">COLLECT INTELLIGENCE</span>
              </div>

              {/* Milestone 4 */}
              <div className="relative z-10 flex flex-col items-center text-center space-y-2">
                <div className="w-10 h-10 rounded-full bg-[#101419] border-2 border-emerald-400 flex items-center justify-center">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                </div>
                <span className="font-mono text-xs text-[#F5F7FA] font-bold">PROACTIVE SUMMARY</span>
                <span className="font-mono text-[9px] text-emerald-400">DESKTOP BRIEF READY</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* =========================================================================
          FIGURE 06: HUMAN CONTROL (CONVERGING PROOF-OF-WORK SYSTEM)
          Action paths converge into authorization checkpoint.
          Resolves into: "AUTONOMY. WITH ACCOUNTABILITY."
          ========================================================================= */}
      <div
        ref={fig6Ref}
        className="relative py-32 px-6 sm:px-12 lg:px-20 overflow-hidden text-center"
      >
        <div className="max-w-4xl mx-auto space-y-10">
          <div className="inline-flex items-center space-x-2 font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] px-3.5 py-1.5 rounded-full bg-[#171D25] border border-[#354252]">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>FIG. 06 // HUMAN CONTROL GATE</span>
          </div>

          <h3 className="font-serif text-4xl sm:text-6xl text-[#F5F7FA] font-normal tracking-tight">
            Converging proof-of-work with absolute human control.
          </h3>

          <p className="text-sm sm:text-base text-[#B1BDCA] max-w-2xl mx-auto leading-relaxed">
            Autonomous execution never means unchecked action. Irreversible tasks—such as external email delivery, production deployment, and financial commitments—are halted at verified human review gates.
          </p>

          {/* Converging Graphic */}
          <div className="relative p-8 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated max-w-2xl mx-auto">
            <div className="flex flex-col sm:flex-row items-center justify-between gap-4 font-mono text-xs">
              <div className="p-3 rounded-xl bg-emerald-950/40 border border-emerald-500/40 text-emerald-300 w-full sm:w-auto">
                <div>SAFE ACTIONS</div>
                <div className="text-[10px] text-emerald-400/80">&gt; Read, Search, Synthesize</div>
              </div>

              <div className="w-12 h-px bg-[#354252] sm:block hidden" />

              <div className="p-4 rounded-2xl bg-[#242D38] border-2 border-[#719CF5] text-[#F5F7FA] shadow-glow-cobalt flex flex-col items-center">
                <Lock className="w-5 h-5 text-[#719CF5] mb-1" />
                <span className="font-bold">HUMAN APPROVAL GATE</span>
                <span className="text-[9px] text-[#8392A4]">Diff inspection &amp; token sign</span>
              </div>

              <div className="w-12 h-px bg-[#354252] sm:block hidden" />

              <div className="p-3 rounded-xl bg-amber-950/40 border border-amber-500/40 text-amber-300 w-full sm:w-auto">
                <div>CRITICAL ACTIONS</div>
                <div className="text-[10px] text-amber-400/80">&gt; Email Send, File Write</div>
              </div>
            </div>
          </div>

          {/* CLIMACTIC RESOLUTION */}
          <div className="pt-8">
            <h4 className="font-serif text-3xl sm:text-5xl text-[#F5F7FA] font-normal tracking-wide uppercase">
              AUTONOMY. WITH ACCOUNTABILITY.
            </h4>
          </div>
        </div>
      </div>

    </section>
  );
};
