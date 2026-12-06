import React, { useEffect, useRef, useState } from 'react';
import { ArrowRight, ArrowUp } from 'lucide-react';

interface CinematicEndingProps {
  onLaunchApp: () => void;
}

export const CinematicEnding: React.FC<CinematicEndingProps> = ({ onLaunchApp }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [scrollProgress, setScrollProgress] = useState(0);

  useEffect(() => {
    const handleScroll = () => {
      if (!containerRef.current) return;
      const rect = containerRef.current.getBoundingClientRect();
      const totalScrollable = rect.height - window.innerHeight;
      if (totalScrollable <= 0) return;

      const scrolled = -rect.top;
      const progress = Math.max(0, Math.min(1, scrolled / totalScrollable));
      setScrollProgress(progress);
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    handleScroll();
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const scrollToTop = () => {
    if (typeof window !== 'undefined') {
      if ((window as any).lenis) {
        (window as any).lenis.scrollTo(0);
      } else {
        window.scrollTo({ top: 0, behavior: 'smooth' });
      }
    }
  };

  // Masked reveal progressions based on scroll
  const line1Progress = Math.min(1, Math.max(0, scrollProgress * 2.5));
  const line2Progress = Math.min(1, Math.max(0, (scrollProgress - 0.2) * 2.5));
  const subProgress = Math.min(1, Math.max(0, (scrollProgress - 0.45) * 2.5));
  const ctaProgress = Math.min(1, Math.max(0, (scrollProgress - 0.65) * 2.5));

  return (
    <section
      ref={containerRef}
      className="relative h-[220vh] w-full bg-[#080B0F] text-[#F5F7FA]"
    >
      {/* Sticky 100vh Viewport */}
      <div className="sticky top-0 h-screen w-full flex flex-col justify-between py-12 sm:py-16 px-6 sm:px-16 lg:px-24 max-w-7xl mx-auto overflow-hidden">
        
        {/* Top Spacer for architectural negative space */}
        <div className="w-full h-8" />

        {/* Central Masked Editorial Statement & Primary CTA */}
        <div className="max-w-4xl mx-auto text-center space-y-8 sm:space-y-10 my-auto">
          
          {/* Masked Headline 1: "Beyond answers." */}
          <div className="overflow-hidden py-1">
            <h2
              className="font-serif text-5xl sm:text-7xl lg:text-8xl font-normal tracking-tight text-[#8392A4]/70 transition-transform duration-300 ease-out"
              style={{
                transform: `translateY(${(1 - line1Progress) * 100}%)`,
                opacity: line1Progress,
              }}
            >
              Beyond answers.
            </h2>
          </div>

          {/* Masked Headline 2: "Into action." */}
          <div className="overflow-hidden py-1">
            <h2
              className="font-serif text-5xl sm:text-7xl lg:text-8xl font-normal tracking-tight text-[#719CF5] italic transition-transform duration-300 ease-out"
              style={{
                transform: `translateY(${(1 - line2Progress) * 100}%)`,
                opacity: line2Progress,
              }}
            >
              Into action.
            </h2>
          </div>

          {/* Understated Supporting Copy */}
          <div
            className="transition-all duration-300 ease-out"
            style={{
              opacity: subProgress,
              transform: `translateY(${(1 - subProgress) * 14}px)`,
            }}
          >
            <p className="text-base sm:text-xl text-[#B1BDCA] font-normal tracking-wide">
              Your intelligence workspace is ready.
            </p>
          </div>

          {/* THE ONLY PRIMARY "Launch OMNIACT" CTA BUTTON */}
          <div
            className="pt-6 sm:pt-8 transition-all duration-300 ease-out"
            style={{
              opacity: ctaProgress,
              transform: `scale(${0.92 + ctaProgress * 0.08}) translateY(${(1 - ctaProgress) * 20}px)`,
            }}
          >
            <button
              onClick={onLaunchApp}
              className="group relative inline-flex items-center space-x-3.5 px-9 py-4 sm:px-11 sm:py-5 rounded-full bg-[#719CF5] hover:bg-[#5889F3] text-[#080B0F] font-mono font-bold text-sm sm:text-base tracking-wider uppercase transition-all duration-300 hover:scale-[1.03] active:scale-[0.98] shadow-glow-cobalt cursor-pointer"
            >
              <span>Launch OMNIACT</span>
              <ArrowRight className="w-4 h-4 group-hover:translate-x-1.5 transition-transform duration-200" />
            </button>
          </div>

        </div>

        {/* Minimal Editorial Footer */}
        <footer className="w-full pt-8 border-t border-[#354252]/30 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs font-mono text-[#8392A4]">
          <div className="flex items-center space-x-3">
            <span className="font-bold text-[#F5F7FA] tracking-widest uppercase">OMNIACT</span>
            <span className="text-[#354252]">•</span>
            <span>Intelligence Beyond Answers</span>
          </div>

          <button
            onClick={scrollToTop}
            className="text-[#8392A4] hover:text-[#719CF5] transition-colors flex items-center space-x-1 cursor-pointer group"
          >
            <span>Back to top</span>
            <ArrowUp className="w-3.5 h-3.5 group-hover:-translate-y-0.5 transition-transform duration-200" />
          </button>
        </footer>

      </div>
    </section>
  );
};

