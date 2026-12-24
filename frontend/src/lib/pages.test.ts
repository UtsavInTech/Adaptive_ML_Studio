import { describe, expect, it } from "vitest";

import { PAGES, isStoryPage, nextPage } from "./pages";
import { href, parseHash } from "./router";

describe("the four pages", () => {
  it("each route to themselves", () => {
    expect(PAGES.map((p) => p.page)).toEqual(["home", "how", "results", "watch"]);
    for (const { page } of PAGES) expect(parseHash(href({ page })).page).toBe(page);
  });

  it("lead from one to the next and back to the start", () => {
    expect(nextPage("home").page).toBe("how");
    expect(nextPage("results").page).toBe("watch");
    expect(nextPage("watch").page).toBe("home");
  });

  it("do not include the tools behind Advanced", () => {
    for (const page of ["advanced", "demo", "testbed", "experiments", "live", "method"] as const) {
      expect(isStoryPage({ page })).toBe(false);
      expect(parseHash(href({ page })).page).toBe(page);
    }
  });
});

describe("addresses", () => {
  it("still open links from the old walkthrough", () => {
    expect(parseHash("#/findings").page).toBe("results");
    expect(parseHash("").page).toBe("home");
    expect(parseHash("#/nonsense").page).toBe("home");
  });

  it("keep a run and its trial, and a report", () => {
    expect(parseHash(href({ page: "experiment", id: "a b", trial: "t/1" }))).toEqual({ page: "experiment", id: "a b", trial: "t/1" });
    expect(parseHash(href({ page: "testbed", report: "heldout" }))).toEqual({ page: "testbed", report: "heldout" });
  });
});
