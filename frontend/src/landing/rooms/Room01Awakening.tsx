import React, { useEffect, useRef, useState } from 'react';
import { WebGLParticleEngine } from '../../components/splash/WebGLParticleEngine';
import { SplashPhase } from '../../components/splash/SplashTimeline';

interface Room01Props {
  onScrollProgress?: (progress: number) => void;
}

export const Room01Awakening: React.FC<Room01Props> = () => {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const engineRef = useRef<WebGLParticleEngine | null>(null);
  const [currentPhase, setCurrentPhase] = useState<SplashPhase>('awakening');
  const [scrubProgress, setScrubProgress] = useState(0);

  useEffect(() => {
    if (!canvasRef.current) return;

    const engine = new WebGLParticleEngine(canvasRef.current, {
      onPhaseChange: (phase: string) => {
        setCurrentPhase(phase as SplashPhase);
      },
    });

    if (!engine.init()) return;

    engineRef.current = engine;
    // Initialize at scrub progress 0 (almost entirely blank, subtle particles emerging)
    engine.scrubTo(0);

    const handleScroll = () => {
      if (!containerRef.current) return;
      const rect = containerRef.current.getBoundingClientRect();
      const totalScrollable = rect.height - window.innerHeight;
      if (totalScrollable <= 0) return;

      const scrolled = -rect.top;
      const progress = Math.max(0, Math.min(1, scrolled / totalScrollable));

      setScrubProgress(progress);
      engine.scrubTo(progress);
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    handleScroll();

    return () => {
      window.removeEventListener('scroll', handleScroll);
      engine.destroy();
      engineRef.current = null;
    };
  }, []);

  const showTagline = currentPhase === 'hold' || currentPhase === 'dissolution';

  return (
    <section
      id="room-01"
      ref={containerRef}
      className="relative h-[350vh] w-full bg-[#080B0F]"
    >
      {/* Sticky 100vh Viewport */}
      <div className="sticky top-0 h-screen w-full flex items-center justify-center overflow-hidden bg-[#080B0F]">
        {/* 3D WebGL Particle Sculpture Canvas */}
        <canvas
          ref={canvasRef}
          className="absolute inset-0 w-full h-full block cursor-default"
        />

        {/* Ambient Radial Vignette */}
        <div className="absolute inset-0 pointer-events-none bg-[radial-gradient(circle_at_center,transparent_30%,rgba(8,11,15,0.75)_80%,#080B0F_100%)]" />

        {/* Tagline Reveal during Wordmark Hold & Dissolution */}
        <div
          className={`absolute bottom-[28%] z-10 text-center transition-all duration-700 ease-out pointer-events-none ${
            showTagline ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-4'
          }`}
        >
          <p className="font-mono text-[11px] sm:text-xs tracking-[0.24em] text-[#B1BDCA] uppercase">
            INTELLIGENCE BEYOND ANSWERS.
          </p>
        </div>
      </div>
    </section>
  );
};
