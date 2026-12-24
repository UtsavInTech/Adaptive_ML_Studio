/** The five pages a visitor sees, in the order the project is told. One list drives the menu and the
 *  "next" link at the foot of each page, so the two can never disagree. Tools for running tests sit
 *  behind "Advanced" (pages/Advanced.tsx) and are not part of the story. */

import type { Route } from "./router";

export type StoryPage = "home" | "watch" | "demo" | "results" | "how";

export const PAGES: { page: StoryPage; label: string; next: string }[] = [
  { page: "home", label: "Home", next: "Back to the start" },
  { page: "watch", label: "Live", next: "Watch it live on this laptop" },
  { page: "demo", label: "Replay", next: "Replay a recorded attack" },
  { page: "results", label: "Results", next: "See the results" },
  { page: "how", label: "How it works", next: "See how it works" },
];

const STORY = new Set<Route["page"]>(PAGES.map((p) => p.page));

export const isStoryPage = (route: Route): boolean => STORY.has(route.page);

/** The page after this one, or Home after the last. */
export function nextPage(page: StoryPage): { page: StoryPage; next: string } {
  const index = PAGES.findIndex((p) => p.page === page);
  return PAGES[(index + 1) % PAGES.length];
}
