import data from "../data/howItWorks.json";
import Step from "./Step";
import { useReveal } from "./useReveal";

const { sample, noWatch } = data.watchCheck;
const longest = Math.max(
  ...[sample, noWatch].flatMap((check) => [...check.watch, ...check.other].map((row) => row.score))
);

function Sentences({ title, rows, best }) {
  return (
    <div className="sentences">
      <h4>{title}</h4>
      <ul>
        {rows.map((row, i) => (
          <li key={row.text} className={best && i === 0 ? "best" : ""}>
            <span>“{row.text}”</span>
            <i style={{ "--size": Math.max(row.score, 0) / longest }} />
            <b>{row.score.toFixed(3)}</b>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Check({ image, alt, check }) {
  const watchWins = check.watch[0].score > check.other[0].score;
  return (
    <div className={`check ${check.passes ? "passes" : "stops"}`}>
      <img src={image} alt={alt} />
      <Sentences title="Watch sentences" rows={check.watch} best={watchWins} />
      <Sentences title="Other sentences" rows={check.other} best={!watchWins} />
      <p className="outcome">{check.passes ? "Watch. Carry on." : "No watch. Stop."}</p>
    </div>
  );
}

function WatchStep() {
  const ref = useReveal();
  return (
    <Step
      id="watch-check"
      title="3. Is there a watch?"
      details={[
        "SigLIP2 was trained to put pictures and sentences into the same space, so a photo can be scored against text.",
        "5 watch sentences and 12 other sentences were turned into numbers once. No text model runs on the server.",
        "Only the whole frame is checked. The photo passes if its best watch sentence scores at least as high as its best other sentence.",
        "There is no detector that finds and cuts out the watch, so a very small watch in a busy photo can be missed.",
      ]}
    >
      <p>
        Without this check, a photo of anything would get a Rolex name. The numbers are compared with a few written
        sentences. If the closest one is not about a watch, the answer is “no watch” and nothing else runs.
      </p>

      <figure className="figure checks" ref={ref}>
        <Check image="/how/photo.jpg" alt="The Daytona sample photo" check={sample} />
        <Check image="/how/no-watch.jpg" alt="A man in a black leather jacket, no watch visible" check={noWatch} />
        <figcaption>
          <span>
            Second photo:{" "}
            <a href="https://commons.wikimedia.org/wiki/File:Jensen_huang_stanford_2026-04-30_011.jpg" target="_blank" rel="noopener noreferrer">
              Jensen Huang at Stanford, Anders Eidesvik
            </a>
            ,{" "}
            <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">
              CC BY 4.0
            </a>
            , resized.
          </span>
        </figcaption>
      </figure>
    </Step>
  );
}

export default WatchStep;
