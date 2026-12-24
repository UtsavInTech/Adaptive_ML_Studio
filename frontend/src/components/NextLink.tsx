/** The way on, at the foot of each of the five pages. */

import { nextPage, type StoryPage } from "../lib/pages";
import { href } from "../lib/router";

export default function NextLink({ from }: { from: StoryPage }) {
  const { page, next } = nextPage(from);
  return (
    <nav className="next-link" aria-label="Next page">
      <a href={href({ page })}>{next} <span aria-hidden="true">→</span></a>
    </nav>
  );
}
