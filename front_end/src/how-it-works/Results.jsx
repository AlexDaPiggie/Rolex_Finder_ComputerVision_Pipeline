import data from "../data/howItWorks.json";
import { useReveal } from "./useReveal";
import { familyName } from "./format";
import Trace from "./Trace";

const { tests } = data;
const family = tests.family.real;
const variant = tests.variant;
const watch = tests.watch_check;
const families = Object.entries(tests.per_family)
  .filter(([, score]) => score.photos >= 10)
  .sort(([, a], [, b]) => b.top1 / b.photos - a.top1 / a.photos);

const rows = [
  { label: "Right family, first guess", right: family.top1, of: family.photos },
  { label: "Right family in the top 3", right: family.top3, of: family.photos },
  { label: "Right variant, first guess", right: variant.top1, of: variant.photos },
  { label: "Right variant in the top 3", right: variant.top3, of: variant.photos },
  { label: "Photos without a watch turned away", right: watch.rejected, of: watch.non_watches },
];

function Results() {
  const scoresRef = useReveal();
  const familiesRef = useReveal();
  return (
    <section className="step results" id="results">
      <h3>How well it works</h3>
      <p>
        A clean product shot is the easy case. Here the watch is held up to the camera, with a face, a hand and a
        large clock behind it. This is that photo going through the whole pipeline. Nothing finds or cuts out the
        watch first: the model reads the whole frame and the middle of it.
      </p>

      <Trace />

      <p>
        One photo proves little, so the system is scored on real photos it did not learn from. Family answers are
        measured on {family.photos} of them, variants on only {variant.photos}, so read the variant numbers as rough.
      </p>

      <figure className="figure scores" ref={scoresRef}>
        <ul>
          {rows.map((row) => (
            <li key={row.label}>
              <span>{row.label}</span>
              <div>
                <i style={{ "--size": row.right / row.of }} />
              </div>
              <b>{Math.round((100 * row.right) / row.of)}%</b>
              <small>
                {row.right} of {row.of}
              </small>
            </li>
          ))}
        </ul>
      </figure>

      <p>Some families are harder than others.</p>

      <figure className="figure families" ref={familiesRef}>
        <ul>
          {families.map(([id, score], i) => (
            <li key={id} style={{ "--order": i }}>
              <span>{familyName(id)}</span>
              <div>
                <i style={{ "--size": score.top1 / score.photos }} />
              </div>
              <b>{Math.round((100 * score.top1) / score.photos)}%</b>
            </li>
          ))}
        </ul>
        <figcaption>
          <span>Right family on the first guess. Families with fewer than 10 test photos are left out.</span>
        </figcaption>
      </figure>

      <h4>Where it fails</h4>
      <ul className="weak">
        <li>
          <strong>Other brands.</strong> It only checks that there is a watch. Any watch is then named as some Rolex.
        </li>
        <li>
          <strong>Rare variants.</strong> Some are known from only a photo or two, and are matched less reliably.
        </li>
        <li>
          <strong>Small print.</strong> Variants that differ only in tiny dial text cannot be told apart.
        </li>
        <li>
          <strong>Fakes.</strong> A good copy looks the same in a photo. Nothing here checks that a watch is genuine.
        </li>
      </ul>

      <details className="details">
        <summary>Details</summary>
        <ul>
          <li>
            The photos are split into 5 groups by photographer or website. Each group is scored by a layer trained on
            the other four, so no photographer is on both sides.
          </li>
          <li>A stored photo that is almost the same as the tested one is hidden while it is tested.</li>
          <li>
            A few settings, such as how much the family guess counts, were chosen while looking at these same photos.
            Expect slightly lower results on new ones.
          </li>
          <li>
            Sky-Dweller and Land-Dweller test photos are mostly shop shots and much easier ({tests.family.sky_dweller.top1}{" "}
            of {tests.family.sky_dweller.photos} and {tests.family.land_dweller.top1} of {tests.family.land_dweller.photos}),
            so they are left out of the numbers above.
          </li>
          <li>
            The watch check passed {watch.accepted} of {watch.watches} watch photos. The {watch.non_watches} other photos
            are the ones labelled as not a watch or unclear.
          </li>
        </ul>
      </details>
    </section>
  );
}

export default Results;
