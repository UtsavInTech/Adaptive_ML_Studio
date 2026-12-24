/** A share as a bar with its number, in the colour of whoever it belongs to. */

import { percent } from "../lib/results";

export default function Meter({ share, who = "all", digits = 0 }: { share: number | null; who?: "static" | "effort" | "all"; digits?: number }) {
  return <div className={`meter-cell ${who}`}><span className="bar"><i className="fill" style={{ width: `${(share ?? 0) * 100}%` }} /></span><b>{percent(share, digits)}</b></div>;
}
