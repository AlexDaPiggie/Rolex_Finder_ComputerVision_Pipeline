import { useState, useEffect, useLayoutEffect, useRef } from "react";
import "./NavBar.css";

const PAGES = [
  ["home", "Home"],
  ["how", "How it works"],
  ["authors", "Authors"],
];

function NavBar({ currentPage, onPageChange }) {
  const [isScrolled, setIsScrolled] = useState(false);
  const [marker, setMarker] = useState(null);
  const listRef = useRef(null);

  useEffect(() => {
    const handleScroll = (e) => {
      const target = e.target;
      const scrollTop = target === document || target === window ? window.scrollY : target.scrollTop;
      setIsScrolled(scrollTop > 15);
    };

    // Capturing phase listener catches scroll events from nested containers like .prediction-panel
    window.addEventListener("scroll", handleScroll, true);
    return () => window.removeEventListener("scroll", handleScroll, true);
  }, []);

  // One gold underline that slides to the current page.
  useLayoutEffect(() => {
    const place = () => {
      const link = listRef.current.querySelector('[aria-current="page"]');
      setMarker({ left: link.offsetLeft, width: link.offsetWidth });
    };
    place();
    document.fonts?.ready.then(place);
    window.addEventListener("resize", place);
    return () => window.removeEventListener("resize", place);
  }, [currentPage]);

  return (
    <nav className={`nav-bar page-${currentPage} ${isScrolled ? "scrolled" : ""}`}>
      <div className="nav-list" ref={listRef}>
        {PAGES.map(([id, label]) => (
          <button
            key={id}
            type="button"
            className="nav-link"
            aria-current={currentPage === id ? "page" : undefined}
            onClick={() => {
              setIsScrolled(false);
              window.scrollTo(0, 0);
              onPageChange(id);
            }}
          >
            {label}
          </button>
        ))}
        {marker && (
          <span
            className="nav-marker"
            aria-hidden="true"
            style={{ width: marker.width, transform: `translateX(${marker.left}px)` }}
          />
        )}
      </div>
    </nav>
  );
}

export default NavBar;
