import React, { useRef, useEffect } from 'react';
import { Check } from 'lucide-react';
import { useLanguage } from '../../hooks/useLanguage';
import { AudioHelper } from '../common/AudioHelper';
import { VoiceInputButton } from './VoiceInputButton';

export type QuestionInputMethod = 'touch_choice' | 'text_typed' | 'voice_transcript';

interface QuestionCardProps {
  question: any;
  questionNumber?: number;
  sectionLabel?: string;
  value: string;
  onChange: (val: string, inputMethod?: QuestionInputMethod) => void;
}

const CHOICE_NOTE_SEP = ' — ';

const EXCLUSIVE_NEGATIVE_OPTIONS = new Set([
  'None of these',
  'इनमें से कोई नहीं',
  'None of the above',
  'उपरोक्त में से कोई नहीं',
  'No known allergies',
  'कोई ज्ञात एलर्जी नहीं',
  'None known',
  'कोई ज्ञात नहीं',
  'No prior tests or visits',
  'कोई पिछली जांच या परामर्श नहीं',
]);

function normalizeOptionToActiveLanguage(
  rawOption: string,
  activeOptions: string[],
  optionsEn: string[],
  optionsHi: string[]
): string | null {
  const clean = rawOption.trim();
  if (!clean) return null;
  if (activeOptions.includes(clean)) return clean;
  const enIdx = optionsEn.indexOf(clean);
  if (enIdx !== -1 && activeOptions[enIdx]) return activeOptions[enIdx];
  const hiIdx = optionsHi.indexOf(clean);
  if (hiIdx !== -1 && activeOptions[hiIdx]) return activeOptions[hiIdx];
  return null;
}

function splitSelectionAndNotes(
  rawValue: string,
  options: string[],
  optionsEn: string[] = [],
  optionsHi: string[] = []
) {
  if (!rawValue) {
    return { selectedList: [] as string[], selectedSingle: '', notes: '' };
  }

  const mapList = (candidates: string[]) =>
    candidates
      .map((c) => normalizeOptionToActiveLanguage(c, options, optionsEn, optionsHi))
      .filter((x): x is string => Boolean(x));

  const sepIdx = rawValue.indexOf(CHOICE_NOTE_SEP);
  if (sepIdx !== -1) {
    const head = rawValue.slice(0, sepIdx);
    const notes = rawValue.slice(sepIdx + CHOICE_NOTE_SEP.length);
    const rawParts = head.split(',').map((s) => s.trim()).filter(Boolean);
    const mapped = mapList(rawParts);
    if (mapped.length > 0) {
      return { selectedList: mapped, selectedSingle: mapped[0], notes };
    }
  }

  const singleDirect = normalizeOptionToActiveLanguage(rawValue, options, optionsEn, optionsHi);
  if (singleDirect) {
    return { selectedList: [singleDirect], selectedSingle: singleDirect, notes: '' };
  }

  const parts = rawValue
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
  const mappedAll = mapList(parts);
  if (parts.length > 0 && mappedAll.length === parts.length) {
    return { selectedList: mappedAll, selectedSingle: mappedAll[0], notes: '' };
  }

  return { selectedList: [] as string[], selectedSingle: '', notes: rawValue };
}

function buildCompositeValue(selectedItems: string[], notes: string): string {
  const head = selectedItems.join(', ');
  if (head && notes) {
    return `${head}${CHOICE_NOTE_SEP}${notes}`;
  }
  if (head) {
    return head;
  }
  return notes;
}

