/** Hash routing — no router dependency.
 *
 *  Five pages tell the story (lib/pages.ts). The rest are tools, reached through "Advanced". Home is
 *  the default: someone opening the app for the first time should meet the project, not a form. */

import { useSyncExternalStore } from "react";

export type Route =
  | { page: "home" }
  | { page: "watch" }
  | { page: "demo" }
  | { page: "results" }
  | { page: "how" }
  | { page: "advanced" }
  | { page: "live" }
  | { page: "experiments" }
  | { page: "experiment"; id: string; trial?: string }
  | { page: "testbed"; report?: string }
  | { page: "method" };

export function parseHash(hash: string): Route {
  const [path, query] = hash.replace(/^#\/?/, "").split("?");
  const parts = path.split("/").filter(Boolean);
  if (parts[0] === "experiments" && parts[1]) {
    const trial = new URLSearchParams(query ?? "").get("trial") ?? undefined;
    return { page: "experiment", id: decodeURIComponent(parts[1]), trial };
  }
  if (parts[0] === "experiments") return { page: "experiments" };
  if (parts[0] === "testbed") return parts[1] === "reports" && parts[2] ? { page: "testbed", report: decodeURIComponent(parts[2]) } : { page: "testbed" };
  if (parts[0] === "findings") return { page: "results" }; // the page's name until December 2026
  const page = parts[0];
  if (page === "watch" || page === "demo" || page === "results" || page === "how" || page === "advanced" || page === "method" || page === "live") return { page };
  return { page: "home" };
}

export function href(route: Route): string {
  switch (route.page) {
    case "experiment":
      return `#/experiments/${encodeURIComponent(route.id)}${route.trial ? `?trial=${encodeURIComponent(route.trial)}` : ""}`;
    case "testbed":
      return route.report ? `#/testbed/reports/${encodeURIComponent(route.report)}` : "#/testbed";
    default:
      return `#/${route.page}`;
  }
}

export const navigate = (route: Route) => {
  window.location.hash = href(route);
};

const subscribe = (listener: () => void) => {
  window.addEventListener("hashchange", listener);
  return () => window.removeEventListener("hashchange", listener);
};

export function useRoute(): Route {
  const hash = useSyncExternalStore(subscribe, () => window.location.hash, () => "#/home");
  return parseHash(hash);
}
