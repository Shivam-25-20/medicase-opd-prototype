import React from 'react';
import { Mic, MicOff, AlertCircle } from 'lucide-react';
import { useSpeechRecognition } from '../../hooks/useSpeechRecognition';
import { useLanguage } from '../../hooks/useLanguage';

interface VoiceInputButtonProps {
  onTranscriptCaptured: (text: string) => void;
}

export const VoiceInputButton: React.FC<VoiceInputButtonProps> = ({
  onTranscriptCaptured,
}) => {
  const { language, t } = useLanguage();
  const { isSupported, isListening, interimTranscript, error, startListening, stopListening } =
    useSpeechRecognition(language, onTranscriptCaptured);

  if (!isSupported) {
    return (
      <span className="text-2xs text-slate-400 italic">
        (Voice input not supported in this browser; please type your response)
      </span>
    );
  }

  return (
    <div className="flex flex-col items-end gap-1.5">
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={() => (isListening ? stopListening() : startListening())}
          className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs font-semibold shadow-xs transition-all ${
            isListening
              ? 'bg-emergency-600 text-white animate-pulse ring-2 ring-emergency-400'
              : 'bg-brand-50 hover:bg-brand-100 text-brand-800 border border-brand-200'
          }`}
        >
          {isListening ? (
            <>
              <MicOff className="w-3.5 h-3.5 text-white" />
              <span>{t.interview.recording}</span>
            </>
          ) : (
            <>
              <Mic className="w-3.5 h-3.5 text-brand-600" />
              <span>{t.interview.voiceInput}</span>
            </>
          )}
        </button>

        {isListening && (
          <span className="text-2xs font-medium text-emergency-600">
            ({language === 'hi' ? 'hi-IN' : 'en-IN'})
          </span>
        )}
      </div>

      {isListening && interimTranscript && (
        <div className="text-2xs text-brand-800 bg-brand-50 border border-brand-200 px-2.5 py-1 rounded-lg max-w-xs truncate">
          <span className="font-semibold mr-1">{t.interview.hearing}</span>
          <span className="italic">{interimTranscript}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-1.5 text-xs text-amber-700 bg-amber-50 p-2 rounded border border-amber-200">
          <AlertCircle className="w-3.5 h-3.5 shrink-0 text-amber-600" />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
};
