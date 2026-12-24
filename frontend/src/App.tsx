import { useEffect } from "react";

import DisplayMenu from "./components/DisplayMenu";
import ErrorBoundary from "./components/ErrorBoundary";
import { ExplainLayer } from "./components/Explain";
import Logo from "./components/Logo";
import { store, useLive } from "./lib/live";
import { PAGES, isStoryPage } from "./lib/pages";
import { href, useRoute } from "./lib/router";
import Advanced from "./pages/Advanced";
import Demo from "./pages/Demo";
import ExperimentDetail from "./pages/ExperimentDetail";
import Experiments from "./pages/Experiments";
import Home from "./pages/Home";
import How from "./pages/How";
import Live from "./pages/Live";
import Method from "./pages/Method";
import Results from "./pages/Results";
import Testbed from "./pages/Testbed";
import Watch from "./pages/Watch";

export default function App() {
  useLive();
  const route = useRoute();
  const story = isStoryPage(route);
  const job = store.job?.status === "running" ? store.job : null;
  const watching = store.watch.phase === "learning" || store.watch.phase === "watching";

  // A hash change keeps the scroll position, which would drop a visitor into the middle of the next page.
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [route.page, route.page === "experiment" ? route.id : ""]);
  useEffect(() => {
    const label = PAGES.find((p) => p.page === route.page)?.label ?? (route.page === "demo" ? "Replay" : "Advanced");
    document.title = route.page === "home" ? "AdaptiveML Studio" : `${label} · AdaptiveML Studio`;
  }, [route.page]);

  return (
    <div className="app">
      <header className="site-head">
        <div className="site-head-in">
          <a className="brand" href={href({ page: "home" })}><Logo size={26} title="" />AdaptiveML Studio</a>
          <nav className="site-nav" aria-label="Main">
            {PAGES.map(({ page, label }) => (
              <a key={page} href={href({ page })} aria-current={route.page === page ? "page" : undefined}>{label}</a>
            ))}
          </nav>
          <div className="site-tools">
            {store.connection === "offline" && <span className="site-status bad" role="status">Server not answering</span>}
            {watching && route.page !== "watch" && <a className="site-status" href={href({ page: "watch" })}>Live detector running</a>}
            {job && <a className="site-status" href={href({ page: "testbed" })}>Test running, {job.done} of {job.total ?? "?"} done</a>}
            <a href={href({ page: "advanced" })} aria-current={story ? undefined : "page"}>Advanced</a>
            <DisplayMenu />
          </div>
        </div>
      </header>

      {!story && route.page !== "advanced" && route.page !== "experiment" && (
        <p className="site-back"><a href={href({ page: "advanced" })}>← All advanced tools</a></p>
      )}

      <main>
        <ErrorBoundary key={route.page}>
          {route.page === "home" && <Home />}
          {route.page === "watch" && <Watch />}
          {route.page === "demo" && <Demo />}
          {route.page === "results" && <Results />}
          {route.page === "how" && <How />}
          {route.page === "advanced" && <Advanced />}
          {route.page === "live" && <Live />}
          {route.page === "experiments" && <Experiments />}
          {route.page === "experiment" && <ExperimentDetail id={route.id} trial={route.trial} />}
          {route.page === "testbed" && <Testbed report={route.report} />}
          {route.page === "method" && <Method />}
        </ErrorBoundary>
      </main>

      <footer className="site-foot"><p>AdaptiveML Studio, a B.Tech final-year project. Traffic data: CIC-IDS2017, corrected version.</p></footer>
      <ExplainLayer />
    </div>
  );
}

