/** How the app looks: light or dark, and larger text for a projector. One small menu, because these
 *  are set once and then forgotten. */

import { useEffect, useRef } from "react";

import { setPresentation, usePresentation } from "../lib/present";
import { setTheme, useTheme } from "../lib/theme";

const THEMES = [["system", "Same as computer"], ["light", "Light"], ["dark", "Dark"]] as const;

export default function DisplayMenu() {
  const { choice } = useTheme();
  const large = usePresentation();
  const menu = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    const close = (event: Event) => {
      const element = menu.current;
      if (!element?.open) return;
      if (event instanceof KeyboardEvent ? event.key === "Escape" : !element.contains(event.target as Node)) {
        element.open = false;
        if (event instanceof KeyboardEvent) element.querySelector("summary")?.focus();
      }
    };
    document.addEventListener("pointerdown", close);
    document.addEventListener("keydown", close);
    return () => { document.removeEventListener("pointerdown", close); document.removeEventListener("keydown", close); };
  }, []);
  return (
    <details className="display-menu" ref={menu}>
      <summary>Display</summary>
      <div className="display-panel">
        <fieldset>
          <legend>Colours</legend>
          {THEMES.map(([value, label]) => (
            <label key={value}><input type="radio" name="theme" checked={choice === value} onChange={() => setTheme(value)} />{label}</label>
          ))}
        </fieldset>
        <fieldset>
          <legend>Text</legend>
          <label><input type="checkbox" checked={large} onChange={(event) => setPresentation(event.target.checked)} />Larger, for a projector</label>
        </fieldset>
      </div>
    </details>
  );
}
