/** The four pages a visitor sees, in the order the project is told: the problem, the method, the results,
 *  and a short demonstration at the end. One list drives the menu and the "next" link at the foot of each
 *  page, so the two can never disagree. Tools for running tests sit
 *  behind "Advanced" (pages/Advanced.tsx) and are not part of the story. */

import type { Route } from "./router";

export type StoryPage = "home" | "watch" | "results" | "how";

export const PAGES: { page: StoryPage; label: string; next: string }[] = [
  { page: "home", label: "Home", next: "Back to the start" },
  { page: "how", label: "How it works", next: "See how it works" },
  { page: "results", label: "Results", next: "See the results" },
  { page: "watch", label: "Live demo", next: "See it live on this laptop" },
];

const STORY = new Set<Route["page"]>(PAGES.map((p) => p.page));

export const isStoryPage = (route: Route): boolean => STORY.has(route.page);

/** The page after this one, or Home after the last. */
export function nextPage(page: StoryPage): { page: StoryPage; next: string } {
  const index = PAGES.findIndex((p) => p.page === page);
  return PAGES[(index + 1) % PAGES.length];
}
