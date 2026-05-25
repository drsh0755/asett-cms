import { useEffect, useState } from "react";
import { api } from "../api.js";

// Module-level cache of /lookups response. Shared across all hook instances
// for the lifetime of the page. Cleared on page refresh (which is fine —
// lookups don't change during a session).
//
// We also memoize the in-flight promise so multiple components mounting
// simultaneously (e.g. step 2 and step 3 if the user spams Next fast)
// don't fire duplicate requests.

let cachedLookups = null;
let inFlight = null;

export function useLookups() {
  const [data, setData] = useState(cachedLookups);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(!cachedLookups);

  useEffect(() => {
    if (cachedLookups) {
      setData(cachedLookups);
      setLoading(false);
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        if (!inFlight) {
          inFlight = api.lookups();
        }
        const result = await inFlight;
        cachedLookups = result;
        if (!cancelled) {
          setData(result);
          setLoading(false);
        }
      } catch (err) {
        inFlight = null; // allow retry
        if (!cancelled) {
          setError(err);
          setLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const retry = () => {
    cachedLookups = null;
    inFlight = null;
    setData(null);
    setError(null);
    setLoading(true);
    // Re-run effect by forcing a state change. Cheapest way: replicate
    // the fetch inline.
    (async () => {
      try {
        inFlight = api.lookups();
        const result = await inFlight;
        cachedLookups = result;
        setData(result);
        setLoading(false);
      } catch (err) {
        inFlight = null;
        setError(err);
        setLoading(false);
      }
    })();
  };

  return { data, loading, error, retry };
}
