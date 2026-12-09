import React from 'react';
import { Volume2, VolumeX } from 'lucide-react';
import { useSpeechSynthesis } from '../../hooks/useSpeechSynthesis';
import { useLanguage } from '../../hooks/useLanguage';

interface AudioHelperProps {
  textToRead: string;
  label?: string;
}

export const AudioHelper: React.FC<AudioHelperProps> = ({ textToRead, label }) => {
  const { language, t } = useLanguage();
  const { isSupported, isSpeaking, speak, stop } = useSpeechSynthesis(language);

  if (!isSupported || !textToRead) return null;

  return (
    <button
      type="button"
      onClick={() => (isSpeaking ? stop() : speak(textToRead))}
      aria-label={isSpeaking ? 'Stop reading question aloud' : (label || t.interview.speakQuestion)}
      title={isSpeaking ? 'Stop audio' : (label || t.interview.speakQuestion)}
      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all focus:outline-hidden focus:ring-2 focus:ring-brand-500 ${
        isSpeaking
          ? 'bg-brand-600 text-white shadow-xs animate-pulse'
          : 'bg-brand-50 hover:bg-brand-100 text-brand-800 border border-brand-200'
      }`}
    >
      {isSpeaking ? (
        <>
          <VolumeX className="w-4 h-4 shrink-0" aria-hidden="true" />
          <span>Stop Audio</span>
        </>
      ) : (
        <>
          <Volume2 className="w-4 h-4 shrink-0 text-brand-600" aria-hidden="true" />
          <span>{label || t.interview.speakQuestion}</span>
        </>
      )}
    </button>
  );
};

