const searchUrl = (model, ref) =>
  `https://www.google.com/search?tbm=isch&q=${encodeURIComponent(`${model} ${ref}`)}`;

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

export default SearchLink;
