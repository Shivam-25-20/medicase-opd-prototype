import type { LanguageCode } from "../types/api";
import { en, type TranslationDictionary } from "./en";
import { hi } from "./hi";

export type { TranslationDictionary };

const DICTIONARIES: Record<LanguageCode, TranslationDictionary> = {
  en,
  hi,
};

export function getDictionary(lang: LanguageCode): TranslationDictionary {
  return DICTIONARIES[lang] ?? en;
}
