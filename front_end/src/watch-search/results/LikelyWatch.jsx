import { useState } from "react";
import "./VariantList.css";
import "./LikelyWatch.css";
import Photo from "./Photo";
import SearchLink from "./SearchLink";
import { photoSrc } from "./photoSrc";
import { useCroppedImage } from "./useCroppedImage";

// The answer: the visitor's photo beside the closest photo of the chosen reference, then what we can say about it.
function LikelyWatch({ likely, current, model, look, onPickRef, image, crop }) {
  const yourWatch = useCroppedImage(image, crop);
  const [failedSrc, setFailedSrc] = useState(null);
  const src = photoSrc(current.photo);
  const showing = Boolean(src && src !== failedSrc);

  const choice = ({ ref }) => (
    <button
      key={ref}
      type="button"
      aria-pressed={ref === current.ref}
      onClick={() => {
        onPickRef(ref);
        setFailedSrc(null);
      }}
    >
      {ref}
    </button>
  );

  return (
    <section className="likely" aria-label="Likely watch">
      <div className="compare">
        <Photo photo={{ src: yourWatch }} alt="Your watch" label="Your photo" />
        {showing ? (
          <Photo
            key={src}
            photo={{ ...current.photo, src }}
            label={`Closest ${current.ref}`}
            alt={`${model} ${current.ref}`}
            onError={() => setFailedSrc(src)}
          />
        ) : (
          <p className="likely-missing" aria-live="polite">No photo available for {current.ref}.</p>
        )}
      </div>

      <dl className="likely-facts">
        <div>
          <dt>{likely.references.length > 1 ? "References" : "Reference"}</dt>
          <dd className="variant-refs">{likely.references.map(choice)}</dd>
        </div>
      </dl>

      <p className="variant-note">
        Best guesses from one photo. Look-alike references often differ only in size or year.{" "}
        <SearchLink model={model} reference={current.ref} look={look}>
          More {current.ref} photos on Google
        </SearchLink>
      </p>
    </section>
  );
}

export default LikelyWatch;
