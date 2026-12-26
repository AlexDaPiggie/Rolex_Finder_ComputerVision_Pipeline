import { useState } from "react";
import data from "../data/howItWorks.json";
import Step from "./Step";
import { useReveal } from "./useReveal";
import { familyName, percent } from "./format";

const { likely } = data;
const photos = `~${(Math.round(data.searchPhotos / 1000) * 1000).toLocaleString("en-US")}`;

function AnswerStep() {
  const ref = useReveal();
  const [selected, setSelected] = useState(0);
  const active = likely.references[selected] ?? likely.references[0];
  const family = familyName(data.family);
  const nickname = selected === 0 && likely.nickname ? ` "${likely.nickname}"` : "";
  const headline = `Rolex ${family} ${active.reference}${nickname}`;
  const dialSummary = `${likely.dialColor[0].toUpperCase()}${likely.dialColor.slice(1)} dial`;

  return (
    <Step
      id="answer"
      title="6. The answer"
      details={[
        `Direct search compares the 768 numbers against ${photos} labelled photos (${data.searchReferences} references), inside the winning family; references are grouped by digits first, with suffix letters (LN, LV) taken from the closest top-5 photos that include them.`,
        "A second small linear layer predicts the dial colour (13 colours); nicknames (like Panda or Rainbow) are only shown when both the reference and dial colour agree.",
        "For small watches cropped by YOLO11n, \"Your photo\" shows the cropped watch; selecting any reference tab swaps the comparison photo.",
        "Below the main match, the 3 catalog variants from step 5 appear as \"Similar catalog models\". If the top variant is below 35% or leads by under 8 points, it is labelled as closest matches.",
      ]}
    >
      <p>
        The final step searches {photos} labelled photos inside {family} to pick the top
        reference numbers, reads the dial colour (and nickname when it fits), and shows your photo beside the
        closest retailer photo, with the three catalog variants from step 5 listed below as "Similar catalog models".
        Photos alone cannot prove an exact reference or that a watch is genuine.
      </p>

      <figure className="figure answer-sheet" ref={ref}>
        <div className="answer-head" style={{ "--order": 0 }}>
          <h4 className="answer-title">{headline}</h4>
          <span className="answer-confidence">
            {percent(data.confidence)} {family} confidence
          </span>
        </div>

        <div className="answer-compare">
          <div className="compare-card" style={{ "--order": 1 }}>
            <div className="answer-mount">
              <div className="answer-mount-window">
                <img
                  src="/how/photo.jpg"
                  alt="Your photo: the Daytona sample"
                  loading="lazy"
                  decoding="async"
                  width={data.photo.width}
                  height={data.photo.height}
                />
              </div>
            </div>
            <span>Your photo</span>
          </div>
          <div className="compare-card compare-match" style={{ "--order": 2 }}>
            <div className="answer-mount">
              <div className="answer-mount-window">
                <img
                  src={active.image}
                  alt={`Closest ${active.reference}: ${active.credit}`}
                  loading="lazy"
                  decoding="async"
                  width={360}
                  height={360}
                />
              </div>
            </div>
            <span aria-live="polite">
              Closest {active.reference} - {active.credit}
            </span>
          </div>
        </div>

        <dl className="answer-facts" style={{ "--order": 3 }}>
          <div>
            <dt>References</dt>
            <dd>
              <div className="ref-tabs" role="group" aria-label="Matched reference numbers">
                {likely.references.map((candidate, i) => (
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
              <span className="ref-hint">Select a reference to compare</span>
            </dd>
          </div>
          <div>
            <dt>Dial &amp; look</dt>
            <dd className="answer-dial" aria-live="polite">
              {dialSummary}
            </dd>
          </div>
        </dl>

        <div className="answer-similar" style={{ "--order": 4 }}>
          <span className="answer-label">Similar catalog models</span>
          <ol>
            {data.candidates.map((candidate) => (
              <li key={candidate.name}>
                <img
                  src={`/how/${candidate.image}`}
                  alt={`Reference photo: ${candidate.name}`}
                  loading="lazy"
                  decoding="async"
                  width={360}
                  height={360}
                />
                <div>
                  <strong>{candidate.name}</strong>
                  <span>
                    {percent(candidate.share)} - Ref. {candidate.reference}
                  </span>
                </div>
              </li>
            ))}
          </ol>
        </div>

        <figcaption style={{ "--order": 5 }}>
          <span>
            Reference photos: {[...new Set([...likely.references, ...data.candidates].map((c) => c.credit))].filter(Boolean).join(", ")}.
          </span>
        </figcaption>
      </figure>
    </Step>
  );
}

export default AnswerStep;
