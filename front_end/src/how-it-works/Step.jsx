// One numbered step: heading, its text and figure, then the fold-out with the technical points.
function Step({ id, title, details, children }) {
  return (
    <section className="step" id={id}>
      <h3>{title}</h3>
      {children}
      <details className="details">
        <summary>Details</summary>
        <ul>
          {details.map((point, i) => (
            <li key={i}>{point}</li>
          ))}
        </ul>
      </details>
    </section>
  );
}

export default Step;
