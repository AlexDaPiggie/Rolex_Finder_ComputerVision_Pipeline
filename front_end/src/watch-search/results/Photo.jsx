// Every photo sits in the same mount: white mat, hairline edge, inner keyline.
function Photo({ photo, alt, label, onError }) {
  if (!photo) return null;
  return (
    <figure className="variant-photo">
      <div className="mount">
        <div className="mount-window">
          <img src={photo.src} alt={alt} loading="lazy" referrerPolicy="no-referrer" onError={onError} />
        </div>
      </div>
      <figcaption>
        {label && <span className="mount-label">{label}</span>}
        {photo.credit && (
          <a href={photo.page} target="_blank" rel="noopener noreferrer" title={photo.credit}>
            {photo.credit}
          </a>
        )}
      </figcaption>
    </figure>
  );
}

export default Photo;
