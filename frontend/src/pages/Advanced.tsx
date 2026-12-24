/** Advanced: the door to every tool that is not part of the story. One line each, so that nobody has
 *  to open a page to find out what it is for. */

import { useEffect, useState } from "react";

import { api, type Dataset, type ReportSummary } from "../lib/api";
import { href, type Route } from "../lib/router";

type Tool = { route: Route; name: string; text: string; note?: string };

export default function Advanced() {
  const [datasets, setDatasets] = useState<Dataset[] | null>(null);
  const [reports, setReports] = useState<ReportSummary[] | null>(null);
  useEffect(() => {
    api.datasets().then(setDatasets).catch(() => setDatasets(null));
    api.reports().then(setReports).catch(() => setReports(null));
  }, []);
  const network = datasets?.find((d) => d.streaming);
  const small = datasets?.filter((d) => !d.streaming) ?? [];
  const missingSmall = datasets != null && small.length > 0 && small.every((d) => !d.available);

  const groups: { title: string; tools: Tool[] }[] = [
    {
      title: "Look closer",
      tools: [
        { route: { page: "demo" }, name: "Replay a recorded attack", text: "A Friday afternoon of the recorded week, minute by minute: three detectors side by side, and the computing time each one spends." },
      ],
    },
    {
      title: "Run your own tests",
      tools: [
        { route: { page: "testbed" }, name: "Network testbed", text: "Choose a day of traffic, the approaches and the device size, and measure them. This is where the results come from.",
          note: network && !network.available ? "The network dataset is not on this computer." : undefined },
        { route: { page: "experiments" }, name: "Compare methods on small datasets", text: "Electricity prices and room occupancy, with a change added on purpose. Also lists every saved run.",
          note: missingSmall ? "These two datasets are not on this computer, so only the made-up data can run." : undefined },
        { route: { page: "live" }, name: "Change playground", text: "Made-up data where you change the rules yourself while it runs, and watch the detector notice." },
      ],
    },
    {
      title: "Read the details",
      tools: [
        { route: { page: "method" }, name: "Technical reference", text: "Every component, how each number is measured, the references and a full glossary." },
        ...(reports ?? []).map((r) => ({ route: { page: "testbed", report: r.name } as Route, name: r.title.replace(/^Research testbed report — /, "Report: "), text: `${r.tables} ${r.tables === 1 ? "table" : "tables"}${r.figures ? `, ${r.figures} figures` : ""}` })),
      ],
    },
  ];

  return (
    <div className="story advanced">
      <header className="opening plain-opening">
        <h1>Advanced</h1>
        <p className="lead">Tools for running tests and reading the full data. You do not need any of this to follow the project.</p>
      </header>
      {groups.map((group) => (
        <section key={group.title}>
          <h2>{group.title}</h2>
          <ul className="tools">
            {group.tools.map((tool) => (
              <li key={href(tool.route)}>
                <a href={href(tool.route)}>{tool.name}</a>
                <p>{tool.text}{tool.note && <em> {tool.note}</em>}</p>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
