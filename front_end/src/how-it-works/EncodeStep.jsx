import data from "../data/howItWorks.json";
import Step from "./Step";
import { useReveal } from "./useReveal";

const cells = data.size / data.patch;
const strongest = Math.max(...data.embedding.map(Math.abs));
const lines = Array.from({ length: cells - 1 }, (_, i) => (i + 1) * data.patch);
// a few patches on the dial stand far above the rest, so brightness tops out at the 95th percentile
const bright = [...data.attention].sort((a, b) => a - b)[Math.floor(data.attention.length * 0.95)];
const position = (i) => ({ x: i % cells, y: Math.floor(i / cells) });

function EncodeStep() {
  const encode = useReveal();
  const look = useReveal();
  return (
    <Step
      id="encode"
      title="2. Turn it into numbers"
      details={[
        "The image model is SigLIP2 B/16 at 256 px, a vision transformer. It was not retrained for this project.",
        `Each view gives ${data.embedding.length} numbers, scaled to length 1, so two photos can be compared with one dot product.`,
        "It runs on a CPU with ONNX Runtime. The server does not load PyTorch.",
        "Heatmap: a grey square, three patches wide, is placed over each patch in turn. Brightness shows how far the numbers move (1 − cosine similarity), topping out at the 95th percentile.",
      ]}
    >
      <p>
        A pre-trained image model cuts each view into {cells * cells} small squares and reads them together. Out
        comes a list of {data.embedding.length} numbers that describes what the picture looks like. Similar watches
        get similar lists.
      </p>

      <figure className="figure encode" ref={encode}>
        <div className="panel">
          <svg viewBox={`0 0 ${data.size} ${data.size}`} role="img" aria-label="The photo cut into a grid of patches">
            <image href="/how/whole.jpg" width={data.size} height={data.size} />
            <g className="grid-lines">
              {lines.map((at) => (
                <path key={at} d={`M${at} 0V${data.size}M0 ${at}H${data.size}`} pathLength="1" />
              ))}
            </g>
          </svg>
          <p>
            {cells} × {cells} patches of {data.patch} px
          </p>
        </div>
        <div className="machine">
          <strong>SigLIP2</strong>
        </div>
        <div className="panel">
          <svg viewBox="0 0 32 24" className="vector" role="img" aria-label={`All ${data.embedding.length} numbers as coloured squares`}>
            {data.embedding.map((value, i) => (
              <rect
                key={i}
                x={i % 32}
                y={Math.floor(i / 32)}
                width="0.82"
                height="0.82"
                className={value < 0 ? "negative" : ""}
                style={{ "--strength": Math.sqrt(Math.abs(value) / strongest), "--column": i % 32 }}
              />
            ))}
          </svg>
          <p>All {data.embedding.length} numbers for this view. Green is positive, gold is negative.</p>
        </div>
      </figure>

      <p>
        No single number means anything by itself. To see what the model relies on, parts of the photo can be
        hidden one at a time: where hiding changes the numbers most is where it was looking.
      </p>

      <figure className="figure look" ref={look}>
        <div className="panel">
          <img src="/how/whole.jpg" alt="The view the model reads" />
          <p>What the model reads</p>
        </div>
        <div className="panel">
          <svg viewBox={`0 0 ${cells} ${cells}`} role="img" aria-label="Heatmap over the photo: bright areas matter most">
            <image href="/how/whole.jpg" width={cells} height={cells} />
            <g className="veil" shapeRendering="crispEdges">
              {data.attention.map((value, i) => (
                <rect key={i} {...position(i)} width="1" height="1" opacity={0.85 * (1 - Math.min(value / bright, 1))} />
              ))}
            </g>
          </svg>
          <p>Bright areas matter most</p>
        </div>
      </figure>
    </Step>
  );
}

export default EncodeStep;
