import React, { useEffect, useRef, useState } from 'react';
import {
  Search,
  Presentation,
  Mail,
  Calendar,
  FileText,
  Code2,
  CheckCircle2,
  ArrowRight,
  ShieldAlert,
  Sparkles,
  GitBranch,
  ShieldCheck,
  Layers,
  FileCode2,
  Terminal,
  Clock,
  Database,
  ExternalLink,
} from 'lucide-react';

export const Room03Experience: React.FC = () => {
  const containerRef = useRef<HTMLDivElement>(null);
  const scenariosRef = useRef<HTMLDivElement>(null);

  // Scroll Progress for Scene 03A-03D (Pinned Living Workflow)
  const [workflowProgress, setWorkflowProgress] = useState(0);

  // Scroll Progress for Scene 03E (Six Distinct Scenarios)
  const [activeScenarioIdx, setActiveScenarioIdx] = useState(0);

  // Interactive Slider: 0 = Fragmented, 1 = Unified
  const [sliderValue, setSliderValue] = useState(1);

  useEffect(() => {
    const handleScroll = () => {
      // 1. Calculate Workflow Pinned Section Progress
      if (containerRef.current) {
        const rect = containerRef.current.getBoundingClientRect();
        const totalHeight = rect.height - window.innerHeight;
        if (totalHeight > 0) {
          const scrolled = -rect.top;
          const progress = Math.max(0, Math.min(1, scrolled / totalHeight));
          setWorkflowProgress(progress);
        }
      }

      // 2. Calculate Scenarios Section Progress
      if (scenariosRef.current) {
        const rect = scenariosRef.current.getBoundingClientRect();
        const totalHeight = rect.height - window.innerHeight;
        if (totalHeight > 0) {
          const scrolled = -rect.top;
          const progress = Math.max(0, Math.min(1, scrolled / totalHeight));
          const idx = Math.min(5, Math.floor(progress * 6));
          setActiveScenarioIdx(idx);
        }
      }
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    handleScroll();
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  // Compute animated phases for Living Workflow
  // 0.00 - 0.22: Scene 03A (The Intention)
  // 0.22 - 0.50: Scene 03B (The Decomposition & Node Migration)
  // 0.50 - 0.78: Scene 03C (The Intelligence Flow & Artifact Assembly)
  // 0.78 - 1.00: Scene 03D (Interactive Transformation Slider Focus)
  const intentionOpacity = Math.max(0, Math.min(1, 1 - (workflowProgress - 0.15) * 6));
  const decomposeProgress = Math.max(0, Math.min(1, (workflowProgress - 0.18) * 3.5));
  const flowProgress = Math.max(0, Math.min(1, (workflowProgress - 0.45) * 3));

  const isUnified = sliderValue > 0.5;

  return (
    <section id="room-03" className="relative w-full bg-[#0A0D12] text-[#F5F7FA]">
      
      {/* =========================================================================
          PART 1: THE LIVING WORKFLOW (PINNED 360vh CANVAS)
          Scene 03A (Intention) -> 03B (Decomposition) -> 03C (Flow) -> 03D (Slider)
          ========================================================================= */}
      <div ref={containerRef} className="relative h-[360vh] w-full">
        <div className="sticky top-0 h-screen w-full flex flex-col justify-between py-8 sm:py-12 px-6 sm:px-12 lg:px-20 overflow-hidden">
          
          {/* Top Bar: Eyebrow + Live Stage Indicator */}
          <div className="flex items-center justify-between max-w-7xl mx-auto w-full z-20">
            <div className="flex items-center space-x-3">
              <span className="font-mono text-xs text-[#719CF5] tracking-[0.25em] uppercase">
                ROOM 03 — FROM THOUGHT TO ACTION
              </span>
              <span className="w-8 h-px bg-[#354252]" />
              <span className="hidden sm:inline font-mono text-[11px] text-[#8392A4] uppercase tracking-wider">
                THE LIVING WORKFLOW
              </span>
            </div>

            {/* Dynamic Stage Pill */}
            <div className="flex items-center space-x-2 font-mono text-[10.5px] uppercase tracking-wider px-3 py-1.5 rounded-full bg-[#171D25]/80 border border-[#354252] backdrop-blur-md">
              <span className="w-1.5 h-1.5 rounded-full bg-[#719CF5] animate-pulse" />
              <span className="text-[#B1BDCA]">
                {workflowProgress < 0.22 && 'SCENE 03A · THE INTENTION'}
                {workflowProgress >= 0.22 && workflowProgress < 0.50 && 'SCENE 03B · DECOMPOSITION'}
                {workflowProgress >= 0.50 && workflowProgress < 0.78 && 'SCENE 03C · INTELLIGENCE FLOW'}
                {workflowProgress >= 0.78 && 'SCENE 03D · ARCHITECTURAL CONTROL'}
              </span>
            </div>
          </div>

          {/* Central Spatial Theater */}
          <div className="relative flex-1 flex items-center justify-center max-w-6xl mx-auto w-full">
            
            {/* ----------------------------------------------------
                SCENE 03A: THE INTENTION (Emergence from thought)
                ---------------------------------------------------- */}
            <div
              className="absolute inset-0 flex flex-col items-center justify-center text-center transition-all duration-700 pointer-events-none"
              style={{
                opacity: intentionOpacity,
                transform: `scale(${1 - workflowProgress * 0.2}) translateY(${-workflowProgress * 80}px)`,
              }}
            >
              <span className="font-mono text-xs text-[#719CF5] tracking-[0.2em] uppercase mb-4 block">
                [ INTENT FORMULATION ]
              </span>
              <h2 className="font-serif text-5xl sm:text-7xl lg:text-8xl text-[#F5F7FA] font-normal tracking-tight mb-8">
                One thought.
              </h2>
              <div className="relative max-w-2xl px-6 py-4 rounded-2xl bg-[#171D25]/60 border border-[#354252]/60 backdrop-blur-md shadow-elevated">
                <p className="font-mono text-sm sm:text-base text-[#719CF5] tracking-wide">
                  &ldquo;Research a company, create a presentation, and email it to my team.&rdquo;
                </p>
                <div className="mt-2 flex items-center justify-center space-x-2 text-[10px] font-mono text-[#8392A4]">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                  <span>Awaiting agentic decomposition</span>
                </div>
              </div>
            </div>

            {/* ----------------------------------------------------
                SCENE 03B & 03C: DECOMPOSITION & THE INTELLIGENCE FLOW
                Words detach, migrate into nodes, connect with SVG lines,
                and show real artifact evidence as scroll advances.
                ---------------------------------------------------- */}
            <div
              className="relative w-full transition-all duration-700"
              style={{
                opacity: Math.min(1, Math.max(0, (workflowProgress - 0.15) * 5)),
                transform: `scale(${isUnified ? 1 : 0.96})`,
              }}
            >
              {/* SVG Connecting Paths */}
              <div className="absolute inset-0 pointer-events-none">
                <svg className="w-full h-full" viewBox="0 0 1000 300" fill="none" preserveAspectRatio="none">
                  {isUnified ? (
                    <>
                      {/* Unified Path: Flowing coherent line */}
                      <path
                        d="M 125 150 C 250 150, 250 150, 375 150 C 500 150, 500 150, 625 150 C 750 150, 750 150, 875 150"
                        stroke="#354252"
                        strokeWidth="2"
                        strokeDasharray="4 4"
                      />
                      <path
                        d="M 125 150 C 250 150, 250 150, 375 150 C 500 150, 500 150, 625 150 C 750 150, 750 150, 875 150"
                        stroke="#719CF5"
                        strokeWidth="3"
                        strokeDasharray="1000"
                        strokeDashoffset={1000 - flowProgress * 1000}
                        className="transition-all duration-300"
                      />
                    </>
                  ) : (
                    <>
                      {/* Fragmented Path: Broken, disjointed lines */}
                      <path d="M 125 110 Q 200 60, 280 180" stroke="#EF4444" strokeWidth="2" strokeDasharray="6 6" />
                      <path d="M 375 190 Q 480 260, 520 80" stroke="#F59E0B" strokeWidth="2" strokeDasharray="6 6" />
                      <path d="M 625 90 Q 720 220, 875 160" stroke="#EF4444" strokeWidth="2" strokeDasharray="6 6" />
                    </>
                  )}
                </svg>
              </div>

              {/* Four Strategic Workflow Nodes */}
              <div
                className={`grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 sm:gap-8 transition-all duration-700 ${
                  isUnified ? 'items-center' : 'items-start gap-y-12'
                }`}
              >
                {/* NODE 1: RESEARCH */}
                <div
                  className={`p-6 rounded-2xl bg-[#171D25] border transition-all duration-500 shadow-card ${
                    isUnified
                      ? 'border-[#719CF5]/60 hover:border-[#719CF5]'
                      : 'border-red-500/40 rotate-[-2deg] translate-y-3'
                  }`}
                  style={{
                    transform: isUnified
                      ? `translateY(${Math.sin(workflowProgress * 4) * 4}px)`
                      : 'translate(-12px, 16px) rotate(-3deg)',
                  }}
                >
                  <div className="flex items-center justify-between pb-3 border-b border-[#354252]/60 mb-3">
                    <span className="font-mono text-xs font-bold text-[#719CF5]">STAGE 01</span>
                    <span className="font-mono text-[9.5px] uppercase tracking-wider text-[#8392A4]">
                      {isUnified ? 'CONNECTED ENGINE' : 'ISOLATED TAB #1'}
                    </span>
                  </div>
                  <div className="flex items-center space-x-3 mb-2">
                    <div className="w-8 h-8 rounded-lg bg-[#242D38] border border-[#354252] flex items-center justify-center">
                      <Search className="w-4 h-4 text-[#719CF5]" />
                    </div>
                    <h3 className="font-mono font-bold text-base tracking-wider text-[#F5F7FA]">RESEARCH</h3>
                  </div>
                  <p className="text-xs text-[#B1BDCA] leading-relaxed mb-3">
                    Extract verified corporate registry facts &amp; executive filings.
                  </p>

                  {/* Flow Evidence Reveal */}
                  {flowProgress > 0.2 && isUnified && (
                    <div className="p-2.5 rounded-lg bg-[#101419] border border-[#354252] font-mono text-[10px] text-[#719CF5] space-y-1 animate-fade-in">
                      <div className="flex items-center space-x-1.5 text-emerald-400">
                        <CheckCircle2 className="w-3 h-3" />
                        <span>Source Verified: 2 filings</span>
                      </div>
                      <div className="text-[#8392A4] truncate">&gt; Bangalore HQ confirmed</div>
                    </div>
                  )}
                </div>

                {/* NODE 2: CREATE */}
                <div
                  className={`p-6 rounded-2xl bg-[#171D25] border transition-all duration-500 shadow-card ${
                    isUnified
                      ? 'border-[#719CF5]/60 hover:border-[#719CF5]'
                      : 'border-amber-500/40 rotate-[3deg] -translate-y-4'
                  }`}
                  style={{
                    transform: isUnified
                      ? `translateY(${Math.sin(workflowProgress * 4 + 1) * 4}px)`
                      : 'translate(8px, -18px) rotate(2deg)',
                  }}
                >
                  <div className="flex items-center justify-between pb-3 border-b border-[#354252]/60 mb-3">
                    <span className="font-mono text-xs font-bold text-[#719CF5]">STAGE 02</span>
                    <span className="font-mono text-[9.5px] uppercase tracking-wider text-[#8392A4]">
                      {isUnified ? 'NATIVE PPTX' : 'MANUAL PASTE #2'}
                    </span>
                  </div>
                  <div className="flex items-center space-x-3 mb-2">
                    <div className="w-8 h-8 rounded-lg bg-[#242D38] border border-[#354252] flex items-center justify-center">
                      <Presentation className="w-4 h-4 text-[#719CF5]" />
                    </div>
                    <h3 className="font-mono font-bold text-base tracking-wider text-[#F5F7FA]">CREATE</h3>
                  </div>
                  <p className="text-xs text-[#B1BDCA] leading-relaxed mb-3">
                    Synthesize structured 6-slide PowerPoint deliverable.
                  </p>

                  {/* Flow Evidence Reveal */}
                  {flowProgress > 0.45 && isUnified && (
                    <div className="p-2.5 rounded-lg bg-[#101419] border border-[#354252] font-mono text-[10px] text-[#719CF5] space-y-1 animate-fade-in">
                      <div className="flex items-center space-x-1.5 text-cyan-400">
                        <FileCode2 className="w-3 h-3" />
                        <span>Generated: Inversa_Deck.pptx</span>
                      </div>
                      <div className="text-[#8392A4] truncate">&gt; 6 slides with charts</div>
                    </div>
                  )}
                </div>

                {/* NODE 3: VERIFY */}
                <div
                  className={`p-6 rounded-2xl bg-[#171D25] border transition-all duration-500 shadow-card ${
                    isUnified
                      ? 'border-[#719CF5]/60 hover:border-[#719CF5]'
                      : 'border-red-500/40 rotate-[-1deg] translate-y-6'
                  }`}
                  style={{
                    transform: isUnified
                      ? `translateY(${Math.sin(workflowProgress * 4 + 2) * 4}px)`
                      : 'translate(-6px, 20px) rotate(-2deg)',
                  }}
                >
                  <div className="flex items-center justify-between pb-3 border-b border-[#354252]/60 mb-3">
                    <span className="font-mono text-xs font-bold text-[#719CF5]">STAGE 03</span>
                    <span className="font-mono text-[9.5px] uppercase tracking-wider text-[#8392A4]">
                      {isUnified ? 'SECURITY CENTER' : 'UNCHECKED #3'}
                    </span>
                  </div>
                  <div className="flex items-center space-x-3 mb-2">
                    <div className="w-8 h-8 rounded-lg bg-[#242D38] border border-[#354252] flex items-center justify-center">
                      <ShieldCheck className="w-4 h-4 text-[#719CF5]" />
                    </div>
                    <h3 className="font-mono font-bold text-base tracking-wider text-[#F5F7FA]">VERIFY</h3>
                  </div>
                  <p className="text-xs text-[#B1BDCA] leading-relaxed mb-3">
                    Enforce human review gate &amp; validate citation density.
                  </p>

                  {/* Flow Evidence Reveal */}
                  {flowProgress > 0.7 && isUnified && (
                    <div className="p-2.5 rounded-lg bg-[#101419] border border-[#354252] font-mono text-[10px] text-[#719CF5] space-y-1 animate-fade-in">
                      <div className="flex items-center space-x-1.5 text-emerald-400">
                        <CheckCircle2 className="w-3 h-3" />
                        <span>Approval Gate Passed</span>
                      </div>
                      <div className="text-[#8392A4] truncate">&gt; Zero hallucination flag</div>
                    </div>
                  )}
                </div>

                {/* NODE 4: DELIVER */}
                <div
                  className={`p-6 rounded-2xl bg-[#171D25] border transition-all duration-500 shadow-card ${
                    isUnified
                      ? 'border-[#719CF5]/60 hover:border-[#719CF5]'
                      : 'border-amber-500/40 rotate-[2deg] -translate-y-2'
                  }`}
                  style={{
                    transform: isUnified
                      ? `translateY(${Math.sin(workflowProgress * 4 + 3) * 4}px)`
                      : 'translate(10px, -12px) rotate(1.5deg)',
                  }}
                >
                  <div className="flex items-center justify-between pb-3 border-b border-[#354252]/60 mb-3">
                    <span className="font-mono text-xs font-bold text-[#719CF5]">STAGE 04</span>
                    <span className="font-mono text-[9.5px] uppercase tracking-wider text-[#8392A4]">
                      {isUnified ? 'GMAIL CONNECTOR' : 'MANUAL SEND #4'}
                    </span>
                  </div>
                  <div className="flex items-center space-x-3 mb-2">
                    <div className="w-8 h-8 rounded-lg bg-[#242D38] border border-[#354252] flex items-center justify-center">
                      <Mail className="w-4 h-4 text-[#719CF5]" />
                    </div>
                    <h3 className="font-mono font-bold text-base tracking-wider text-[#F5F7FA]">DELIVER</h3>
                  </div>
                  <p className="text-xs text-[#B1BDCA] leading-relaxed mb-3">
                    Transmit formatted update with verified deck attached.
                  </p>

                  {/* Flow Evidence Reveal */}
                  {flowProgress > 0.9 && isUnified && (
                    <div className="p-2.5 rounded-lg bg-[#101419] border border-[#354252] font-mono text-[10px] text-[#719CF5] space-y-1 animate-fade-in">
                      <div className="flex items-center space-x-1.5 text-indigo-400">
                        <ExternalLink className="w-3 h-3" />
                        <span>Draft Prepared in Gmail</span>
                      </div>
                      <div className="text-[#8392A4] truncate">&gt; Ready for human send</div>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* ----------------------------------------------------
              SCENE 03D: INTERACTIVE TRANSFORMATION SLIDER
              Clean, floating horizontal control with no bulky card
              ---------------------------------------------------- */}
          <div className="relative z-30 max-w-xl mx-auto w-full pt-4 pb-2">
            <div className="flex items-center justify-between mb-2 px-1 text-xs font-mono">
              <button
                onClick={() => setSliderValue(0)}
                className={`transition-colors uppercase tracking-wider flex items-center space-x-1.5 ${
                  !isUnified ? 'text-red-400 font-bold' : 'text-[#8392A4] hover:text-[#B1BDCA]'
                }`}
              >
                <span>Fragmented Work</span>
                {!isUnified && <span className="w-1.5 h-1.5 rounded-full bg-red-400 animate-ping" />}
              </button>

              <button
                onClick={() => setSliderValue(1)}
                className={`transition-colors uppercase tracking-wider flex items-center space-x-1.5 ${
                  isUnified ? 'text-[#719CF5] font-bold' : 'text-[#8392A4] hover:text-[#B1BDCA]'
                }`}
              >
                {isUnified && <span className="w-1.5 h-1.5 rounded-full bg-[#719CF5] animate-ping" />}
                <span>Unified Intelligence</span>
              </button>
            </div>

            {/* Range Slider Track */}
            <div className="relative h-6 w-full flex items-center">
              <div className="h-2 w-full rounded-full bg-[#171D25] border border-[#354252] overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-red-500 via-amber-400 to-[#719CF5] transition-all duration-300"
                  style={{ width: `${sliderValue * 100}%` }}
                />
              </div>
              <input
                type="range"
                min="0"
                max="1"
                step="0.01"
                value={sliderValue}
                onChange={(e) => setSliderValue(parseFloat(e.target.value))}
                className="absolute inset-0 w-full h-full opacity-0 cursor-ew-resize"
                aria-label="Workflow transformation mode"
              />
            </div>
            <p className="text-center font-mono text-[10.5px] text-[#8392A4] mt-2">
              {isUnified
                ? 'Coordinated execution · One single prompt triggers verified research, artifact generation, and secure transmission.'
                : 'Disconnected tools · 6 browser tabs, manual copy-pasting, broken formatting, and zero security audit trail.'}
            </p>
          </div>
        </div>
      </div>

      {/* =========================================================================
          PART 2: SIX CINEMATIC USE-CASE REVEALS (SCENE 03E)
          Not six cards! Six distinctive full-width responsive compositions.
          ========================================================================= */}
      <div ref={scenariosRef} className="relative w-full border-t border-[#354252]/40">
        
        {/* Section Header */}
        <div className="py-20 px-6 sm:px-12 lg:px-20 max-w-7xl mx-auto flex flex-col md:flex-row md:items-end justify-between gap-6 border-b border-[#354252]/40">
          <div>
            <div className="flex items-center space-x-3 mb-2">
              <span className="font-mono text-xs text-[#719CF5] tracking-[0.2em] uppercase">
                SCENE 03E — SIX SCENARIOS
              </span>
              <span className="w-12 h-px bg-[#354252]" />
            </div>
            <h2 className="font-serif text-3xl sm:text-5xl text-[#F5F7FA] font-normal tracking-tight">
              Six ways intention becomes reality.
            </h2>
          </div>

          {/* Precision Odometer Counter */}
          <div className="font-mono text-xs text-[#719CF5] px-4 py-2 rounded-full bg-[#171D25] border border-[#354252] shadow-2xs self-start md:self-auto">
            <span className="font-bold text-sm">0{activeScenarioIdx + 1}</span>
            <span className="text-[#8392A4] mx-1">/</span>
            <span className="text-[#8392A4]">06</span>
          </div>
        </div>

        {/* ----------------------------------------------------
            SCENARIO 01: Research Intelligence (Centered Immersive Visual)
            ---------------------------------------------------- */}
        <div className="py-24 px-6 sm:px-12 lg:px-20 border-b border-[#354252]/30 bg-gradient-to-b from-[#0A0D12] to-[#101419]">
          <div className="max-w-6xl mx-auto text-center space-y-12">
            <div className="space-y-4 max-w-2xl mx-auto">
              <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em]">
                01 / 06 · RESEARCH INTELLIGENCE
              </span>
              <h3 className="font-serif text-3xl sm:text-5xl text-[#F5F7FA] font-normal tracking-tight">
                From scattered web fragments to verified understanding.
              </h3>
              <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
                OMNIACT queries primary sources, verifies company disclosures, filters synthetic noise, and constructs real citation footnotes.
              </p>
            </div>

            {/* Centered Evidence Synthesis Canvas */}
            <div className="relative p-8 sm:p-12 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated max-w-4xl mx-auto overflow-hidden">
              <div className="absolute top-0 right-0 p-4 font-mono text-[10px] text-[#8392A4] uppercase tracking-wider">
                CONFIDENCE SCORE: 99.4%
              </div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-left">
                <div className="p-4 rounded-xl bg-[#101419] border border-[#354252]/60">
                  <span className="font-mono text-[9px] uppercase tracking-wider text-[#719CF5] block mb-1">
                    PRIMARY SOURCE 01
                  </span>
                  <div className="font-bold text-xs text-[#F5F7FA] mb-1">Ministry of Corporate Affairs</div>
                  <p className="text-[11px] text-[#8392A4] leading-relaxed">
                    Registered entity verification, incorporation date, active director listings.
                  </p>
                </div>
                <div className="p-4 rounded-xl bg-[#101419] border border-[#354252]/60">
                  <span className="font-mono text-[9px] uppercase tracking-wider text-[#719CF5] block mb-1">
                    PRIMARY SOURCE 02
                  </span>
                  <div className="font-bold text-xs text-[#F5F7FA] mb-1">Live Technical Publications</div>
                  <p className="text-[11px] text-[#8392A4] leading-relaxed">
                    Whitepapers, patent citations, engineering architecture documentation.
                  </p>
                </div>
                <div className="p-4 rounded-xl bg-[#101419] border border-[#354252]/60">
                  <span className="font-mono text-[9px] uppercase tracking-wider text-[#719CF5] block mb-1">
                    SYNTHESIZED BRIEF
                  </span>
                  <div className="font-bold text-xs text-[#F5F7FA] mb-1">Executive Verification Matrix</div>
                  <p className="text-[11px] text-[#8392A4] leading-relaxed">
                    Zero fabricated facts. All claims mapped directly to authenticated URLs.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* ----------------------------------------------------
            SCENARIO 02: Document Creation (Strong Left-Aligned Editorial)
            ---------------------------------------------------- */}
        <div className="py-24 px-6 sm:px-12 lg:px-20 border-b border-[#354252]/30 bg-[#101419]">
          <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            <div className="lg:col-span-5 space-y-6">
              <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
                02 / 06 · DOCUMENT CREATION
              </span>
              <h3 className="font-serif text-3xl sm:text-5xl text-[#F5F7FA] font-normal tracking-tight leading-tight">
                An idea becomes an executive deliverable.
              </h3>
              <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
                Raw thoughts transform into board-ready PowerPoint presentations, density-verified PDF reports, styled Word documents, and formula-backed Excel workbooks.
              </p>
              <div className="pt-2 flex items-center space-x-3 text-xs font-mono text-[#719CF5]">
                <span className="px-2.5 py-1 rounded-md bg-[#171D25] border border-[#354252]">PPTX</span>
                <span className="px-2.5 py-1 rounded-md bg-[#171D25] border border-[#354252]">PDF</span>
                <span className="px-2.5 py-1 rounded-md bg-[#171D25] border border-[#354252]">DOCX</span>
                <span className="px-2.5 py-1 rounded-md bg-[#171D25] border border-[#354252]">XLSX</span>
              </div>
            </div>

            <div className="lg:col-span-7 p-6 sm:p-8 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated">
              <div className="flex items-center justify-between pb-4 mb-6 border-b border-[#354252]/60">
                <span className="font-mono text-xs text-[#F5F7FA]">Inversa_Corporate_Overview.pptx</span>
                <span className="font-mono text-[10px] text-emerald-400 bg-emerald-950/40 px-2 py-0.5 rounded border border-emerald-500/30">
                  SLIDES READY (6 OF 6)
                </span>
              </div>
              <div className="grid grid-cols-3 gap-3">
                <div className="aspect-video rounded-lg bg-[#101419] border border-[#354252] p-2 flex flex-col justify-between">
                  <div className="w-1/2 h-1.5 bg-[#719CF5] rounded" />
                  <div className="space-y-1">
                    <div className="w-full h-1 bg-[#354252] rounded" />
                    <div className="w-3/4 h-1 bg-[#354252] rounded" />
                  </div>
                  <span className="font-mono text-[8px] text-[#8392A4]">01 · Title</span>
                </div>
                <div className="aspect-video rounded-lg bg-[#101419] border border-[#354252] p-2 flex flex-col justify-between">
                  <div className="w-2/3 h-1.5 bg-[#719CF5] rounded" />
                  <div className="grid grid-cols-2 gap-1">
                    <div className="h-4 bg-[#242D38] rounded" />
                    <div className="h-4 bg-[#242D38] rounded" />
                  </div>
                  <span className="font-mono text-[8px] text-[#8392A4]">02 · Architecture</span>
                </div>
                <div className="aspect-video rounded-lg bg-[#101419] border border-[#354252] p-2 flex flex-col justify-between">
                  <div className="w-1/2 h-1.5 bg-[#719CF5] rounded" />
                  <div className="space-y-1">
                    <div className="w-full h-1 bg-[#354252] rounded" />
                    <div className="w-4/5 h-1 bg-[#354252] rounded" />
                  </div>
                  <span className="font-mono text-[8px] text-[#8392A4]">03 · Strategy</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* ----------------------------------------------------
            SCENARIO 03: Connected Communication (Right-Weighted Composition)
            ---------------------------------------------------- */}
        <div className="py-24 px-6 sm:px-12 lg:px-20 border-b border-[#354252]/30 bg-gradient-to-b from-[#101419] to-[#0A0D12]">
          <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            <div className="lg:col-span-7 order-2 lg:order-1 p-6 sm:p-8 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated font-mono text-xs space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-[#354252]/60">
                <span className="text-[#719CF5]">GOOGLE WORKSPACE // GMAIL CONNECTOR</span>
                <span className="text-emerald-400">OAuth Scope Validated</span>
              </div>
              <div className="space-y-2 text-[#B1BDCA] bg-[#101419] p-4 rounded-xl border border-[#354252]">
                <div className="text-[#8392A4]">&gt; Recipient: team@inversatech.com</div>
                <div className="text-[#8392A4]">&gt; Subject: Executive Briefing &amp; Corporate Deck</div>
                <div className="text-[#719CF5] flex items-center space-x-2 pt-2">
                  <FileCode2 className="w-4 h-4" />
                  <span>Attachment: Inversa_Brief_Presentation.pptx (2.4 MB)</span>
                </div>
              </div>
              <div className="flex items-center justify-between text-[11px] text-[#8392A4] pt-1">
                <span>Security Gate: Human approval required before send</span>
                <span className="text-emerald-400">Token Ready</span>
              </div>
            </div>

            <div className="lg:col-span-5 order-1 lg:order-2 space-y-6">
              <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
                03 / 06 · CONNECTED COMMUNICATION
              </span>
              <h3 className="font-serif text-3xl sm:text-5xl text-[#F5F7FA] font-normal tracking-tight leading-tight">
                Work that moves across your tools.
              </h3>
              <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
                Direct integration with Gmail, Calendar, and Google Drive. Draft emails, inspect inboxes, and attach generated deliverables without leaving your workspace.
              </p>
            </div>
          </div>
        </div>

        {/* ----------------------------------------------------
            SCENARIO 04: Planning & Automation (Full-Width Horizontal Timeline)
            ---------------------------------------------------- */}
        <div className="py-24 px-6 sm:px-12 lg:px-20 border-b border-[#354252]/30 bg-[#0A0D12]">
          <div className="max-w-6xl mx-auto space-y-12">
            <div className="max-w-2xl space-y-4">
              <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
                04 / 06 · PLANNING &amp; AUTOMATION
              </span>
              <h3 className="font-serif text-3xl sm:text-5xl text-[#F5F7FA] font-normal tracking-tight">
                Plans become autonomous background pipelines.
              </h3>
              <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
                Turn recurring goals into scheduled cron executions. Wake up to verified summaries, prioritized task graphs, and calendar audits.
              </p>
            </div>

            {/* Horizontal Continuous Timeline Graphic */}
            <div className="p-6 sm:p-10 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated">
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
                <div className="p-4 rounded-xl bg-[#101419] border border-[#354252] space-y-2">
                  <div className="flex items-center justify-between text-xs font-mono text-[#719CF5]">
                    <span>08:00 AM</span>
                    <Clock className="w-3.5 h-3.5" />
                  </div>
                  <div className="font-bold text-sm text-[#F5F7FA]">Cron Trigger Wakeup</div>
                  <p className="text-xs text-[#8392A4]">Evaluates pending morning tasks and Google Calendar invites.</p>
                </div>

                <div className="p-4 rounded-xl bg-[#101419] border border-[#354252] space-y-2">
                  <div className="flex items-center justify-between text-xs font-mono text-[#719CF5]">
                    <span>08:02 AM</span>
                    <Search className="w-3.5 h-3.5" />
                  </div>
                  <div className="font-bold text-sm text-[#F5F7FA]">Deep Web Fact Audit</div>
                  <p className="text-xs text-[#8392A4]">Pulls real market news and verifies source corroboration.</p>
                </div>

                <div className="p-4 rounded-xl bg-[#101419] border border-[#354252] space-y-2">
                  <div className="flex items-center justify-between text-xs font-mono text-[#719CF5]">
                    <span>08:04 AM</span>
                    <FileText className="w-3.5 h-3.5" />
                  </div>
                  <div className="font-bold text-sm text-[#F5F7FA]">Briefing Synthesis</div>
                  <p className="text-xs text-[#8392A4]">Compiles executive digest with high-priority action items.</p>
                </div>

                <div className="p-4 rounded-xl bg-[#101419] border border-[#354252] space-y-2">
                  <div className="flex items-center justify-between text-xs font-mono text-emerald-400">
                    <span>08:05 AM</span>
                    <CheckCircle2 className="w-3.5 h-3.5" />
                  </div>
                  <div className="font-bold text-sm text-[#F5F7FA]">Digest Ready</div>
                  <p className="text-xs text-[#8392A4]">Surfaced on your desktop before the workday begins.</p>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* ----------------------------------------------------
            SCENARIO 05: Project Knowledge (Radial Spatial Composition)
            ---------------------------------------------------- */}
        <div className="py-24 px-6 sm:px-12 lg:px-20 border-b border-[#354252]/30 bg-gradient-to-b from-[#0A0D12] to-[#101419]">
          <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            <div className="lg:col-span-5 space-y-6">
              <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
                05 / 06 · PROJECT KNOWLEDGE
              </span>
              <h3 className="font-serif text-3xl sm:text-5xl text-[#F5F7FA] font-normal tracking-tight leading-tight">
                Your work, understood in context.
              </h3>
              <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
                Persistent indexing over local markdown notes, Google Drive folders, and technical repositories. OMNIACT retains deep contextual awareness across every prompt.
              </p>
            </div>

            <div className="lg:col-span-7 relative p-8 sm:p-12 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated flex items-center justify-center">
              {/* Radial Constellation Graphic */}
              <div className="relative w-64 h-64 sm:w-80 sm:h-80 flex items-center justify-center">
                {/* Central Core */}
                <div className="w-20 h-20 rounded-full bg-[#242D38] border-2 border-[#719CF5] flex flex-col items-center justify-center z-10 shadow-glow-cobalt text-center">
                  <Database className="w-5 h-5 text-[#719CF5]" />
                  <span className="font-mono text-[8px] text-[#F5F7FA] mt-1 font-bold">RAG CORE</span>
                </div>

                {/* Orbiting Satellite Nodes */}
                <div className="absolute top-2 left-6 p-2 rounded-lg bg-[#101419] border border-[#354252] font-mono text-[9px] text-[#B1BDCA]">
                  Local Repositories
                </div>
                <div className="absolute top-4 right-4 p-2 rounded-lg bg-[#101419] border border-[#354252] font-mono text-[9px] text-[#B1BDCA]">
                  Google Drive Docs
                </div>
                <div className="absolute bottom-6 left-4 p-2 rounded-lg bg-[#101419] border border-[#354252] font-mono text-[9px] text-[#B1BDCA]">
                  Executive Notes
                </div>
                <div className="absolute bottom-4 right-6 p-2 rounded-lg bg-[#101419] border border-[#354252] font-mono text-[9px] text-[#B1BDCA]">
                  Vector Citations
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* ----------------------------------------------------
            SCENARIO 06: Developer Workflows (Architectural Technical Layout)
            ---------------------------------------------------- */}
        <div className="py-24 px-6 sm:px-12 lg:px-20 bg-[#0A0D12]">
          <div className="max-w-6xl mx-auto space-y-12">
            <div className="max-w-2xl space-y-4">
              <span className="font-mono text-xs text-[#719CF5] uppercase tracking-[0.2em] block">
                06 / 06 · DEVELOPER WORKFLOWS
              </span>
              <h3 className="font-serif text-3xl sm:text-5xl text-[#F5F7FA] font-normal tracking-tight">
                Ideas meet verifiable implementation.
              </h3>
              <p className="text-sm sm:text-base text-[#B1BDCA] leading-relaxed">
                Connect external developer tools through the Model Context Protocol (MCP), inspect local codebases, execute sandboxed terminal commands, and audit system traces.
              </p>
            </div>

            {/* Split Terminal / Architectural Diagram */}
            <div className="p-6 sm:p-8 rounded-3xl bg-[#171D25] border border-[#354252] shadow-elevated font-mono text-xs">
              <div className="flex items-center justify-between pb-4 border-b border-[#354252]/60 mb-4">
                <div className="flex items-center space-x-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-red-500/80" />
                  <span className="w-2.5 h-2.5 rounded-full bg-amber-500/80" />
                  <span className="w-2.5 h-2.5 rounded-full bg-emerald-500/80" />
                  <span className="ml-2 text-[#8392A4]">omniact-mcp-orchestrator.ts</span>
                </div>
                <span className="text-[#719CF5]">SANDBOX PROTOCOL READY</span>
              </div>
              <div className="space-y-2 text-[#B1BDCA]">
                <div className="text-[#8392A4]">&gt; Initializing MCP server connectors: github, filesystem, google-workspace</div>
                <div className="text-emerald-400">&gt; Connected to local Ollama runtime [qwen2.5:14b]</div>
                <div className="text-[#F5F7FA]">&gt; Awaiting human instruction or scheduled cron event...</div>
              </div>
            </div>
          </div>
        </div>

      </div>

    </section>
  );
};
