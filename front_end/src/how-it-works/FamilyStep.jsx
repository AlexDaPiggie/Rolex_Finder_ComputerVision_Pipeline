import data from "../data/howItWorks.json";
import Step from "./Step";
import { useReveal } from "./useReveal";
import { familyName, percent } from "./format";

const rest = 1 - data.families.reduce((sum, family) => sum + family.share, 0);
const bars = [
  ...data.families.map((family) => ({ name: familyName(family.id), share: family.share })),
  { name: `${data.familyCount - data.families.length} others`, share: rest },
];

function FamilyStep() {
  const ref = useReveal();
  return (
    <Step
      id="family"
      title="4. Guess the family"
      details={[
        `The layer is a single linear map from ${data.embedding.length} numbers to ${data.familyCount} families, followed by softmax.`,
        "It is trained on shop photos plus a smaller set of real-world photos, which count extra.",
        "It runs on both views and the two sets of percentages are averaged.",
        "This guess is not shown to you directly. It feeds the next step.",
      ]}
    >
      <p>
        This is the one part trained for this project. A small layer reads the numbers and shares out 100% across{" "}
        {data.familyCount} Rolex families.
      </p>

      <figure className="figure families" ref={ref}>
        <ul>
          {bars.map((bar, i) => (
            <li key={bar.name} className={i === 0 ? "best" : ""} style={{ "--order": i }}>
              <span>{bar.name}</span>
              <div>
                <i style={{ "--size": bar.share }} />
              </div>
              <b>{percent(bar.share)}</b>
            </li>
          ))}
        </ul>
      </figure>
    </Step>
  );
}

export default FamilyStep;
