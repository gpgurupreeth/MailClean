/**
 * useVerification — custom hook that manages a verification job's full lifecycle.
 *
 * Usage:
 *   const { start, cancel, progress, results, error, reset } = useVerification();
 *
 * Lifecycle:
 *   start(inputId, config) → polls /progress every POLL_INTERVAL ms
 *                          → on "completed" fetches /results
 *                          → on "failed" / "cancelled" sets error
 */
import { useState, useRef, useCallback } from 'react';
import { startVerification, getJobProgress, getJobResults, cancelJob } from '../services/api.js';

const POLL_INTERVAL_MS = 1000; // 1 second
const MAX_POLL_FAILURES = 3;   // tolerate 3 consecutive network errors before giving up

const INITIAL_PROGRESS = {
  status: 'idle',    // idle | running | completed | failed | cancelled
  total: 0,
  processed: 0,
  counts: { valid: 0, invalid: 0, duplicate: 0, disposable: 0, unknown: 0, risky: 0 },
  jobId: null,
};

export function useVerification() {
  const [progress, setProgress] = useState(INITIAL_PROGRESS);
  const [results, setResults]   = useState([]);
  const [error, setError]       = useState(null);

  // Refs so intervals always see the latest values
  const jobIdRef    = useRef(null);
  const intervalRef = useRef(null);

  const _stopPolling = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  const _startPolling = useCallback((jobId) => {
    _stopPolling();
    let consecutiveFailures = 0;

    intervalRef.current = setInterval(async () => {
      try {
        const prog = await getJobProgress(jobId);
        consecutiveFailures = 0; // reset on success

        setProgress({
          status:    prog.status,
          total:     prog.total,
          processed: prog.processed,
          counts:    prog.counts,
          jobId,
        });

        if (prog.status === 'completed') {
          _stopPolling();
          try {
            const data = await getJobResults(jobId);
            setResults(data.results || []);
          } catch (resErr) {
            setError(resErr.message || 'Failed to fetch results');
          }
        } else if (prog.status === 'failed') {
          _stopPolling();
          setError(prog.error || 'Verification job failed');
        } else if (prog.status === 'cancelled') {
          _stopPolling();
        }
      } catch (pollErr) {
        consecutiveFailures += 1;
        if (consecutiveFailures >= MAX_POLL_FAILURES) {
          _stopPolling();
          setError('Lost connection to server after several retries. Please check the backend.');
        }
        // Otherwise silently retry on the next tick
      }
    }, POLL_INTERVAL_MS);
  }, [_stopPolling]);

  /**
   * Start a verification job.
   * @param {string} inputId
   * @param {object} config  — { emailColumn, checkDns, excludeDisposable, keepUnknown }
   */
  const start = useCallback(async (inputId, config) => {
    setError(null);
    setResults([]);
    setProgress({ ...INITIAL_PROGRESS, status: 'running' });

    try {
      const initial = await startVerification(inputId, config);
      const jobId = initial.job_id;
      jobIdRef.current = jobId;

      setProgress({
        status:    'running',
        total:     initial.total,
        processed: 0,
        counts:    initial.counts || INITIAL_PROGRESS.counts,
        jobId,
      });

      _startPolling(jobId);
    } catch (startErr) {
      setError(startErr.message || 'Failed to start verification');
      setProgress(INITIAL_PROGRESS);
    }
  }, [_startPolling]);

  /**
   * Cancel the currently running job.
   */
  const cancel = useCallback(async () => {
    _stopPolling();
    const jobId = jobIdRef.current;
    if (!jobId) return;
    try {
      await cancelJob(jobId);
    } catch {
      // Cancellation is best-effort — ignore errors
    }
    setProgress((prev) => ({ ...prev, status: 'cancelled' }));
  }, [_stopPolling]);

  /**
   * Reset all state back to idle.
   */
  const reset = useCallback(() => {
    _stopPolling();
    jobIdRef.current = null;
    setProgress(INITIAL_PROGRESS);
    setResults([]);
    setError(null);
  }, [_stopPolling]);

  return { start, cancel, progress, results, error, reset };
}
