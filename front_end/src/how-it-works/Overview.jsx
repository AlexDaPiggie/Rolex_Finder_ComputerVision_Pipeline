import data from "../data/howItWorks.json";
import { useReveal } from "./useReveal";

const shown = data.embedding.slice(0, 48);
const strongest = Math.max(...shown.map(Math.abs));

// `order` sets when a box appears, so the diagram draws itself in reading order.
function Node({ order, kind = "", title, note, store, children }) {
  return (
    <li className="node" style={{ "--order": order }}>
      <div className={`node-box ${kind}`}>
        <div className="node-visual">{children}</div>
        <strong>{title}</strong>
        <span>{note}</span>
      </div>
      {store && <p className="node-store">{store}</p>}
    </li>
  );
}

function Overview() {
  const ref = useReveal();
  return (
    <figure className="figure overview" ref={ref}>
      <p className="row-title">Turn the photo into numbers</p>
      <ol className="flow">
        <Node order={0} kind="input" title="Your photo" note={`${data.photo.width} × ${data.photo.height}`}>
          <img src="/how/photo.jpg" alt="Sample photo: a Daytona" />
        </Node>
        <Node order={1} title="Two views" note={`${data.size} × ${data.size} each`}>
          <div className="pair">
            <img src="/how/whole.jpg" alt="Whole photo, squashed to a square" />
            <img src="/how/centre.jpg" alt="Centre of the photo, squashed to a square" />
          </div>
        </Node>
        <Node order={2} kind="pretrained" title="Image model" note="SigLIP2 B/16">
          <div className="patches">
            <img src="/how/whole.jpg" alt="Photo cut into a grid of 256 patches" />
          </div>
        </Node>
        <Node order={3} title="768 numbers" note="per view (48 shown)">
          <div className="numbers" aria-hidden="true">
            {shown.map((value, i) => (
              <i
                key={i}
                className={value < 0 ? "negative" : ""}
                style={{ "--strength": Math.abs(value) / strongest }}
              />
            ))}
          </div>
        </Node>
      </ol>

      <div className="wrap-arrow" style={{ "--order": 4 }} aria-hidden="true">
        <i />
      </div>

      <p className="row-title second">Compare the numbers with what it knows</p>
      <ol className="flow">
        <Node order={5} title="Is it a watch?" note="If not, stop here" store="Sentences describing watches and other things">
          <p className="verdict">Yes</p>
        </Node>
        <Node order={6} kind="trained" title="Family guess" note="One small trained layer">
          <p className="verdict">Daytona</p>
        </Node>
        <Node order={7} title="Variant match" note="Closest known variant" store="Photos of each known variant">
          <img src="/how/match.jpg" alt={`Closest stored photo: ${data.variant}`} />
        </Node>
        <Node order={8} kind="answer" title="Answer" note={`Ref. ${data.reference}`}>
          <p className="verdict">
            Daytona
            <small>{data.variant.replace("Rolex Daytona ", "")}</small>
          </p>
        </Node>
      </ol>

      <figcaption>
        <ul className="legend">
          <li className="pretrained">Pre-trained model</li>
          <li className="trained">Trained for this project</li>
          <li className="stored">Stored examples</li>
        </ul>
        <span>
          Sample photo: {data.photoCredit}. Match photo: {data.matchCredit.replace("Photo: ", "")}.
        </span>
      </figcaption>
    </figure>
  );
}

export default Overview;
