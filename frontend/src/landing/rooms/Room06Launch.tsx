import React, { useEffect, useRef, useState } from 'react';
import { ArrowRight, ArrowUp, Sparkles, Terminal, ShieldCheck, Cpu } from 'lucide-react';
import { OmniactLogo } from '../../components/brand/OmniactLogo';

interface Room06Props {
  onLaunchApp: () => void;
  onJumpToRoom: (roomIndex: number) => void;
}

export const Room06Launch: React.FC<Room06Props> = ({ onLaunchApp, onJumpToRoom }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [scrollProgress, setScrollProgress] = useState(0);

  const scrollToTop = () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  useEffect(() => {
    const handleScroll = () => {
      if (!containerRef.current) return;
      const rect = containerRef.current.getBoundingClientRect();
      const windowH = window.innerHeight;
      const total = rect.height + windowH;
      const current = windowH - rect.top;
      setScrollProgress(Math.max(0, Math.min(1, current / total)));
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    handleScroll();
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  // Subtle Crystalline Particle Canvas: Quiet visual callback to Room 01
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animId: number;
    let width = (canvas.width = canvas.parentElement?.clientWidth || 400);
    let height = (canvas.height = 300);

    // 40 fine crystalline particle points
    const particles = Array.from({ length: 42 }).map(() => ({
      x: (Math.random() - 0.5) * width * 1.5 + width / 2,
      y: (Math.random() - 0.5) * height * 1.5 + height / 2,
      targetX: width / 2 + (Math.random() - 0.5) * 80,
      targetY: height / 2 + (Math.random() - 0.5) * 80,
      size: Math.random() * 1.8 + 0.8,
      speed: Math.random() * 0.02 + 0.01,
      opacity: Math.random() * 0.6 + 0.3,
    }));

    const render = () => {
      ctx.clearRect(0, 0, width, height);

      particles.forEach((p) => {
        // Drift toward target center
        p.x += (p.targetX - p.x) * p.speed;
        p.y += (p.targetY - p.y) * p.speed;

        ctx.fillStyle = `rgba(113, 156, 245, ${p.opacity})`;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
        ctx.fill();
      });

      // Subtle diamond connection lines
      ctx.strokeStyle = 'rgba(113, 156, 245, 0.15)';
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(width / 2, height / 2 - 35);
      ctx.lineTo(width / 2 + 35, height / 2);
      ctx.lineTo(width / 2, height / 2 + 35);
      ctx.lineTo(width / 2 - 35, height / 2);
      ctx.closePath();
      ctx.stroke();

      animId = requestAnimationFrame(render);
    };

    render();

    const handleResize = () => {
      if (!canvas || !canvas.parentElement) return;
      width = canvas.width = canvas.parentElement.clientWidth;
      height = canvas.height = 300;
    };
    window.addEventListener('resize', handleResize);

    return () => {
      cancelAnimationFrame(animId);
      window.removeEventListener('resize', handleResize);
    };
  }, []);

  return (
    <section
      id="room-06"
      ref={containerRef}
      className="relative w-full bg-[#080B0F] text-[#F5F7FA] border-t border-[#354252]/40 pt-44 sm:pt-48 pb-16 px-6 sm:px-12 lg:px-24 overflow-hidden"
    >
      <div className="max-w-6xl mx-auto space-y-32">
        
        {/* =========================================================================
            SCENE 06A & 06B & 06C: CINEMATIC FINALE & LAUNCH REVEAL
            Masked typography, crystalline emblem callback, and typographic CTA
            ========================================================================= */}
        <div className="text-center max-w-4xl mx-auto space-y-12">
          
          {/* Eyebrow */}
          <div className="inline-flex items-center space-x-2 px-3.5 py-1.5 rounded-full bg-[#171D25] border border-[#354252] text-xs font-mono text-[#719CF5] shadow-2xs">
            <Sparkles className="w-3.5 h-3.5" />
            <span>ROOM 06 — INTELLIGENCE, UNLOCKED</span>
          </div>

          {/* Masked Typography Sequence */}
          <div className="space-y-4">
            <div className="overflow-hidden">
              <h2 className="font-serif text-4xl sm:text-6xl lg:text-7xl text-[#8392A4] font-normal tracking-tight leading-[1.08] transition-all duration-700">
                Don&rsquo;t just ask what AI knows.
              </h2>
            </div>
            <div className="overflow-hidden">
              <h3 className="font-serif text-4xl sm:text-6xl lg:text-7xl text-[#719CF5] font-normal tracking-tight leading-[1.08] transition-all duration-700">
                Discover what it can do.
              </h3>
            </div>
          </div>

          <p className="text-sm sm:text-lg text-[#B1BDCA] max-w-2xl mx-auto font-normal leading-relaxed">
            One unified, private operating environment for continuous research, document creation, calendar triage, and autonomous execution.
          </p>

          {/* SCENE 06B: Crystalline Emblem Callback Canvas */}
          <div className="relative w-full max-w-xs h-36 mx-auto flex items-center justify-center">
            <canvas ref={canvasRef} className="absolute inset-0 w-full h-full pointer-events-none" />
            <div className="relative z-10 p-3 rounded-2xl bg-[#101419]/80 border border-[#354252]/80 backdrop-blur-md shadow-glow-cobalt/30">
              <OmniactLogo size="md" />
            </div>
          </div>

          {/* SCENE 06C: ELEGANT TYPOGRAPHIC CTA BUTTON */}
          <div className="pt-2 flex flex-col items-center space-y-4">
            <button
              onClick={onLaunchApp}
              className="group relative inline-flex items-center space-x-4 px-10 py-5 rounded-2xl bg-[#719CF5] hover:bg-[#5889F3] text-[#0A0D12] font-mono font-bold text-sm sm:text-base tracking-wider uppercase shadow-glow-cobalt transition-all duration-300 hover:scale-[1.02] active:scale-[0.98]"
            >
              <span>Launch OMNIACT</span>
              <ArrowRight className="w-4 h-4 group-hover:translate-x-1.5 transition-transform duration-200" />
            </button>

            <span className="text-xs font-mono text-[#8392A4]">
              Private local workspace · Instant startup · Zero cloud dependency
            </span>
          </div>

        </div>

        {/* =========================================================================
            SCENE 06D: EXHIBITION CATALOGUE FOOTER
            Typeset editorial layout with chapter jumpers, architecture specs, back to top
            ========================================================================= */}
        <footer className="pt-20 border-t border-[#354252]/40 space-y-16">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-10 text-left">
            
            {/* Col 1: Identity & Runtime Telemetry */}
            <div className="space-y-4">
              <div className="flex items-center space-x-2.5">
                <OmniactLogo size="sm" />
                <span className="font-bold text-sm tracking-[0.2em] text-[#F5F7FA]">
                  OMNIACT
                </span>
              </div>
              <p className="text-xs text-[#8392A4] leading-relaxed">
                Spatial Intelligence OS.
                <br />
                Intelligence Beyond Answers.
              </p>
              <div className="flex items-center space-x-2 text-[10.5px] font-mono text-[#719CF5]">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                <span>Local Neural Runtime Ready</span>
              </div>
            </div>

            {/* Col 2: Exhibition Chapters Jumpers */}
            <div className="space-y-3">
              <span className="text-[10px] font-mono uppercase tracking-[0.16em] text-[#8392A4] block">
                Exhibition Chapters
              </span>
              <ul className="space-y-2 text-xs text-[#B1BDCA] font-mono">
                <li>
                  <button onClick={() => onJumpToRoom(1)} className="hover:text-[#719CF5] transition-colors">
                    01 · The Awakening
                  </button>
                </li>
                <li>
                  <button onClick={() => onJumpToRoom(2)} className="hover:text-[#719CF5] transition-colors">
                    02 · Beyond Answers
                  </button>
                </li>
                <li>
                  <button onClick={() => onJumpToRoom(3)} className="hover:text-[#719CF5] transition-colors">
                    03 · From Thought to Action
                  </button>
                </li>
                <li>
                  <button onClick={() => onJumpToRoom(4)} className="hover:text-[#719CF5] transition-colors">
                    04 · The Intelligence System
                  </button>
                </li>
                <li>
                  <button onClick={() => onJumpToRoom(5)} className="hover:text-[#719CF5] transition-colors">
                    05 · Possibilities in Motion
                  </button>
                </li>
              </ul>
            </div>

            {/* Col 3: Workspace Modules */}
            <div className="space-y-3">
              <span className="text-[10px] font-mono uppercase tracking-[0.16em] text-[#8392A4] block">
                Workspace Modules
              </span>
              <ul className="space-y-2 text-xs text-[#B1BDCA]">
                <li>
                  <button onClick={onLaunchApp} className="hover:text-[#719CF5] transition-colors">
                    Agentic Workspace
                  </button>
                </li>
                <li>
                  <button onClick={onLaunchApp} className="hover:text-[#719CF5] transition-colors">
                    Autonomous Workflow Studio
                  </button>
                </li>
                <li>
                  <button onClick={onLaunchApp} className="hover:text-[#719CF5] transition-colors">
                    Connected Apps &amp; MCP
                  </button>
                </li>
                <li>
                  <button onClick={onLaunchApp} className="hover:text-[#719CF5] transition-colors">
                    Security Center &amp; Approvals
                  </button>
                </li>
              </ul>
            </div>

            {/* Col 4: Environment & Architecture */}
            <div className="space-y-3 font-mono text-xs text-[#8392A4]">
              <span className="text-[10px] uppercase tracking-[0.16em] text-[#8392A4] block">
                Environment Architecture
              </span>
              <div className="space-y-1.5 text-[11px]">
                <div>&bull; Local Inference: Ollama / Qwen</div>
                <div>&bull; Workspace Connectors: Google / GitHub</div>
                <div>&bull; Security Protocol: Human Approval Gate</div>
                <div>&bull; Artifacts: PPTX, PDF, DOCX, XLSX</div>
              </div>
            </div>

          </div>

          {/* Bottom Bar: Copyright & Back to Top */}
          <div className="pt-8 border-t border-[#354252]/40 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs font-mono text-[#8392A4]">
            <div>
              &copy; 2026 OMNIACT Intelligence OS. All rights reserved.
            </div>

            <button
              onClick={scrollToTop}
              className="inline-flex items-center space-x-2 text-[#719CF5] hover:text-[#F5F7FA] transition-colors group"
            >
              <span>Back to top</span>
              <ArrowUp className="w-3.5 h-3.5 group-hover:-translate-y-0.5 transition-transform" />
            </button>
          </div>
        </footer>

      </div>
    </section>
  );
};
