import "./WatchMatches.css";
import { isApprovedDemoPhoto } from "../../utils/demoAssets";

function SourceLink({ photo }) {
  if (!photo?.source_url || photo.src) return null;
  return <p><a href={photo.source_url} target="_blank" rel="noreferrer">View the listing</a></p>;
}

function Disclosure() {
  return (
    <p className="watch-disclosure">
      Matches come from retailer listing photos. Those photos are used only to compare watches and are not shown or redistributed.
    </p>
  );
}

export default function WatchMatches({ result, kind }) {
  const local = result.provider === "local";
  const candidate = local ? result.candidate : result.candidates?.[0] ?? null;
  const detected = [result.detected?.brand, result.detected?.model].filter(Boolean).join(" ");

  if (kind === "catalog_no_watch") {
    return (
      <section className="watch-matches" aria-label="Watch search result">
        <h2>No watch found</h2>
        <p>Try a clear photo with one wristwatch fully in frame.</p>
      </section>
    );
  }

  const hasCandidate = Boolean(candidate);
  const heading = hasCandidate ? "Closest catalog match" : "No strong catalog match";

  if (kind === "catalog_candidates") {
    return (
      <section className="watch-matches" aria-label="Watch search results">
        <h2>Possible matches</h2>
        <p>No single watch stood out. These are the closest candidates, best first. Compare them with your photo.</p>
        <ol className="watch-candidate-list">
          {result.candidates.map(({ brand, model, reference }) => (
            <li key={`${brand}|${reference}`}>
              <h3>{[brand, model].filter(Boolean).join(" ")}</h3>
              {reference && <p className="watch-match-reference">Reference {reference}</p>}
            </li>
          ))}
        </ol>
        <Disclosure />
      </section>
    );
  }

  return (
    <section className="watch-matches" aria-label="Watch search results">
      <h2>{heading}</h2>
      {result.provider === "watchid" && (
        <p>Results from WatchID.{detected && ` Suggested match: ${detected}.`}</p>
      )}
      <p>{hasCandidate
        ? "This is a visual candidate. Compare it with your photo before relying on the label."
        : "Try a clearer photo with the whole watch in frame, or use a different angle."}</p>
      {hasCandidate && (() => {
        const { brand, model, reference, configuration, photo, local_agreement: agrees } = candidate;
        const name = [brand, model].filter(Boolean).join(" ") || "Catalog candidate";
        const showPhoto = photo && isApprovedDemoPhoto(photo.src);
        return (
          <ol className="watch-match-list">
            <li>
              <figure>
                {showPhoto ? <>
                  <img src={photo.src} alt={name} loading="lazy" referrerPolicy="no-referrer" />
                  <figcaption>
                    <a href={photo.source_url} target="_blank" rel="noreferrer">{photo.credit || "Photo source"}</a>
                    {photo.license_url && <> · <a href={photo.license_url} target="_blank" rel="noreferrer">{photo.license}</a></>}
                    {photo.modifications && <small>{photo.modifications}</small>}
                  </figcaption>
                </> : <figcaption>No cleared reference photo supplied</figcaption>}
              </figure>
              <div>
                <h3>{name}</h3>
                {reference && <p className="watch-match-reference">Reference {reference}</p>}
                {configuration && configuration !== model && <p>{configuration}</p>}
                {agrees && <p>The local catalog also ranked this reference first.</p>}
              </div>
            </li>
          </ol>
        );
      })()}
      {local && hasCandidate && <SourceLink photo={candidate.photo} />}
      <Disclosure />
    </section>
  );
}
