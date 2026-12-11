"use client";

import { createContext, ReactNode, useCallback, useContext, useState } from "react";

type Kind = "ok" | "err";
type Item = { id: number; text: string; kind: Kind };

const ToastContext = createContext<(text: string, kind?: Kind) => void>(() => {});

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Item[]>([]);

  const push = useCallback((text: string, kind: Kind = "ok") => {
    const id = Date.now() + Math.random();
    setItems((prev) => [...prev, { id, text, kind }]);
    setTimeout(() => setItems((prev) => prev.filter((i) => i.id !== id)), 3500);
  }, []);

  return (
    <ToastContext.Provider value={push}>
      {children}
      <div className="fixed bottom-4 right-4 z-50 space-y-2" role="status" aria-live="polite">
        {items.map((i) => (
          <div
            key={i.id}
            className={`rounded-xl border px-4 py-3 text-sm shadow-soft ${
              i.kind === "ok" ? "border-teal-300/40 bg-navy-800 text-teal-100" : "border-red-400/40 bg-navy-800 text-red-200"
            }`}
          >
            {i.text}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export const useToast = () => useContext(ToastContext);
