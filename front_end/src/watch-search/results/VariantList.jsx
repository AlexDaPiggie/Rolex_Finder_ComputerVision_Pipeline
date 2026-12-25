import { useState } from "react";
import "./VariantList.css";
import Photo from "./Photo";
import SearchLink from "./SearchLink";
import CopyButton from "./CopyButton";
import { photoSrc } from "./photoSrc";
import variantPhotos from "../../data/variantPhotos.json";
import referencePhotoMatches from "../../data/referencePhotoMatches.json";

// The backend may pick the gallery photo closest to the visitor's watch; otherwise show the fixed one.
function variantPhoto(id, closest) {
  if (closest) {
    return { src: `/variant_gallery/${closest.file}`, page: closest.page, credit: closest.credit };
  }
  const photo = variantPhotos[id];
  if (!photo) return null;
  const credit = photo.web ? `Photo: ${photo.author}` : `${photo.author}, ${photo.licence}`;
  return { src: `/variants/${photo.file}`, page: photo.page, credit, reference: photo.reference };
}

function referencePhotos(match) {
  const apiPhotos = new Map((match.refPhotos ?? []).map(({ ref, photo }) => [ref, photo]));
  const references = new Set([...apiPhotos.keys(), ...match.references]);
  const confirmed = referencePhotoMatches[match.id];

  // Reconcile live and saved results with the catalog's verified photos.
  return Array.from(references, (ref) => {
    const photo = apiPhotos.get(ref);
    if (!confirmed) return { ref, photo };
    const choices = confirmed[ref] ?? [];
    const approved = choices.find((choice) => (
      choice.file && choice.file === photo?.file && choice.gallery === photo.gallery
    ));
    return { ref, photo: approved ?? choices[0] ?? null };
  }).sort((a, b) => Number(Boolean(b.photo)) - Number(Boolean(a.photo)));
}

// One photo slot per variant. Choosing a reference swaps the photo in that slot; the list arrives closest-looking first.
function Variant({ match, refs, best, image, note }) {
  const [picked, setPicked] = useState(null);
  const [failedSrc, setFailedSrc] = useState(null);
  const current = refs.find(({ ref }) => ref === picked) ?? refs[0];
  const exact = current?.photo;
  const src = photoSrc(exact);
  const showingReference = Boolean(src && src !== failedSrc);
  const preview = variantPhoto(match.id, current ? null : match.photo);
  const photo = showingReference ? { ...exact, src } : preview;

  const picture = (
    <Photo
      key={photo?.src}
      photo={photo}
      label={best ? "Closest match" : null}
      alt={showingReference ? `${match.model} ${current.ref}` : match.model}
      onError={showingReference ? () => setFailedSrc(src) : undefined}
    />
  );

  return (
    <li className={best ? "variant best" : "variant"}>
      {best && image ? (
        <div className="compare">
          <Photo photo={{ src: image }} alt="Your watch" label="Your photo" />
          {picture}
        </div>
      ) : picture}
      <div className="variant-text">
        <div className="variant-heading">
          <h3>{match.model}</h3>
          <CopyButton text={match.model} label={`Copy ${match.model}`} />
        </div>
        {refs.length > 0 && (
          <p className="variant-refs">
            <span>Reference </span>
            {refs.map(({ ref }) => (
              <button key={ref} type="button" aria-pressed={ref === current?.ref} onClick={() => {
                setPicked(ref);
                setFailedSrc(null);
              }}>
                {ref}
              </button>
            ))}
          </p>
        )}
        {current && (
          <p className="variant-shown" aria-live="polite">
            {showingReference ? `Showing ${current.ref}.` : `Photo unavailable for ${current.ref}.`}{" "}
            {!showingReference && preview && (preview.reference
              ? `Preview shows ${preview.reference}. `
              : "Showing a variant preview. ")}
            <SearchLink model={match.model} reference={current.ref}>
              More on Google
            </SearchLink>
          </p>
        )}
        {note && <p className="variant-note">{note}</p>}
      </div>
    </li>
  );
}

// Ranked list: best match beside the visitor's photo, the rest as rows. No scores, only order.
// With a title the page already shows the comparison, so every match is a plain row.
function VariantList({ matches, note, image, title }) {
  const rows = matches.map((match) => ({ match, refs: referencePhotos(match) }));
  return (
    <section className={title ? "variants variants-titled" : "variants"} aria-label="Closest catalog variants">
      <h2 className={title ? "variants-title" : "visually-hidden"}>{title ?? "Closest variants"}</h2>

      <ol className="variant-rows">
        {rows.map(({ match, refs }, i) => (
          // the key changes with the photo set, so a new result starts again at its first reference
          <Variant
            key={`${match.id}-${refs[0]?.ref ?? ""}`}
            match={match}
            refs={refs}
            best={i === 0 && !title}
            image={i === 0 ? image : null}
            note={i === 0 ? note : null}
          />
        ))}
      </ol>
    </section>
  );
}

export default VariantList;
