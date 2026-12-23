import { useEffect } from "react";

/** Sets the browser tab title: "Sign in · SkillBridge". */
export function useDocumentTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} · SkillBridge` : "SkillBridge";
  }, [title]);
}
