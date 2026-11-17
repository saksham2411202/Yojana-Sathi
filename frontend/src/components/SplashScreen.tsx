"use client";

import React, { useEffect, useState, useCallback } from "react";
import { motion, AnimatePresence, useReducedMotion } from "framer-motion";

export function SplashScreen() {
  const shouldReduceMotion = useReducedMotion();
  const [isVisible, setIsVisible] = useState(true);
  const [shouldAnimateExit, setShouldAnimateExit] = useState(true);

  const dismissSplash = useCallback(() => {
    try {
      sessionStorage.setItem("ys_splash_seen", "1");
    } catch {
      // Ignore sessionStorage restrictions in private/sandboxed contexts
    }
    setIsVisible(false);

    // Fallback timer to ensure data-splash is set and body unlocked even if animation is interrupted
    setTimeout(() => {
      try {
        document.documentElement.setAttribute("data-splash", "seen");
        document.body.style.overflow = "";
      } catch {}
    }, shouldReduceMotion ? 350 : 600);
  }, [shouldReduceMotion]);

  useEffect(() => {
    try {
      if (sessionStorage.getItem("ys_splash_seen")) {
        setShouldAnimateExit(false);
        setIsVisible(false);
        document.documentElement.setAttribute("data-splash", "seen");
        document.body.style.overflow = "";
        return;
      }
    } catch {
      // sessionStorage unavailable
    }

    // Auto-advance animation sequence (~2.6s display + ~0.55s exit = ~3.15s total)
    const exitDelay = shouldReduceMotion ? 800 : 2600;
    const timer = setTimeout(() => {
      dismissSplash();
    }, exitDelay);

    return () => {
      clearTimeout(timer);
    };
  }, [dismissSplash, shouldReduceMotion]);

  const handleExitComplete = () => {
    try {
      document.documentElement.setAttribute("data-splash", "seen");
    } catch {}
    document.body.style.overflow = "";
  };

  const chakraSpokes = Array.from({ length: 24 }, (_, i) => {
    const angle = (i * 15 * Math.PI) / 180;
    return {
      x2: 50 + 11 * Math.cos(angle),
      y2: 50 + 11 * Math.sin(angle),
    };
  });

  return (
    <AnimatePresence onExitComplete={handleExitComplete}>
      {isVisible && (
        <motion.div
          id="ys-splash"
          role="status"
          aria-live="polite"
          aria-label="Loading Yojana Saathi"
          initial={false}
          animate={{ opacity: 1 }}
          exit={
            shouldAnimateExit
              ? {
                  opacity: 0,
                  y: shouldReduceMotion ? 0 : -16,
                  filter: shouldReduceMotion ? "none" : "blur(8px)",
                }
              : { opacity: 0 }
          }
          transition={
            shouldAnimateExit
              ? {
                  duration: shouldReduceMotion ? 0.3 : 0.55,
                  ease: [0.22, 1, 0.36, 1],
                }
              : { duration: 0 }
          }
          className="fixed inset-0 z-[9999] w-screen h-[100dvh] overflow-hidden flex flex-col items-center justify-center select-none"
          style={{
            background: "linear-gradient(135deg, #0A1F44 0%, #082654 50%, #0B3A8C 100%)",
          }}
        >
          {/* Subtle animated radial background glow */}
          <div
            className="absolute inset-0 pointer-events-none"
            style={{
              background:
                "radial-gradient(circle at 50% 50%, rgba(255, 153, 51, 0.12) 0%, rgba(11, 58, 140, 0.25) 45%, rgba(10, 31, 68, 0) 75%)",
            }}
          />

          {/* Subtle ambient light particles */}
          <div className="absolute inset-0 pointer-events-none overflow-hidden opacity-30">
            {[
              { id: 1, top: "18%", left: "22%", size: 3, delay: 0 },
              { id: 2, top: "28%", left: "75%", size: 4, delay: 0.3 },
              { id: 3, top: "65%", left: "15%", size: 2, delay: 0.6 },
              { id: 4, top: "72%", left: "82%", size: 3, delay: 0.2 },
              { id: 5, top: "40%", left: "88%", size: 2.5, delay: 0.5 },
              { id: 6, top: "80%", left: "35%", size: 3, delay: 0.4 },
            ].map((p) => (
              <span
                key={p.id}
                className="absolute rounded-full bg-white/60 animate-pulse"
                style={{
                  top: p.top,
                  left: p.left,
                  width: `${p.size}px`,
                  height: `${p.size}px`,
                  animationDuration: "2.4s",
                  animationDelay: `${p.delay}s`,
                }}
              />
            ))}
          </div>

          {/* Main Brand Content */}
          <div className="relative z-10 flex flex-col items-center text-center px-4 max-w-lg w-full">
            {/* Center Logo: Emblem + Typography */}
            <motion.div
              initial={shouldReduceMotion ? { opacity: 0 } : { opacity: 0, scale: 0.85 }}
              animate={shouldReduceMotion ? { opacity: 1 } : { opacity: 1, scale: 1 }}
              transition={{
                duration: 0.6,
                ease: [0.22, 1, 0.36, 1],
              }}
              className="flex flex-col sm:flex-row items-center justify-center gap-3.5 mb-4"
            >
              {/* Tricolor Emblem Circle with Ashoka Chakra */}
              <div className="relative w-16 h-16 sm:w-20 sm:h-20 shrink-0 drop-shadow-lg">
                <svg
                  viewBox="0 0 100 100"
                  className="w-full h-full"
                  fill="none"
                  xmlns="http://www.w3.org/2000/svg"
                >
                  <defs>
                    <clipPath id="emblemCircleClip">
                      <circle cx="50" cy="50" r="48" />
                    </clipPath>
                    <filter id="subtleGlow" x="-20%" y="-20%" width="140%" height="140%">
                      <feDropShadow dx="0" dy="2" stdDeviation="3" floodColor="#000000" floodOpacity="0.4" />
                    </filter>
                  </defs>

                  {/* Outer subtle ring */}
                  <circle
                    cx="50"
                    cy="50"
                    r="48.5"
                    stroke="rgba(255, 255, 255, 0.25)"
                    strokeWidth="1.5"
                    fill="none"
                  />

                  {/* Clipped Tricolor Bands */}
                  <g clipPath="url(#emblemCircleClip)" filter="url(#subtleGlow)">
                    {/* Saffron Top Band */}
                    <rect x="0" y="0" width="100" height="33.33" fill="#FF9933" />
                    {/* White Middle Band */}
                    <rect x="0" y="33.33" width="100" height="33.34" fill="#FFFFFF" />
                    {/* Green Bottom Band */}
                    <rect x="0" y="66.67" width="100" height="33.33" fill="#138808" />

                    {/* Ashoka Chakra in Center */}
                    <circle cx="50" cy="50" r="11" stroke="#000080" strokeWidth="1.4" fill="none" />
                    <circle cx="50" cy="50" r="2.4" fill="#000080" />
                    {chakraSpokes.map((spoke, i) => (
                      <line
                        key={i}
                        x1="50"
                        y1="50"
                        x2={spoke.x2}
                        y2={spoke.y2}
                        stroke="#000080"
                        strokeWidth="0.8"
                      />
                    ))}
                  </g>
                </svg>
              </div>

              {/* Title: "Yojana" in white, "Saathi" in saffron #FF9933 */}
              <h1 className="text-[clamp(2rem,6vw,3.25rem)] font-black tracking-tight leading-none font-heading">
                <span className="text-white">Yojana </span>
                <span className="text-[#FF9933]">Saathi</span>
              </h1>
            </motion.div>

            {/* Tagline: "Sarkari Yojana, Ab Sabke Liye!" */}
            <motion.p
              initial={
                shouldReduceMotion
                  ? { opacity: 0 }
                  : { opacity: 0, y: 12, letterSpacing: "0.02em" }
              }
              animate={
                shouldReduceMotion
                  ? { opacity: 1 }
                  : { opacity: 1, y: 0, letterSpacing: "0.05em" }
              }
              transition={{
                delay: shouldReduceMotion ? 0 : 0.6,
                duration: shouldReduceMotion ? 0.4 : 0.8,
                ease: [0.22, 1, 0.36, 1],
              }}
              className="text-[clamp(0.9rem,2.5vw,1.15rem)] font-medium text-white/90 font-body mb-8 drop-shadow-xs"
            >
              Sarkari Yojana, Ab Sabke Liye!
            </motion.p>

            {/* Thin Tricolor Progress Bar */}
            <div className="w-56 sm:w-64 max-w-[75vw] h-1 rounded-full bg-white/15 overflow-hidden shadow-inner">
              <motion.div
                initial={shouldReduceMotion ? { scaleX: 1 } : { scaleX: 0 }}
                animate={{ scaleX: 1 }}
                transition={
                  shouldReduceMotion
                    ? { duration: 0.6 }
                    : {
                        delay: 0.4,
                        duration: 2.2,
                        ease: [0.22, 1, 0.36, 1],
                      }
                }
                style={{
                  transformOrigin: "left",
                  background: "linear-gradient(90deg, #FF9933 0%, #FFFFFF 50%, #138808 100%)",
                }}
                className="h-full w-full rounded-full"
              />
            </div>
          </div>

          {/* Subtle Skip Button (bottom-right) */}
          <button
            type="button"
            onClick={dismissSplash}
            className="absolute bottom-6 right-6 z-20 text-xs font-medium text-white/60 hover:text-white px-3 py-1.5 rounded-full bg-white/10 hover:bg-white/20 backdrop-blur-xs border border-white/10 transition-colors focus:outline-hidden focus:ring-1 focus:ring-white/40"
          >
            Skip &rarr;
          </button>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
