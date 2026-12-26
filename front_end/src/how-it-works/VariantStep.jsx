import data from "../data/howItWorks.json";
import Step from "./Step";
import { useReveal } from "./useReveal";
import { percent } from "./format";

const rows = data.variantRows;
const widest = Math.max(...rows.map((row) => row.looks));
const ACTUAL = "Daytona Panda"; // the watch in the sample photo
const place = ["1st", "2nd", "3rd"][rows.findIndex((row) => row.name === ACTUAL)];
const credits = [...new Set(rows.map((row) => row.credit).filter(Boolean))].join(", ");

function VariantStep() {
  const ref = useReveal();
  return (
    <Step
      id="variant"
      title="5. Find the closest variant"
      details={[
        `${data.variantCount} variants each have stored numbers: the average of several shop photos, or of all their gallery photos when there are no shop photos.`,
        "A quarter of the likeness comes from the 3 closest single photos of that variant, which helps variants with few photos.",
        "Score = 50 × likeness + 6 × ln(family guess).",
        "The family of the top variant becomes the family you see, so the headline and the list cannot disagree.",
        "A few very rare variants differ from common ones only in tiny dial print. They are listed but never put first.",
      ]}
    >
      <p>
        Your numbers are compared with stored numbers for {data.variantCount} variants. Looking alike earns points,
        and belonging to an unlikely family takes points away.
      </p>

      <figure className="figure variants" ref={ref}>
        <ol>
          {rows.map((row, i) => (
            <li key={row.name} style={{ "--order": i }} className={i === 0 ? "best" : ""}>
              <img src={`/how/${row.image}`} alt="" />
              <p>
                <strong>{row.name}</strong>
                likeness {row.similarity.toFixed(3)}, family guess {percent(row.familyGuess)}
              </p>
              <div className="likeness-track">
                <i className="lost" style={{ "--size": row.looks / widest }} />
                <i className="kept" style={{ "--size": row.score / widest }} />
              </div>
              <b>{row.score.toFixed(1)}</b>
            </li>
          ))}
        </ol>
        <figcaption>
          <span>Full bar: points for looking alike. Solid part: what is left after the family penalty.</span>
          <span>Photos: {credits}.</span>
        </figcaption>
      </figure>

      <p>
        The last row is the closest lookalike from another family. On looks alone it is not far behind, but the
        family guess pushes it well out of the running.
        {rows[0].name !== ACTUAL && place && ` The sample is really a ${ACTUAL}, ${place} here by a small margin: near-identical variants are the hardest part.`}
      </p>
    </Step>
  );
}

export default VariantStep;
