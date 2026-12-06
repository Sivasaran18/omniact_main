import React, { useEffect, useRef } from 'react';
import Lenis from 'lenis';
import { Room01Awakening } from './rooms/Room01Awakening';
import { Room02Vision } from './rooms/Room02Vision';
import { CinematicEnding } from './components/CinematicEnding';

interface LandingPageProps {
  onLaunchApp: () => void;
}

export const LandingPage: React.FC<LandingPageProps> = ({ onLaunchApp }) => {
  const lenisRef = useRef<Lenis | null>(null);

  useEffect(() => {
    // Check reduced motion preference
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    if (!prefersReducedMotion) {
      const lenis = new Lenis({
        duration: 1.15,
        easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
        touchMultiplier: 1.4,
      });

      lenisRef.current = lenis;
      (window as any).lenis = lenis;

      let rafId: number;
      function raf(time: number) {
        lenis.raf(time);
        rafId = requestAnimationFrame(raf);
      }
      rafId = requestAnimationFrame(raf);

      return () => {
        cancelAnimationFrame(rafId);
        lenis.destroy();
        lenisRef.current = null;
        delete (window as any).lenis;
      };
    }
  }, []);

  return (
    <div className="relative w-full bg-[#080B0F] text-[#F5F7FA] font-sans antialiased selection:bg-[#719CF5]/30 selection:text-white">
      {/* 
        NO FIXED NAVBAR / NO TOP FLOATING CONTAINER / NO EXHIBITION HUD
        The first screen is completely blank and near-black.
      */}

      {/* CHAPTER 1: SCROLL-DRIVEN 3D BRAIN & OMNIACT FORMATION */}
      <Room01Awakening />

      {/* CHAPTER 2: EDITORIAL VISION STATEMENT REVEAL */}
      <Room02Vision />

      {/* CHAPTER 3: MINIMAL CINEMATIC FINALE & SOLE LAUNCH CTA */}
      <CinematicEnding onLaunchApp={onLaunchApp} />
    </div>
  );
};
