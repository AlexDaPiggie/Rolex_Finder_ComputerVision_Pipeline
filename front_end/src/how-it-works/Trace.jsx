import { Fragment } from "react";
import "./Trace.css";
import data from "../data/howItWorks.json";
import { useReveal } from "./useReveal";
import { familyName, percent } from "./format";

const { busy, size } = data;
const [left, top, right, bottom] = busy.box;
const inset = [top, 1 - right, 1 - bottom, left].map((side) => `${side * 100}%`).join(" ");
const strongest = Math.max(...busy.numbers.flat().map(Math.abs));
const [best] = busy.candidates;
const ACTUAL = "Daytona Rainbow"; // the watch in the photo
const views = [
  { id: "whole", place: "whole", title: "Whole frame" },
  { id: "watch", place: "centre", title: "The watch" },
];

function Numbers({ values }) {
  return (
    <div className="trace-grid" aria-hidden="true">
      {values.map((value, i) => (
        <i key={i} className={value < 0 ? "negative" : ""} style={{ "--strength": Math.abs(value) / strongest }} />
      ))}
    </div>
  );
}

// The busy photo followed through every stage: read it, check and compare it, answer.
function Trace() {
  const read = useReveal();
  const compare = useReveal();
  const answer = useReveal();
  const { watch, other, passes } = busy.watchCheck;

  return (
    <figure className="figure trace">
      <div className="trace-read" ref={read}>
        <div className="trace-photo" style={{ "--order": 0 }}>
          <div className="trace-frame">
            <img src="/how/busy.jpg" width={busy.width} height={busy.height} alt="A man holding a rainbow-bezel Rolex Daytona up to the camera" />
            <span style={{ inset }} aria-hidden="true" />
          </div>
          <p>The photo</p>
        </div>

        {views.map((view, row) => (
          <Fragment key={view.id}>
            <div className={`trace-view ${view.place}`} style={{ "--order": 1 }}>
              <img src={`/how/busy-${view.id}.jpg`} alt={`${view.title}, squashed to a square`} />
              <p>
                <strong>{view.title}</strong>
                {size} × {size}
              </p>
            </div>
            <div className={`trace-numbers ${view.place}`} style={{ "--order": 3 }}>
              <Numbers values={busy.numbers[row]} />
              <p>768 numbers</p>
            </div>
          </Fragment>
        ))}

        <div className="trace-model" style={{ "--order": 2 }}>
          <strong>Image model</strong>
          <span>SigLIP2 B/16</span>
        </div>
      </div>

      <p className="trace-down">The whole frame answers the first question, the cropped watch the other two</p>

      <ol className="trace-compare" ref={compare}>
        <li style={{ "--order": 0 }}>
          <h4>Is it a watch?</h4>
          <dl>
            <div className="wins">
              <dt>&quot;{watch.text}&quot;</dt>
              <dd>{watch.score.toFixed(3)}</dd>
            </div>
            <div>
              <dt>&quot;{other.text}&quot;</dt>
              <dd>{other.score.toFixed(3)}</dd>
            </div>
          </dl>
          <p className="trace-verdict">{passes ? "Yes, carry on" : "No, stop here"}</p>
        </li>

        <li className="trained" style={{ "--order": 1 }}>
          <h4>Which family?</h4>
          <dl>
            {busy.families.map((family, i) => (
              <div key={family.id} className={i === 0 ? "wins" : ""}>
                <dt>{familyName(family.id)}</dt>
                <dd>{percent(family.share)}</dd>
                <span style={{ "--size": family.share }} />
              </div>
            ))}
          </dl>
          <p className="trace-verdict">First guess: {familyName(busy.families[0].id)}</p>
        </li>

        <li style={{ "--order": 2 }}>
          <h4>Which variant?</h4>
          <ul>
            {busy.candidates.map((candidate, i) => (
              <li key={candidate.name} className={i === 0 ? "wins" : ""}>
                <img src={`/how/${candidate.image}`} alt="" />
                <span>{candidate.name.replace(`${familyName(busy.family)} `, "")}</span>
                <b>{percent(candidate.share)}</b>
              </li>
            ))}
          </ul>
          <p className="trace-verdict">Closest stored photos</p>
        </li>
      </ol>

      <div className="trace-answer" ref={answer}>
        <img src="/how/busy-reference.jpg" alt={`Reference photo: ${best.name} ${busy.reference}`} />
        <div style={{ "--order": 0 }}>
          <p className="trace-name">Rolex {best.name}</p>
          <p className="trace-reference">
            Reference <b>{busy.reference}</b>
          </p>
          <p>
            {familyName(busy.family)} rises to {percent(busy.confidence)} once variants are compared. This variant: {percent(best.share)} of {familyName(busy.family)} matches.
          </p>
          {best.name !== ACTUAL && <p>The family is right, the variant is not: this watch is a {ACTUAL}.</p>}
          {busy.otherReferences.length > 0 && (
            <p>Closest of {busy.otherReferences.length + 1} references. A photo alone cannot rule out {busy.otherReferences.join(" or ")}.</p>
          )}
        </div>
      </div>

      <figcaption>
        <span>
          Stored and reference photos:{" "}
          {[...new Set([...busy.candidates.map((c) => c.credit), busy.referenceCredit])]
            .map((credit) => credit.replace("Photo: ", ""))
            .filter(Boolean)
            .join(", ")}
          .
        </span>
      </figcaption>
    </figure>
  );
}

export default Trace;
