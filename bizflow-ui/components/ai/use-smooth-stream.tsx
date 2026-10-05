import { useEffect, useRef, useState } from 'react';

interface UseSmoothStreamOptions {
  /** Steady-state reveal speed once the buffer has caught up. */
  minCharsPerSecond?: number;
  /** Ceiling so a large burst (e.g. after a tool call resolves) catches
   *  up quickly instead of instantly dumping a paragraph on screen. */
  maxCharsPerSecond?: number;
}

/**
 * Decouples *what's rendered* from *what's arrived*.
 *
 * SSE chunks land in bursts — a few tokens, a pause, a bigger flush.
 * Rendering `content` directly means the UI matches that burstiness
 * exactly, which reads as stuttering rather than "typing." This hook
 * keeps an internal `displayed` string that advances toward the latest
 * `content` at a steady, backlog-adaptive rate: fast enough to never
 * trail far behind, slow enough to look deliberate rather than
 * instantaneous. When streaming ends, any remaining backlog is flushed
 * immediately — the message shouldn't keep "typing" after the model
 * has already finished.
 *
 * The animation loop is started once per streaming session (not once
 * per chunk): it reads the latest target text from a ref every frame,
 * so incoming tokens never restart or stutter the loop.
 */
export function useSmoothStream(
  content: string,
  isStreaming: boolean,
  { minCharsPerSecond = 60, maxCharsPerSecond = 400 }: UseSmoothStreamOptions = {}
) {
  const [displayed, setDisplayed] = useState(content);
  const displayedRef = useRef(content);
  const targetRef = useRef(content);
  const frameRef = useRef<number | undefined>(undefined);

  useEffect(() => {
    // Always fresh for the running loop to read, without re-triggering it.
    targetRef.current = content;

    if (!isStreaming) {
      displayedRef.current = content;
    }
  }, [content, isStreaming]);

  useEffect(() => {
    if (!isStreaming) {
      return;
    }

    let lastTime = performance.now();

    const tick = (now: number) => {
      const dt = (now - lastTime) / 1000;
      lastTime = now;

      const current = displayedRef.current;
      const target = targetRef.current;
      const backlog = target.length - current.length;

      if (backlog > 0) {
        // Rate scales with backlog: small, steady gaps stay slow and
        // even; a large gap catches up quickly instead of trailing the
        // model by seconds.
        const rate = Math.min(
          maxCharsPerSecond,
          Math.max(minCharsPerSecond, backlog * 8)
        );
        const charsToAdd = Math.max(1, Math.round(rate * dt));
        const next = target.slice(0, current.length + charsToAdd);
        displayedRef.current = next;
        setDisplayed(next);
      } else if (current.length > target.length) {
        // Target shrank (a correction/retry) — snap back rather than
        // animate backwards, which reads as a glitch, not a typo fix.
        displayedRef.current = target;
        setDisplayed(target);
      }

      frameRef.current = requestAnimationFrame(tick);
    };

    frameRef.current = requestAnimationFrame(tick);
    return () => {
      if (frameRef.current) cancelAnimationFrame(frameRef.current);
    };
    // Intentionally only depends on isStreaming — the loop reads
    // targetRef.current fresh every frame, so per-token updates to
    // `content` must not reset it.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isStreaming]);

  if (!isStreaming) {
    return content;
  }

  return content.startsWith(displayed) ? displayed : content;
}
