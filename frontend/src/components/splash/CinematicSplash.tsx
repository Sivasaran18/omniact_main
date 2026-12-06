/**
 * CinematicSplash.tsx
 * Root OMNIACT Cinematic Neural Crystal Splash Introduction.
 *
 * Visual Narrative:
 * INTELLIGENCE AWAKENS (3D Anatomical Brain) ➔
 * CAMERA APPROACH & CRYSTAL SHATTER ➔
 * SEQUENTIAL OMNIACT LETTER ASSEMBLY ➔
 * WORDMARK HOLD & DELICATE DISSOLUTION ➔
 * SEAMLESS APPLICATION REVEAL
 */

import React, { useEffect, useRef, useState, useCallback } from 'react';
import { WebGLParticleEngine } from './WebGLParticleEngine';
import { SplashFallback } from './SplashFallback';
import { motion, AnimatePresence } from 'framer-motion';

export interface CinematicSplashProps {
  onComplete: () => void;
}

export const CinematicSplash: React.FC<CinematicSplashProps> = ({ onComplete }) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const engineRef = useRef<WebGLParticleEngine | null>(null);

  const [currentPhase, setCurrentPhase] = useState<string>('awakening');
  const [isExiting, setIsExiting] = useState(false);
  const [useFallback, setUseFallback] = useState<boolean | null>(null);
  const [fallbackReason, setFallbackReason] = useState<'reduced-motion' | 'webgl-unavailable'>('reduced-motion');

  const handleFinish = useCallback(() => {
    setIsExiting(true);
    // Coordinated soft opacity fade-out into the mounted application
    const exitTimer = setTimeout(() => {
      onComplete();
    }, 450);
    return () => clearTimeout(exitTimer);
  }, [onComplete]);

  const handleSkip = useCallback(() => {
    if (engineRef.current) {
      engineRef.current.destroy();
      engineRef.current = null;
    }
    handleFinish();
  }, [handleFinish]);

  useEffect(() => {
    // 1. Check prefers-reduced-motion
    const mediaQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    if (mediaQuery.matches) {
      setFallbackReason('reduced-motion');
      setUseFallback(true);
      return;
    }

    // 2. Initialize WebGL Canvas & Particle Engine
    const canvas = canvasRef.current;
    if (!canvas) return;

    // Detect hardware tier: MacBook Air / mobile adapts particle count
    const isMobile = window.innerWidth < 768;
    const particleCount = isMobile ? 10500 : 16500;

    const engine = new WebGLParticleEngine(canvas, {
      particleCount,
      onComplete: () => {
        handleFinish();
      },
      onPhaseChange: (phase: string) => {
        setCurrentPhase(phase);
      },
    });

    const initSuccess = engine.init();
    if (!initSuccess) {
      console.warn('OMNIACT: WebGL initialization failed; transitioning to fallback.');
      setFallbackReason('webgl-unavailable');
      setUseFallback(true);
      return;
    }

    engineRef.current = engine;
    engine.start();

    // 3. Resize handling with ResizeObserver
    const handleResize = () => {
      if (engineRef.current) {
        engineRef.current.resize();
      }
    };
    window.addEventListener('resize', handleResize);

    // 4. Keyboard skip listener (Escape or Spacebar)
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' || e.key === ' ') {
        e.preventDefault();
        handleSkip();
      }
    };
    window.addEventListener('keydown', handleKeyDown);

    return () => {
      window.removeEventListener('resize', handleResize);
      window.removeEventListener('keydown', handleKeyDown);
      if (engineRef.current) {
        engineRef.current.destroy();
        engineRef.current = null;
      }
    };
  }, [handleFinish, handleSkip]);

  if (useFallback) {
    return <SplashFallback onComplete={onComplete} reason={fallbackReason} />;
  }

  const showTagline = currentPhase === 'hold' || currentPhase === 'dissolution';

  return (
    <div
      className={`fixed inset-0 z-[100] flex flex-col items-center justify-center bg-[#101419] overflow-hidden select-none transition-opacity duration-500 ease-out ${
        isExiting ? 'opacity-0 pointer-events-none' : 'opacity-100'
      }`}
    >
      {/* 3D WebGL Neural Crystal Particle Sculpture Canvas */}
      <canvas
        ref={canvasRef}
        className="absolute inset-0 w-full h-full block cursor-default"
      />

      {/* Atmospheric Vignette for Cinematic Depth */}
      <div className="absolute inset-0 pointer-events-none bg-[radial-gradient(ellipse_at_center,transparent_45%,rgba(7,8,11,0.75)_100%)]" />

      {/* Understated Brand Tagline during Wordmark Hold */}
      <AnimatePresence>
        {showTagline && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
            className="absolute bottom-[28%] md:bottom-[30%] pointer-events-none text-center px-4"
          >
            <p className="text-[11px] md:text-xs uppercase font-medium tracking-[0.38em] text-[#93C5FD]/85 drop-shadow-sm font-sans">
              Intelligence Beyond Answers
            </p>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Subtle, Accessible Skip Intro Pill */}
      <button
        onClick={handleSkip}
        className="absolute bottom-6 right-6 md:bottom-8 md:right-8 z-10 px-3.5 py-1.5 rounded-full text-[11px] font-medium tracking-widest uppercase text-[#9CA3AF] hover:text-white border border-white/10 hover:border-white/20 bg-white/5 hover:bg-white/10 backdrop-blur-md transition-all shadow-subtle focus:outline-none focus:ring-1 focus:ring-[#3B82F6]/50"
        aria-label="Skip intro animation"
      >
        Skip intro
      </button>
    </div>
  );
};
