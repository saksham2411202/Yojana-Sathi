"use client";

import React from "react";
import Link from "next/link";
import { UIStrings } from "@/lib/strings";

interface FooterProps {
  t?: UIStrings;
}

export function Footer({}: FooterProps) {
  return (
    <footer className="w-full py-8 px-4 text-center border-t-2 border-[#E07B39] bg-[#1B4332] text-xs text-white/90">
      <div className="max-w-4xl mx-auto flex flex-col sm:flex-row items-center justify-center gap-3">
        <span>
          Yojana Saathi · Built with official Government of India data · Not affiliated with any political party
        </span>
        <span className="hidden sm:inline">·</span>
        <div className="flex items-center gap-3">
          <Link href="/about" className="hover:text-[#C9A84C] text-white underline transition-colors">
            About
          </Link>
          <span>·</span>
          {process.env.NEXT_PUBLIC_ISSUES_URL ? (
            <a
              href={`${process.env.NEXT_PUBLIC_ISSUES_URL}/new`}
              target="_blank"
              rel="noopener noreferrer"
              className="hover:text-[#C9A84C] text-white underline transition-colors"
            >
              Report wrong info
            </a>
          ) : (
            <Link href="/about#correction" className="hover:text-[#C9A84C] text-white underline transition-colors">
              Report wrong info
            </Link>
          )}
        </div>
      </div>
    </footer>
  );
}
