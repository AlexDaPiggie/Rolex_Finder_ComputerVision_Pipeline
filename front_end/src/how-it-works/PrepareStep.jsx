import data from "../data/howItWorks.json";
import { useReveal } from "./useReveal";

const { width, height } = data.photo;
const inset = (1 - data.crop) / 2;
const box = { x: width * inset, y: height * inset, w: width * data.crop, h: height * data.crop };

function PrepareStep() {
  const ref = useReveal();
  return (
    <section className="step" id="prepare">
      <h3>1. Prepare the photo</h3>
      <p>
        The photo is turned upright and shrunk if it is very large. The model then gets two views of it: the
        whole frame, and the middle {data.crop * 100}%. If the watch
        fills less than a quarter of the photo, a small detector finds it, and the cropped watch is read instead.
      </p>

      <figure className="figure prepare" ref={ref}>
        <div className="source">
          <div className="source-photo">
            <img src="/how/photo.jpg" alt="Sample photo with the centre crop marked" />
            <svg viewBox={`0 0 ${width} ${height}`} aria-hidden="true">
              <path
                className="shade"
                fillRule="evenodd"
                d={`M0 0H${width}V${height}H0Z M${box.x} ${box.y}h${box.w}v${box.h}h${-box.w}Z`}
              />
              <rect className="whole-frame" x="3" y="3" width={width - 6} height={height - 6} rx="6" pathLength="1" />
              <rect className="crop-frame" x={box.x} y={box.y} width={box.w} height={box.h} rx="6" pathLength="1" />
            </svg>
          </div>
          <p>
            Your photo, {width} × {height}
          </p>
        </div>

        <div className="views">
          <div className="view whole">
            <div className="squash">
              <img src="/how/whole.jpg" alt="The whole photo squashed to a square" />
            </div>
            <p>
              <strong>Whole frame</strong>
              {data.size} × {data.size}
            </p>
          </div>
          <div className="view centre">
            <div className="squash">
              <img src="/how/centre.jpg" alt="The centre crop squashed to a square" />
            </div>
            <p>
              <strong>Centre {data.crop * 100}%</strong>
              {data.size} × {data.size}
            </p>
          </div>
        </div>
      </figure>

      <p>
        Both views are squashed into a {data.size} × {data.size} square, the size the image model reads. Squashing
        distorts the watch a little, but nothing gets cut off, so the bracelet stays in view.
      </p>

      <details className="details">
        <summary>Details</summary>
        <ul>
          <li>Phone photos store their rotation in EXIF data. It is applied first.</li>
          <li>The long side is capped at 768 px. A small watch is cut from the full-size photo, so it stays sharp.</li>
          <li>The detector is a YOLO11n. For a small watch, the two views are the cropped watch and its centre.</li>
          <li>The centre crop keeps {data.crop * 100}% of the width and of the height, about half the area.</li>
          <li>Resizing is bicubic, with no padding. Pixels are scaled to [−1, 1]: x / 127.5 − 1.</li>
          <li>The watch check reads the whole frame only. The later steps average the two views.</li>
        </ul>
      </details>
    </section>
  );
}

export default PrepareStep;
