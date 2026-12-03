import { useEffect } from "react";
export function useDocumentTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} | LogiSense Intelligence` : "LogiSense Intelligence";
  }, [title]);
}
