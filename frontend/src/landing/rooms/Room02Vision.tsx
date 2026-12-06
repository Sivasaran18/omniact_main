import React, { useEffect, useRef, useState } from 'react';

export const Room02Vision: React.FC = () => {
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

  // Words breakdown for gradual illumination
  const statementWords = [
    { text: "Intelligence", highlight: true },
    { text: "should" },
    { text: "do" },
    { text: "more" },
    { text: "than" },
    { text: "answer." },
    { text: "It" },
    { text: "should" },
    { text: "understand", highlight: true },
    { text: "your" },
    { text: "intent," },
    { text: "connect", highlight: true },
    { text: "the" },
    { text: "right" },
    { text: "tools," },
    { text: "and" },
    { text: "turn" },
    { text: "an" },
    { text: "idea" },
    { text: "into" },
    { text: "meaningful", highlight: true },
    { text: "action.", highlight: true },
  ];

  return (
    <section
      id="room-02"
      ref={containerRef}
      className="relative h-[250vh] w-full bg-[#080B0F]"
    >
      {/* Sticky 100vh Viewport */}
      <div className="sticky top-0 h-screen w-full flex flex-col justify-center px-6 sm:px-16 lg:px-28 max-w-7xl mx-auto overflow-hidden">
        {/* Dual-Layer Scrubbed Text Reveal */}
        <div className="relative max-w-5xl my-auto">
          <h2 className="font-serif text-3xl sm:text-5xl lg:text-6xl font-normal leading-[1.3] tracking-tight">
            {statementWords.map((word, idx) => {
              // Word illumination threshold based on index
              const threshold = idx / statementWords.length;
              const isLit = scrollProgress >= threshold;
              const opacity = isLit
                ? 1.0
                : Math.max(0.18, 1.0 - (threshold - scrollProgress) * 3);

              return (
                <span
                  key={idx}
                  style={{ opacity }}
                  className={`inline-block mr-[0.3em] transition-opacity duration-150 ${
                    isLit
                      ? word.highlight
                        ? 'text-[#719CF5]'
                        : 'text-[#F5F7FA]'
                      : 'text-[#8392A4]/40'
                  }`}
                >
                  {word.text}
                </span>
              );
            })}
          </h2>

          {/* Supporting Statement (Reveals in second half of progress) */}
          <div
            style={{
              opacity: Math.max(0, (scrollProgress - 0.65) / 0.35),
              transform: `translateY(${(1 - Math.max(0, (scrollProgress - 0.65) / 0.35)) * 16}px)`,
            }}
            className="mt-10 sm:mt-14 max-w-xl transition-all duration-300"
          >
            <p className="text-base sm:text-xl text-[#B1BDCA] font-normal leading-relaxed">
              One unified workspace for thinking, creating, researching, organizing, and acting.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
};

