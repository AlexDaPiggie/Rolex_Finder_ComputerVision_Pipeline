import { useState } from "react";
import "./VariantList.css";
import "./LikelyWatch.css";
import Photo from "./Photo";
import SearchLink from "./SearchLink";
import { photoSrc } from "./photoSrc";
import { displayName } from "../../utils/format";

// The answer: the visitor's photo beside the closest photo of the chosen reference, then what we can say about it.
function LikelyWatch({ likely, image }) {
  const [picked, setPicked] = useState(null);
  const [failedSrc, setFailedSrc] = useState(null);
  const [first, ...others] = likely.references;
  const current = likely.references.find(({ ref }) => ref === picked) ?? first;
  const src = photoSrc(current.photo);
  const showing = Boolean(src && src !== failedSrc);
  const model = `Rolex ${displayName(current.family)}`;

  const choice = ({ ref }) => (
    <button key={ref} type="button" aria-pressed={ref === current.ref} onClick={() => setPicked(ref)}>
      {ref}
    </button>
  );

  return (
    <section className="likely" aria-label="Likely watch">
      <div className="compare">
        <Photo photo={{ src: image }} alt="Your watch" label="Your photo" />
        {showing ? (
          <Photo
            key={src}
            photo={{ ...current.photo, src }}
            label={`Closest ${current.ref}`}
            alt={`${model} ${current.ref}`}
            onError={() => setFailedSrc(src)}
          />
        ) : (
          <p className="likely-missing">No photo available for {current.ref}.</p>
        )}
      </div>

      <dl className="likely-facts">
        <div>
          <dt>Likely reference</dt>
          <dd className="variant-refs">{choice(first)}</dd>
        </div>
        {others.length > 0 && (
          <div>
            <dt>Also possible</dt>
            <dd className="variant-refs">{others.map(choice)}</dd>
          </div>
        )}
        <div>
          <dt>Dial color</dt>
          <dd className="likely-color">{displayName(likely.dial_color)}</dd>
        </div>
      </dl>

      <p className="variant-note">
        Best guesses from one photo. Look-alike references often differ only in size or year.{" "}
        <SearchLink model={model} reference={current.ref}>
          More {current.ref} photos on Google
        </SearchLink>
      </p>
    </section>
  );
}

export default LikelyWatch;
