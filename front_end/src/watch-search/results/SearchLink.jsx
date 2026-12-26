const searchUrl = (query) => `https://www.google.com/search?udm=2&q=${encodeURIComponent(query)}`;

// look: optional nickname or dial color. One reference often comes in many dials, so without it
// about half of the photos Google shows have a different dial.
function SearchLink({ model, reference, look, className, children }) {
  const query = [model, reference, look && `${look} watch`].filter(Boolean).join(" ");
  return (
    <a
      href={searchUrl(query)}
      target="_blank"
      rel="noopener noreferrer"
      className={className}
      title={`Search Google Images for ${query}`}
    >
      {children}
      <span className="visually-hidden"> (opens in a new tab)</span>
    </a>
  );
}

export default SearchLink;
