import data from "../data/howItWorks.json";
import { useReveal } from "./useReveal";

const { busy, size, crop } = data;
const [left, top, right, bottom] = busy.box;
const box = {
  x: busy.width * left,
  y: busy.height * top,
  w: busy.width * (right - left),
  h: busy.height * (bottom - top),
};

function PrepareStep() {
  const ref = useReveal();
  return (
    <section className="step" id="prepare">
      <h3>1. Prepare the photo</h3>
      <p>
        The photo is turned upright and shrunk if it is very large. A small YOLO11n detector first locates the watch:
        when it fills less than a quarter of the photo, it is cropped from the full-size image and read alongside
        its {crop * 100}% centre. When a watch already fills the frame, the whole photo and its {crop * 100}% centre
        are used instead.
      </p>

      <figure className="figure prepare" ref={ref}>
        <div className="source">
          <div className="source-photo">
            <img src="/how/busy.jpg" alt="Sample photo with the YOLO11n watch detection box marked" />
            <svg viewBox={`0 0 ${busy.width} ${busy.height}`} aria-hidden="true">
              <path
                className="shade"
                fillRule="evenodd"
                d={`M0 0H${busy.width}V${busy.height}H0Z M${box.x} ${box.y}h${box.w}v${box.h}h${-box.w}Z`}
              />
              <rect className="whole-frame" x="3" y="3" width={busy.width - 6} height={busy.height - 6} rx="6" pathLength="1" />
              <rect className="crop-frame" x={box.x} y={box.y} width={box.w} height={box.h} rx="6" pathLength="1" />
            </svg>
          </div>
          <p>
            Photo with a small watch, {busy.width} × {busy.height}
          </p>
        </div>

        <div className="views">
          <div className="view whole">
            <div className="squash">
              <img src="/how/busy-whole.jpg" alt="The whole photo squashed to a square" />
            </div>
            <p>
              <strong>Whole frame</strong>
              {size} × {size} (for watch check)
            </p>
          </div>
          <div className="view centre">
            <div className="squash">
              <img src="/how/busy-watch.jpg" alt="The detected watch cropped and squashed to a square" />
            </div>
            <p>
              <strong>Detected watch</strong>
              YOLO11n crop, {size} × {size}
            </p>
          </div>
        </div>
      </figure>

      <p>
        Each view is squashed into a {size} × {size} square, the size the image model reads. Squashing distorts the
        watch a little, but nothing gets cut off, so the bracelet stays in view.
      </p>

      <details className="details">
        <summary>Details</summary>
        <ul>
          <li>Phone photos store their rotation in EXIF data. It is applied first.</li>
          <li>The long side is capped at 768 px. A small watch is cut from the full-size photo with an 8% margin, so it stays sharp.</li>
          <li>The detector is a YOLO11n (640 × 640 letterbox). When it crops a small watch, the model reads the whole frame for the watch check, and the cropped watch plus its {crop * 100}% centre for identification.</li>
          <li>When the watch already fills at least a quarter of the photo, the two views are the whole frame and its {crop * 100}% centre.</li>
          <li>Resizing is bicubic, with no padding. Pixels are scaled to [-1, 1]: x / 127.5 - 1.</li>
        </ul>
      </details>
    </section>
  );
}

export default PrepareStep;
