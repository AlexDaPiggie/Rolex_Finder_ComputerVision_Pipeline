import data from "../data/howItWorks.json";
import Step from "./Step";
import { useReveal } from "./useReveal";
import { familyName, percent } from "./format";

function AnswerStep() {
  const ref = useReveal();
  return (
    <Step
      id="answer"
      title="6. The answer"
      details={[
        "The family percentage compares the best score in each family, so it can differ from the guess in step 4.",
        "The variant percentages are shared among variants of the winning family only. They are not the chance of being right.",
        "If the top variant is below 35%, or leads the second by less than 8 points, the result is labelled as closest matches.",
        "For each variant, the reference photo most like yours is picked, and its reference number is listed first.",
      ]}
    >
      <p>
        You get the family, the three closest variants, and for each one a reference photo to check against your own
        watch. Photos alone cannot prove an exact reference number or that a watch is genuine.
      </p>

      <figure className="figure answer-sheet" ref={ref}>
        <div className="headline">
          <img src="/how/photo.jpg" alt="Your photo: the Daytona sample" />
          <p>
            <strong>{familyName(data.family)}</strong>
            {percent(data.confidence)} family confidence
          </p>
        </div>
        <ol>
          {data.candidates.map((candidate, i) => (
            <li key={candidate.name} style={{ "--order": i }}>
              <img src={`/how/${candidate.image}`} alt={`Reference photo: ${candidate.name}`} />
              <strong>{candidate.name}</strong>
              <span>
                {percent(candidate.share)} · Ref. {candidate.reference}
              </span>
            </li>
          ))}
        </ol>
        <figcaption>
          <span>Reference photos: {[...new Set(data.candidates.map((c) => c.credit))].join(", ")}.</span>
        </figcaption>
      </figure>
    </Step>
  );
}

export default AnswerStep;
