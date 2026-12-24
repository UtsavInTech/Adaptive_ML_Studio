/** What each approach is called, everywhere in the app. The first four are the story: three ways to
 *  live with drift, plus the rules our review paper proposed. The names say what the approach does, so
 *  nobody has to remember a label. */

export const APPROACHES = {
  static: { name: "Learn once", said: "Trained on earlier traffic, then never updated" },
  incremental: { name: "Learn from everything", said: "Full effort on every connection" },
  joint: { name: "Rules from our review paper", said: "Full effort, plus five rules for reacting to drift" },
  effort: { name: "Ours", said: "Full effort only when something changes" },
} as const;

export type Approach = keyof typeof APPROACHES;

export const METHOD_LABELS: Record<string, string> = {
  static: APPROACHES.static.name,
  incremental: APPROACHES.incremental.name,
  joint: APPROACHES.joint.name,
  effort: "Ours: learn when it matters",
  adaptive: "Our first adaptive version",
  no_change: "Copy the last answer",
  arf: "Adaptive Random Forest [20]",
  srp: "Streaming Random Patches",
  lev_bag: "Leveraging bagging",
  periodic: "Retrain on a schedule",
};

export const methodLabel = (method: string): string => METHOD_LABELS[method] ?? method;
