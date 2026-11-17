"use client";

import React from "react";
import { Navbar } from "./Navbar";
import { Language, UIStrings } from "@/lib/strings";

interface NavProps {
  lang: Language;
  onLanguageToggle: () => void;
  t: UIStrings;
}

export function NavigationRail({ lang, onLanguageToggle, t }: NavProps) {
  return <Navbar lang={lang} onLanguageToggle={onLanguageToggle} t={t} />;
}
