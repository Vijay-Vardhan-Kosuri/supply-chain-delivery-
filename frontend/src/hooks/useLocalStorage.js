import { useState } from "react";
export function useLocalStorage(key, initialValue) {
  const [val, setVal] = useState(() => {
    try { const raw = localStorage.getItem(key); return raw ? JSON.parse(raw) : initialValue; }
    catch { return initialValue; }
  });
  const save = (next) => { setVal(next); try { localStorage.setItem(key, JSON.stringify(next)); } catch {} };
  return [val, save];
}
