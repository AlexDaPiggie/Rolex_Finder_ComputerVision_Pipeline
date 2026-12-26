import { useState } from "react";
import data from "../data/howItWorks.json";
import Step from "./Step";
import { useReveal } from "./useReveal";
import { familyName, percent } from "./format";

function AnswerStep() {
  const ref = useReveal();
  const [selected, setSelected] = useState(0);
  const active = data.candidates[selected] ?? data.candidates[0];
  const headline = `Rolex ${familyName(data.family)} ${active.reference}`;

  return (
    <Step
      id="answer"
      title="6. The answer"
      details={[
        "Direct search compares the 768 numbers against ~58,000 labelled retailer photos (873 references) inside the winning family; references are grouped by digits first, with suffix letters (LN, LV) taken from the closest top-5 photos that include them.",
        "A second small linear layer predicts the dial colour (13 colours); nicknames (like Panda or Rainbow) are only shown when both the reference and dial colour agree.",
        "For small watches cropped by YOLO11n, “Your photo” shows the cropped watch; clicking any reference chip swaps the comparison photo.",
        "Below the main match, the 3 catalog variants from step 5 appear as “Similar catalog models”. If the top variant is below 35% or leads by under 8 points, it is labelled as closest matches.",
      ]}
    >
      <p>
        The final step searches ~58,000 labelled retailer photos inside {familyName(data.family)} to pick the top
        reference numbers, reads the dial colour (and nickname when it fits), and shows your photo beside the
        closest retailer photo, with the three catalog variants from step 5 listed below as “Similar catalog models”.
        Photos alone cannot prove an exact reference or that a watch is genuine.
      </p>

      <figure className="figure answer-sheet" ref={ref}>
        <div className="answer-head" style={{ "--order": 0 }}>
          <strong>{headline}</strong>
          <span>{percent(data.confidence)} family confidence</span>
        </div>

        <div className="answer-compare">
          <div className="compare-card" style={{ "--order": 1 }}>
            <img src="/how/photo.jpg" alt="Your photo: the Daytona sample" />
            <span>Your photo</span>
          </div>
          <div className="compare-card" style={{ "--order": 2 }}>
            <img src={`/how/${active.image}`} alt={`Closest ${active.reference}: ${active.credit}`} />
            <span>
              Closest {active.reference} · {active.credit}
            </span>
          </div>
        </div>

        <div className="answer-refs" role="group" aria-label="Matched reference numbers" style={{ "--order": 3 }}>
          <span className="answer-label">References</span>
          <div className="ref-chips">
            {data.candidates.map((candidate, i) => (
              <button
                key={candidate.reference}
                type="button"
                aria-pressed={i === selected}
                onClick={() => setSelected(i)}
              >
                {candidate.reference}
              </button>
            ))}
          </div>
        </div>

        <div className="answer-similar">
          <span className="answer-label">Similar catalog models</span>
          <ol>
            {data.candidates.map((candidate, i) => (
              <li key={candidate.name} style={{ "--order": i + 4 }}>
                <img src={`/how/${candidate.image}`} alt={`Reference photo: ${candidate.name}`} />
                <div>
                  <strong>{candidate.name}</strong>
                  <span>
                    {percent(candidate.share)} · Ref. {candidate.reference}
                  </span>
                </div>
              </li>
            ))}
          </ol>
        </div>

        <figcaption>
          <span>
            Reference photos: {[...new Set(data.candidates.map((c) => c.credit))].join(", ")}. Click a reference above
            to compare.
          </span>
        </figcaption>
      </figure>
    </Step>
  );
}

export default AnswerStep;