export const QuestionCard: React.FC<QuestionCardProps> = ({
  question,
  questionNumber,
  sectionLabel,
  value,
  onChange,
}) => {
  const { language, t } = useLanguage();

  const questionText = language === 'hi' ? question.text_hi : question.text_en;
  const optionsEn: string[] = question.options_en || [];
  const optionsHi: string[] = question.options_hi || [];
  const options: string[] =
    language === 'hi'
      ? (optionsHi.length > 0 ? optionsHi : optionsEn)
      : optionsEn;

  const isMultiSelect =
    question.type === 'multiselect' || question.type === 'multiselect_and_text';
  const hasNotesBox =
    question.type === 'text' ||
    question.type === 'choice_and_text' ||
    question.type === 'multiselect_and_text';
  const hasOptionsGrid =
    question.type === 'choice' ||
    question.type === 'choice_and_text' ||
    question.type === 'multiselect' ||
    question.type === 'multiselect_and_text';

  const parsed = hasOptionsGrid
    ? splitSelectionAndNotes(value || '', options, optionsEn, optionsHi)
    : { selectedList: [] as string[], selectedSingle: '', notes: value || '' };

  // Keep refs updated so consecutive finalized voice utterances append cleanly without stale closures
  const latestNotesRef = useRef(parsed.notes);
  const latestSelectedRef = useRef(parsed.selectedList);
  useEffect(() => {
    latestNotesRef.current = parsed.notes;
    latestSelectedRef.current = parsed.selectedList;
  }, [parsed.notes, parsed.selectedList]);

  const handleChoiceSelect = (opt: string) => {
    if (question.type === 'choice_and_text') {
      const nextList = parsed.selectedSingle === opt ? [] : [opt];
      onChange(buildCompositeValue(nextList, parsed.notes), 'touch_choice');
    } else {
      onChange(opt, 'touch_choice');
    }
  };

  const handleMultiselectToggle = (opt: string) => {
    let currentList = [...parsed.selectedList];

    if (currentList.includes(opt)) {
      currentList = currentList.filter((item) => item !== opt);
    } else if (EXCLUSIVE_NEGATIVE_OPTIONS.has(opt)) {
      currentList = [opt];
    } else {
      currentList = currentList.filter((item) => !EXCLUSIVE_NEGATIVE_OPTIONS.has(item));
      currentList.push(opt);
    }

    if (question.type === 'multiselect_and_text') {
      onChange(buildCompositeValue(currentList, parsed.notes), 'touch_choice');
    } else {
      onChange(currentList.join(', '), 'touch_choice');
    }
  };

  const isOptionSelected = (opt: string) => {
    if (isMultiSelect) {
      return parsed.selectedList.includes(opt);
    }
    return parsed.selectedSingle === opt || value === opt;
  };

  const handleNotesChange = (nextNotes: string, method: QuestionInputMethod = 'text_typed') => {
    latestNotesRef.current = nextNotes;
    if (hasOptionsGrid) {
      onChange(buildCompositeValue(latestSelectedRef.current, nextNotes), method);
    } else {
      onChange(nextNotes, method);
    }
  };

  const handleVoiceAppend = (spokenChunk: string) => {
    const clean = spokenChunk.trim();
    if (!clean) return;
    const current = latestNotesRef.current || '';
    const updated = current.trimEnd() ? `${current.trimEnd()} ${clean}` : clean;
    handleNotesChange(updated, 'voice_transcript');
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 sm:p-6 space-y-4">
      {/* Header: Question Number, Section Badge & Audio Button */}
      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3 pb-3 border-b border-slate-100">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            {questionNumber !== undefined && (
              <span className="text-2xs font-extrabold uppercase tracking-wider text-white bg-brand-700 px-2 py-0.5 rounded">
                Q{questionNumber}
              </span>
            )}
            <span className="text-2xs font-bold uppercase tracking-wider text-brand-800 bg-brand-50 px-2 py-0.5 rounded border border-brand-200">
              {sectionLabel || question.id}
            </span>
            {question.required && (
              <span className="text-2xs font-bold uppercase tracking-wider text-amber-800 bg-amber-50 px-2 py-0.5 rounded border border-amber-200">
                * {t.interview.requiredBadge}
              </span>
            )}
          </div>
          <h3 className="text-base sm:text-lg font-bold text-slate-900 leading-snug">
            {questionText}
          </h3>
        </div>
        <div className="shrink-0">
          <AudioHelper textToRead={questionText} />
        </div>
      </div>

      {/* 1. Scale 1-10 */}
      {question.type === 'scale' && (
        <div className="space-y-3">
          <p className="text-xs text-slate-500 font-medium">{t.interview.severityLabel}</p>
          <div className="grid grid-cols-5 sm:grid-cols-10 gap-2">
            {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((num) => {
              const selected = String(value) === String(num);
              const colorClass =
                num <= 3
                  ? 'hover:border-emerald-400'
                  : num <= 6
                  ? 'hover:border-amber-400'
                  : 'hover:border-emergency-400';

              const activeBg =
                num <= 3
                  ? 'bg-emerald-600 text-white'
                  : num <= 6
                  ? 'bg-amber-600 text-white'
                  : 'bg-emergency-600 text-white';

              return (
                <button
                  key={num}
                  type="button"
                  onClick={() => onChange(String(num), 'touch_choice')}
                  className={`h-12 rounded-xl font-bold text-base flex items-center justify-center border-2 transition-all active:scale-95 ${colorClass} ${
                    selected
                      ? `${activeBg} shadow-md scale-105 border-transparent`
                      : 'bg-slate-50 border-slate-200 text-slate-800'
                  }`}
                >
                  {num}
                </button>
              );
            })}
          </div>
          <div className="flex justify-between text-2xs font-semibold text-slate-400 px-1">
            <span>Mild / हल्का</span>
            <span>Moderate / मध्यम</span>
            <span>Severe / असहनीय</span>
          </div>
        </div>
      )}

      {/* 2. Choice / Multiselect Options */}
      {hasOptionsGrid && (
        <div className="space-y-2.5">
          <p className="text-xs text-slate-500 font-medium">
            {isMultiSelect ? t.interview.selectMultiple : t.interview.selectOne}
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {options.map((opt: string, i: number) => {
              const selected = isOptionSelected(opt);
              return (
                <button
                  key={i}
                  type="button"
                  onClick={() =>
                    isMultiSelect
                      ? handleMultiselectToggle(opt)
                      : handleChoiceSelect(opt)
                  }
                  className={`p-3 rounded-xl text-left font-medium text-xs sm:text-sm border-2 transition-all flex items-center justify-between gap-2.5 active:scale-98 ${
                    selected
                      ? 'border-brand-600 bg-brand-50/70 text-brand-900 shadow-xs'
                      : 'border-slate-200 bg-white hover:border-slate-300 text-slate-800'
                  }`}
                >
                  <span>{opt}</span>
                  <div
                    className={`w-4 h-4 ${isMultiSelect ? 'rounded' : 'rounded-full'} border flex items-center justify-center shrink-0 ${
                      selected
                        ? 'bg-brand-600 border-brand-600 text-white'
                        : 'border-slate-300 bg-slate-100'
                    }`}
                  >
                    {selected && <Check className="w-3 h-3" />}
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* 3. Text Input & Voice Dictation */}
      {hasNotesBox && (
        <div className="space-y-2 pt-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label className="text-xs font-semibold text-slate-700">
              {language === 'hi'
                ? 'अतिरिक्त विवरण लिखें या बोलें:'
                : 'Additional Details or Manual Input:'}
            </label>
            <VoiceInputButton onTranscriptCaptured={handleVoiceAppend} />
          </div>
          <textarea
            rows={2}
            value={parsed.notes}
            onChange={(e) => handleNotesChange(e.target.value, 'text_typed')}
            placeholder={
              language === 'hi'
                ? question.placeholder_hi || t.interview.typeHere
                : question.placeholder_en || t.interview.typeHere
            }
            className="w-full rounded-xl border border-slate-300 p-3 text-sm text-slate-900 focus:ring-2 focus:ring-brand-500 focus:border-brand-500 shadow-xs"
          />
        </div>
      )}
    </div>
  );
};
