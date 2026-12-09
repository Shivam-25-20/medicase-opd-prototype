import { useState, useEffect, useRef, useCallback } from 'react';
import { Language } from '../i18n/translations';

interface UseSpeechRecognitionReturn {
  isSupported: boolean;
  isListening: boolean;
  interimTranscript: string;
  error: string | null;
  startListening: () => void;
  stopListening: () => void;
}

// Track active speech recognizer globally so only one question captures microphone at a time
let activeStopFn: (() => void) | null = null;

export const useSpeechRecognition = (
  language: Language = 'en',
  onFinalTranscript?: (finalText: string) => void
): UseSpeechRecognitionReturn => {
  const [isListening, setIsListening] = useState(false);
  const [interimTranscript, setInterimTranscript] = useState('');
  const [error, setError] = useState<string | null>(null);

  const recognitionRef = useRef<any>(null);
  const stopSelfRef = useRef<(() => void) | null>(null);
  const onFinalTranscriptRef = useRef(onFinalTranscript);
  const committedIndicesRef = useRef<Set<number>>(new Set());

  // Always point to latest callback without recreating SpeechRecognition instance or triggering effects
  useEffect(() => {
    onFinalTranscriptRef.current = onFinalTranscript;
  }, [onFinalTranscript]);

  const isSupported =
    typeof window !== 'undefined' &&
    ('SpeechRecognition' in window || 'webkitSpeechRecognition' in window);

  useEffect(() => {
    if (!isSupported) return;

    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    const recognition = new SpeechRecognition();

    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.lang = language === 'hi' ? 'hi-IN' : 'en-IN';

    recognition.onstart = () => {
      committedIndicesRef.current.clear();
      setInterimTranscript('');
      setIsListening(true);
      setError(null);
    };

    recognition.onresult = (event: any) => {
      let finalDelta = '';
      let interimChunk = '';

      const startIdx = typeof event.resultIndex === 'number' ? event.resultIndex : 0;
      for (let i = startIdx; i < event.results.length; i++) {
        const res = event.results[i];
        const piece = res?.[0]?.transcript || '';
        if (res.isFinal) {
          if (!committedIndicesRef.current.has(i)) {
            committedIndicesRef.current.add(i);
            finalDelta += piece + ' ';
          }
        } else {
          interimChunk += piece;
        }
      }

      setInterimTranscript(interimChunk.trim());

      const cleanedFinal = finalDelta.trim();
      if (cleanedFinal) {
        setInterimTranscript('');
        onFinalTranscriptRef.current?.(cleanedFinal);
      }
    };

    recognition.onerror = (event: any) => {
      if (event.error !== 'aborted') {
        console.warn('Speech recognition error:', event.error);
        setError(`Microphone error: ${event.error}. You can type your response manually.`);
      }
      setInterimTranscript('');
      setIsListening(false);
    };

    recognition.onend = () => {
      setInterimTranscript('');
      setIsListening(false);
      if (activeStopFn === stopSelfRef.current) {
        activeStopFn = null;
      }
    };

    const stopSelf = () => {
      try {
        recognition.abort();
      } catch {
        // ignore abort error
      }
      setInterimTranscript('');
      setIsListening(false);
    };

    stopSelfRef.current = stopSelf;
    recognitionRef.current = recognition;

    return () => {
      if (activeStopFn === stopSelfRef.current) {
        activeStopFn = null;
      }
      stopSelf();
    };
  }, [language, isSupported]);

  const stopListening = useCallback(() => {
    if (!recognitionRef.current) return;
    try {
      recognitionRef.current.stop();
    } catch {
      // ignore stop error
    }
    setInterimTranscript('');
    setIsListening(false);
    if (activeStopFn === stopSelfRef.current) {
      activeStopFn = null;
    }
  }, []);

  const startListening = useCallback(() => {
    if (!recognitionRef.current) return;
    if (activeStopFn && activeStopFn !== stopSelfRef.current) {
      activeStopFn();
    }
    committedIndicesRef.current.clear();
    setInterimTranscript('');
    setError(null);

    try {
      // Cancel TTS playback so microphone does not hear spoken question
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
      activeStopFn = stopSelfRef.current;
      recognitionRef.current.start();
    } catch (e: any) {
      console.warn('Could not start recognition:', e);
      setIsListening(false);
      activeStopFn = null;
    }
  }, [stopListening]);

  return {
    isSupported,
    isListening,
    interimTranscript,
    error,
    startListening,
    stopListening,
  };
};
