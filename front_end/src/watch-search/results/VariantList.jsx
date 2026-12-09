import { useState } from "react";
import "./VariantList.css";
import variantPhotos from "../../data/variantPhotos.json";
import referencePhotoMatches from "../../data/referencePhotoMatches.json";
import { isApprovedDemoPhoto } from "../../utils/demoAssets";

const photoDirectories = { variant: "variant_gallery", variants: "variants", preview: "reference_previews" };

const searchUrl = (model, ref) =>
  `https://www.google.com/search?tbm=isch&q=${encodeURIComponent(`${model} ${ref}`)}`;

// The backend may pick the gallery photo closest to the visitor's watch; otherwise show the fixed one.
function variantPhoto(id, closest) {
  if (closest) {
    const src = `/variant_gallery/${closest.file}`;
    return isApprovedDemoPhoto(src) ? { src, page: closest.page, credit: closest.credit } : null;
  }
  const photo = variantPhotos[id];
  if (!photo) return null;
  const credit = photo.web ? `Photo: ${photo.author}` : `${photo.author}, ${photo.licence}`;
  const src = `/variants/${photo.file}`;
  return isApprovedDemoPhoto(src) ? { src, page: photo.page, credit, reference: photo.reference } : null;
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

function Photo({ photo, alt, onError }) {
  if (!photo) return null;
  return (
    <figure className="variant-photo">
      <img src={photo.src} alt={alt} loading="lazy" referrerPolicy="no-referrer" onError={onError} />
      <figcaption>
        <a href={photo.page} target="_blank" rel="noopener noreferrer">
          {photo.credit}
        </a>
      </figcaption>
    </figure>
  );
}

function SearchLink({ model, reference, children }) {
  return (
    <a
      href={searchUrl(model, reference)}
      target="_blank"
      rel="noopener noreferrer"
      title={`Search Google Images for ${model} ${reference}`}
    >
      {children}
    </a>
  );
}

// One photo slot per variant. Choosing a reference swaps the photo in that slot; the list arrives closest-looking first.
function Variant({ match, refs, best }) {
  const [picked, setPicked] = useState(null);
  const [failedSrc, setFailedSrc] = useState(null);
  const current = refs.find(({ ref }) => ref === picked) ?? refs[0];
  const exact = current?.photo;
  const candidateSrc = exact && (exact.src ?? `/${photoDirectories[exact.gallery] ?? "reference_gallery"}/${exact.file}`);
  const src = isApprovedDemoPhoto(candidateSrc) ? candidateSrc : null;
  const showingReference = Boolean(src && src !== failedSrc);
  const preview = variantPhoto(match.id, current ? null : match.photo);
  const photo = showingReference ? { ...exact, src } : preview;

  return (
    <li className={best ? "variant best" : "variant"}>
      <Photo
        key={photo?.src}
        photo={photo}
        alt={showingReference ? `${match.model} ${current.ref}` : match.model}
        onError={showingReference ? () => setFailedSrc(src) : undefined}
      />
      <div className="variant-text">
        <h3>{match.model}</h3>
        {best && <p className="variant-tag">Best match</p>}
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
      </div>
    </li>
  );
}

// Ranked list: best match large, the rest as hairline rows. No scores, only order.
function VariantList({ matches, note }) {
  const rows = matches.map((match) => ({ match, refs: referencePhotos(match) }));
  const hasReferences = rows.some(({ refs }) => refs.length);
  return (
    <section className="variants" aria-label="Closest catalog variants">
      <h2 className="section-title">Closest variants</h2>
      <p className="plain-note">{note}</p>
      {hasReferences && (
        <p className="plain-note">
          Select a reference to see its photo when available.
        </p>
      )}

      <ol className="variant-rows">
        {rows.map(({ match, refs }, i) => (
          // the key changes with the photo set, so a new result starts again at its first reference
          <Variant key={`${match.id}-${refs[0]?.ref ?? ""}`} match={match} refs={refs} best={i === 0} />
        ))}
      </ol>
    </section>
  );
}

export default VariantList;
