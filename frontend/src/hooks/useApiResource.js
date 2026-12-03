import { useCallback, useState } from "react";
import { extractApiError } from "../services/api";
export function useApiResource(fetcher) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const execute = useCallback(async (...args) => {
    setLoading(true); setError("");
    try { const res = await fetcher(...args); setData(res.data); return res.data; }
    catch (e) { setError(extractApiError(e)); throw e; }
    finally { setLoading(false); }
  }, [fetcher]);
  return { data, loading, error, execute };
}
