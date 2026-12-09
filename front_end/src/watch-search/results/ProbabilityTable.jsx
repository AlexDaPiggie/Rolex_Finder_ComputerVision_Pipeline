import { useState } from "react";
import "./ProbabilityTable.css";

// Families below this are noise, so they stay behind "See all scores".
const MIN_SHOWN = 0.01;

function ProbabilityTable({ probabilities }) {
  const [showAll, setShowAll] = useState(false);
  const likely = probabilities.filter((item) => item.raw >= MIN_SHOWN);
  const rows = showAll ? probabilities : likely;

  return (
    <section className="probability-table">
      {likely.length > 0 ? <h2>Also possible</h2> : <p>No other family reached 1%.</p>}

      {rows.length > 0 && (
        <ul id="family-scores">
          {rows.map((item) => (
            <li key={item.key}>
              <span>{item.name}</span>
              <span className="score-track" aria-hidden="true">
                <span style={{ width: `${item.raw * 100}%` }} />
              </span>
              <span className="score-value">{item.value}</span>
            </li>
          ))}
        </ul>
      )}

      {likely.length < probabilities.length && (
        <button
          type="button"
          className="show-all"
          aria-expanded={showAll}
          aria-controls="family-scores"
          onClick={() => setShowAll((v) => !v)}
        >
          {showAll ? "Hide low scores" : "See all scores"}
        </button>
      )}
    </section>
  );
}

export default ProbabilityTable;
