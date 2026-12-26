import { useState } from "react";
import "./PredictionPanel.css";
import "../status/States.css";

import Header from "./Header";
import LikelyWatch from "./LikelyWatch";
import VariantList from "./VariantList";
import ProbabilityTable from "./ProbabilityTable";
import { displayName, formatPct, confidenceLevel, closeCall, watchFullName } from "../../utils/format";

function PredictionPanel({ prediction, image }) {
  const likely = prediction.likely?.references?.length ? prediction.likely : null;
  const scanKey = likely?.references?.[0]?.ref ?? image ?? "";
  const [picked, setPicked] = useState({ key: scanKey, ref: null });
  const activeRef = picked.key === scanKey ? picked.ref : null;

  const matches = (prediction.variant_candidates ?? []).map((candidate) => ({
    id: candidate.id,
    model: candidate.display_name,
    references: candidate.reference_examples ?? [],
    photo: candidate.photo,
    refPhotos: candidate.references,
  }));

  const probabilities = Object.entries(prediction.probabilities ?? {})
    .sort((a, b) => b[1] - a[1])
    .map(([key, value]) => ({ key, name: displayName(key), value: formatPct(value), raw: value }));

  // Saved results and the older engine have no exact guess; they keep the variant comparison.
  const familyName = displayName(likely?.family ?? prediction.predicted_class);
  const modelName = likely?.nickname ? `${familyName} "${likely.nickname}"` : familyName;
  const level = confidenceLevel(prediction.confidence);
  const close = closeCall(probabilities);
  const others = probabilities.filter((item) => item.key !== prediction.predicted_class);

  let current = null;
  let model = null;
  let look = null;
  let fullName = null;

  if (likely) {
    const [first] = likely.references;
    current = likely.references.find(({ ref }) => ref === activeRef) ?? first;
    model = `Rolex ${displayName(current.family)}`;
    // The nickname belongs to the first reference only.
    look = (current === first && likely.nickname) || (likely.dial_color && `${displayName(likely.dial_color)} Dial`);
    fullName = watchFullName({ model, reference: current.ref, look });
  }

  return (
    <div className="prediction-wrapper">
      <Header title={fullName ?? modelName} copyText={fullName} />

      {(level === "low" || close) && (
        <div className="prediction-notes">
          {level === "low" && (
            <p className="plain-note" role="status">
              Low confidence - closest matches shown. Try a sharper, front-facing photo.
            </p>
          )}

          {close && (
            <p className="plain-note" role="status">
              Close call: {close}
            </p>
          )}
        </div>
      )}

      {likely && (
        <LikelyWatch
          key={scanKey}
          likely={likely}
          current={current}
          model={model}
          look={look}
          fullName={fullName}
          onPickRef={(ref) => setPicked({ key: scanKey, ref })}
          image={image}
          crop={prediction.watch_crop}
        />
      )}

      {matches.length > 0 && (likely
        ? <VariantList matches={matches} title="Similar catalog models" />
        : <VariantList matches={matches} note={prediction.variant_note} image={image} />)}

      {others.length > 0 && <ProbabilityTable probabilities={others} />}

      <p className="disclaimer">
        Unofficial tool, not affiliated with Rolex. It estimates the model from a photo and does not
        authenticate watches. Confirm with an authorised dealer before buying.
      </p>
    </div>
  );
}

export default PredictionPanel;
