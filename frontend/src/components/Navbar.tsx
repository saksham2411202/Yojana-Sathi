"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, Search, X } from "lucide-react";
import { ThemeToggle } from "./ThemeToggle";
import { CommandPalette } from "./CommandPalette";
import { Language, STRINGS, UIStrings } from "@/lib/strings";

interface NavbarProps {
  lang?: Language;
  onLanguageToggle?: () => void;
  t?: UIStrings;
}

export function Navbar({ lang: propLang, onLanguageToggle: propToggle, t: propT }: NavbarProps) {
  const pathname = usePathname();
  const [lang, setLang] = useState<Language>(propLang || "en");
  const [isCommandOpen, setIsCommandOpen] = useState(false);
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const [isScrolled, setIsScrolled] = useState(false);

  useEffect(() => {
    if (propLang) {
      setLang(propLang);
      return;
    }
    const saved = sessionStorage.getItem("yojana_lang") as Language | null;
    if (saved) setLang(saved);
  }, [propLang]);

  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 50);
    };
    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setIsCommandOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  // Close mobile drawer on route change
  useEffect(() => {
    setMobileDrawerOpen(false);
  }, [pathname]);

  const handleLanguageToggle = () => {
    if (propToggle) {
      propToggle();
    } else {
      const next: Language = lang === "en" ? "hi" : "en";
      setLang(next);
      sessionStorage.setItem("yojana_lang", next);
      window.dispatchEvent(new Event("storage"));
    }
  };

  const t = propT || STRINGS[lang];

  const navLinks = [
    { href: "/", label: lang === "hi" ? "होम" : "Home" },
    { href: "/schemes", label: lang === "hi" ? "योजनाएं" : "Schemes" },
    { href: "/match", label: lang === "hi" ? "पात्रता जांच" : "Check Eligibility" },
    { href: "/guides", label: lang === "hi" ? "मार्गदर्शिका" : "Guides" },
    { href: "/news", label: "News" },
    { href: "/jobs", label: "Jobs" },
    { href: "/faqs", label: lang === "hi" ? "प्रश्नोत्तरी" : "FAQs" },
    { href: "/about", label: lang === "hi" ? "परिचय" : "About" },
  ];

  const isActive = (href: string) => {
    if (href === "/") return pathname === "/";
    return pathname?.startsWith(href);
  };

  return (
    <>
      <header
        className={`sticky top-0 z-50 w-full bg-white dark:bg-[#162820] border-b border-[#E8E0D0] dark:border-[#2A3F35] transition-all duration-200 ${
          isScrolled ? "shadow-md" : ""
        }`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          {/* LEFT: Logo & Brand */}
          <Link href="/" className="flex items-center gap-2.5 shrink-0 group">
            <div className="w-8 h-8 rounded-full bg-[#1B4332] text-white flex items-center justify-center font-heading font-black text-xs tracking-wider shadow-xs">
              YS
            </div>
            <div className="flex flex-col">
              <span className="font-heading font-bold text-base text-[#1A1A1A] dark:text-[#F5F0E8] leading-tight group-hover:text-[#1B4332] dark:group-hover:text-[#C9A84C] transition-colors">
                Yojana Saathi
              </span>
              <span className="text-[10px] text-[#5C5C5C] dark:text-[#A0AEC0] font-medium leading-none hidden sm:inline">
                Official Directory
              </span>
            </div>
          </Link>

          {/* CENTER: Desktop Navigation */}
          <nav className="hidden md:flex items-center gap-6 lg:gap-8 text-sm font-medium">
            {navLinks.map((item) => {
              const active = isActive(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`py-1 transition-colors duration-150 ${
                    active
                      ? "text-[#1B4332] dark:text-[#C9A84C] font-bold border-b-2 border-[#E07B39]"
                      : "text-[#5C5C5C] dark:text-[#A0AEC0] hover:text-[#1B4332] dark:hover:text-[#F5F0E8]"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>

          {/* RIGHT: Search, Language, Theme, Mobile toggle */}
          <div className="flex items-center gap-2 sm:gap-3">
            {/* Ctrl+K Search Pill */}
            <button
              onClick={() => setIsCommandOpen(true)}
              className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFAF5] dark:bg-[#0F1F18] text-xs text-[#5C5C5C] dark:text-[#A0AEC0] hover:border-[#E07B39] transition-all cursor-pointer"
              title="Search schemes (Ctrl+K)"
            >
              <Search className="w-3.5 h-3.5 text-[#5C5C5C] dark:text-[#A0AEC0]" />
              <span className="text-[11px]">{lang === "hi" ? "खोजें..." : "Search..."}</span>
              <kbd className="text-[9px] font-mono font-bold bg-[#E8E0D0]/60 dark:bg-[#2A3F35] text-[#1A1A1A] dark:text-[#F5F0E8] px-1.5 py-0.5 rounded">
                Ctrl+K
              </kbd>
            </button>

            {/* Language toggle button */}
            <button
              onClick={handleLanguageToggle}
              className="px-2.5 py-1 sm:px-3 sm:py-1.5 rounded-full border border-[#E8E0D0] dark:border-[#2A3F35] bg-white dark:bg-[#162820] text-xs font-bold text-[#1B4332] dark:text-[#C9A84C] hover:border-[#E07B39] transition-all"
              title="Switch Language"
            >
              {lang === "en" ? "हिन्दी" : "English"}
            </button>

            {/* Dark Mode Icon */}
            <ThemeToggle />

            {/* Mobile Hamburger Button */}
            <button
              onClick={() => setMobileDrawerOpen((prev) => !prev)}
              className="md:hidden p-2 rounded-xl text-[#1A1A1A] dark:text-[#F5F0E8] hover:bg-[#FDFAF5] dark:hover:bg-[#0F1F18]"
              aria-label="Toggle menu"
            >
              {mobileDrawerOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>
      </header>

      {/* MOBILE LEFT DRAWER */}
      {mobileDrawerOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          {/* Backdrop */}
          <div
            className="fixed inset-0 bg-black/50 backdrop-blur-xs transition-opacity"
            onClick={() => setMobileDrawerOpen(false)}
          />

          {/* Drawer content */}
          <div className="relative w-72 max-w-[80vw] h-full bg-white dark:bg-[#162820] border-r border-[#E8E0D0] dark:border-[#2A3F35] p-6 flex flex-col justify-between shadow-2xl z-10 animate-in slide-in-from-left duration-200">
            <div className="space-y-6">
              {/* Drawer header */}
              <div className="flex items-center justify-between pb-4 border-b border-[#E8E0D0] dark:border-[#2A3F35]">
                <Link
                  href="/"
                  onClick={() => setMobileDrawerOpen(false)}
                  className="flex items-center gap-2.5"
                >
                  <div className="w-8 h-8 rounded-full bg-[#1B4332] text-white flex items-center justify-center font-heading font-black text-xs">
                    YS
                  </div>
                  <div>
                    <div className="font-heading font-bold text-sm text-[#1A1A1A] dark:text-[#F5F0E8]">
                      Yojana Saathi
                    </div>
                    <div className="text-[10px] text-[#5C5C5C] dark:text-[#A0AEC0]">
                      Official Directory
                    </div>
                  </div>
                </Link>
                <button
                  onClick={() => setMobileDrawerOpen(false)}
                  className="p-1 rounded-lg text-[#5C5C5C] hover:text-[#1A1A1A]"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Mobile Search button */}
              <button
                onClick={() => {
                  setMobileDrawerOpen(false);
                  setIsCommandOpen(true);
                }}
                className="w-full flex items-center justify-between px-3 py-2 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFAF5] dark:bg-[#0F1F18] text-xs text-[#5C5C5C]"
              >
                <span className="flex items-center gap-2">
                  <Search className="w-3.5 h-3.5" />
                  <span>{lang === "hi" ? "योजनाएं खोजें..." : "Search schemes..."}</span>
                </span>
                <kbd className="text-[9px] font-mono font-bold bg-[#E8E0D0]/60 dark:bg-[#2A3F35] px-1 rounded">
                  Ctrl+K
                </kbd>
              </button>

              {/* Nav links */}
              <nav className="flex flex-col space-y-1">
                {navLinks.map((item) => {
                  const active = isActive(item.href);
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setMobileDrawerOpen(false)}
                      className={`px-3 py-2.5 rounded-xl text-sm font-semibold transition-all ${
                        active
                          ? "bg-[#FFF8F3] dark:bg-[#2A3F35] text-[#1B4332] dark:text-[#C9A84C] border-l-4 border-[#E07B39]"
                          : "text-[#5C5C5C] dark:text-[#A0AEC0] hover:bg-[#FDFAF5] dark:hover:bg-[#0F1F18] hover:text-[#1A1A1A] dark:hover:text-[#F5F0E8]"
                      }`}
                    >
                      {item.label}
                    </Link>
                  );
                })}
              </nav>
            </div>

            {/* Bottom info */}
            <div className="pt-4 border-t border-[#E8E0D0] dark:border-[#2A3F35] flex items-center justify-between text-xs text-[#5C5C5C]">
              <span>© 2026 Yojana Saathi</span>
              <button
                onClick={handleLanguageToggle}
                className="text-xs font-bold px-2 py-1 rounded border border-[#E8E0D0] text-[#1B4332] dark:text-[#C9A84C]"
              >
                {lang === "en" ? "हिन्दी" : "English"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Global Command Palette */}
      <CommandPalette
        isOpen={isCommandOpen}
        onClose={() => setIsCommandOpen(false)}
        lang={lang}
        t={t}
      />
    </>
  );
}
