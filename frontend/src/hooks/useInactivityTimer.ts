import { useCallback, useEffect, useRef, useState } from "react";

interface UseInactivityTimerOptions {
  enabled: boolean;
  timeoutSeconds: number;
  warningSeconds: number;
  onTimeout: () => void;
}

export function useInactivityTimer({
  enabled,
  timeoutSeconds,
  warningSeconds,
  onTimeout,
}: UseInactivityTimerOptions) {
  const [showWarning, setShowWarning] = useState(false);
  const [secondsRemaining, setSecondsRemaining] = useState(warningSeconds);
  const lastActivityRef = useRef<number>(Date.now());
  const onTimeoutRef = useRef(onTimeout);

  useEffect(() => {
    onTimeoutRef.current = onTimeout;
  }, [onTimeout]);

  const resetActivity = useCallback(() => {
    lastActivityRef.current = Date.now();
    setShowWarning(false);
    setSecondsRemaining(warningSeconds);
  }, [warningSeconds]);

  useEffect(() => {
    if (!enabled) {
      setShowWarning(false);
      setSecondsRemaining(warningSeconds);
      return;
    }

    lastActivityRef.current = Date.now();
    const warnAtMs = Math.max(1000, (timeoutSeconds - warningSeconds) * 1000);
    const timeoutAtMs = Math.max(2000, timeoutSeconds * 1000);

    const handleActivity = () => {
      // Once the warning modal appears, require explicit "Continue Session" button click.
      if (Date.now() - lastActivityRef.current < warnAtMs) {
        lastActivityRef.current = Date.now();
      }
    };

    const events = ["pointerdown", "keydown", "touchstart"] as const;
    events.forEach((evt) => window.addEventListener(evt, handleActivity, { passive: true }));

    const interval = window.setInterval(() => {
      const elapsed = Date.now() - lastActivityRef.current;
      if (elapsed >= timeoutAtMs) {
        setShowWarning(false);
        onTimeoutRef.current();
      } else if (elapsed >= warnAtMs) {
        setShowWarning(true);
        const rem = Math.max(1, Math.ceil((timeoutAtMs - elapsed) / 1000));
        setSecondsRemaining(rem);
      } else {
        setShowWarning(false);
      }
    }, 500);

    return () => {
      events.forEach((evt) => window.removeEventListener(evt, handleActivity));
      window.clearInterval(interval);
    };
  }, [enabled, timeoutSeconds, warningSeconds]);

  return {
    showWarning,
    secondsRemaining,
    resetActivity,
  };
}
