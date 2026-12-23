/** The project in one table: how many attacks each approach caught, and whether its computing time
 *  fits the device. The part of a bar beyond the limit is red, as mistakes are everywhere else. */

import { APPROACHES, type Approach } from "../lib/names";
import { limitWords, percent, whole, type Comparison } from "../lib/results";

export default function ComparisonTable({ data, order, detail = false }: { data: Comparison; order: Approach[]; detail?: boolean }) {
  const shown = order.filter((a) => data.sides[a]);
  const scale = Math.max(data.limitUs, ...shown.map((a) => data.sides[a]!.us ?? 0)) * 1.03;
  const at = (us: number) => `${(us / scale) * 100}%`;
  return (
    <div className="scroll">
      <table className={`compare${detail ? " detail" : ""}`}>
        <thead>
          <tr>
            <th scope="col"><span className="sr-only">Approach</span></th>
            <th scope="col">Attacks caught</th>
            {detail && <th scope="col" className="number">False alarms</th>}
            {detail && <th scope="col" className="number">Mistakes a day</th>}
            <th scope="col">Computing time per connection <small>Dashed line: the most the device can spend, {Math.round(data.limitUs)} µs</small></th>
          </tr>
        </thead>
        <tbody>
          {shown.map((approach) => {
            const side = data.sides[approach]!;
            const over = side.us != null ? Math.max(0, side.us - data.limitUs) : 0;
            return (
              <tr key={approach} className={approach}>
                <th scope="row"><strong>{APPROACHES[approach].name}</strong><span>{APPROACHES[approach].said}</span></th>
                <td data-label="Attacks caught">
                  <div className="meter-cell">
                    <span className="bar"><i className="fill" style={{ width: `${side.caught * 100}%` }} /></span>
                    <b>{percent(side.caught)}</b>
                  </div>
                </td>
                {detail && <td className="number" data-label="False alarms">{percent(side.falseAlarms, 2)}</td>}
                {detail && <td className="number" data-label="Mistakes a day">{whole(side.mistakes)}</td>}
                <td data-label="Computing time per connection">
                  {side.us == null ? <p className="no-bar">{data.limitUs >= 100 ? "Does no learning, so it fits the limit" : "Not timed for this device size"}</p> : (
                    <div className="meter-cell">
                      <span className="bar time">
                        <i className="fill" style={{ width: at(side.us - over) }} />
                        {over > 0 && <i className="over" style={{ left: at(data.limitUs), width: at(over) }} />}
                        <i className="limit-line" style={{ left: at(data.limitUs) }} />
                      </span>
                      <b>{Math.round(side.us)} µs <small className={over > data.limitUs * 0.05 ? "bad" : ""}>{limitWords(side.us, data.limitUs)}</small></b>
                    </div>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
