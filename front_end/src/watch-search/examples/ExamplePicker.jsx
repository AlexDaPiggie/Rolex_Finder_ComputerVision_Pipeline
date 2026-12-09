import "../status/States.css";
import examples from "../../data/examples.json";
import { displayName } from "../../utils/format";

// Sits under the upload button. Small hairline thumbnails, the chosen one is underlined.
function ExamplePicker({ onPick, activeId, includeCasio }) {
  const samples = includeCasio
    ? [...examples, { id: "casio-f-91w", image: "/watch-catalog/casio-f-91w-1.jpg", label: "Casio F-91W" }]
    : examples;
  return (
    <div className="samples">
      <p>No photo to hand? Try a sample.</p>
      <div className={includeCasio ? "sample-row sample-row-wide" : "sample-row"}>
        {samples.map((ex) => (
          <button
            key={ex.id}
            type="button"
            className="sample"
            aria-pressed={activeId === ex.id}
            aria-label={`Sample: ${ex.label ?? displayName(ex.id)}`}
            title={ex.label ?? displayName(ex.id)}
            onClick={() => onPick(ex)}
          >
            <img src={ex.image} alt="" loading="lazy" />
          </button>
        ))}
      </div>
      <span className="credit">
        Open-licence photos. <a href="/examples/credits.html" target="_blank" rel="noopener noreferrer">Credits</a>
        {includeCasio && <> · Casio photo resized from <a href="https://commons.wikimedia.org/wiki/File:Casio_F-91W.jpg"
          target="_blank" rel="noreferrer">NotFromUtrecht</a>, <a href="https://creativecommons.org/licenses/by-sa/3.0/"
          target="_blank" rel="noreferrer">CC BY-SA 3.0</a>.</>}
      </span>
    </div>
  );
}

export default ExamplePicker;
