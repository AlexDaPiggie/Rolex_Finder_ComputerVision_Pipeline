const searchUrl = (query) => `https://www.google.com/search?udm=2&q=${encodeURIComponent(query)}`;

// look: optional nickname or dial color. One reference often comes in many dials, so without it
// about half of the photos Google shows have a different dial.
function SearchLink({ model, reference, look, children }) {
  const query = [model, reference, look && `${look} watch`].filter(Boolean).join(" ");
  return (
    <a
      href={searchUrl(query)}
      target="_blank"
      rel="noopener noreferrer"
      title={`Search Google Images for ${query}`}
    >
      {children}
    </a>
  );
}

export default SearchLink;
