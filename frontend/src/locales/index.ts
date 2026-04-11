import { en } from "./en";
import { ru } from "./ru";

export const locales = {
  ru,
  en,
} as const;

export type LocaleCode = keyof typeof locales;

export const LOCALE_STORAGE_KEY = "bunker_locale";
