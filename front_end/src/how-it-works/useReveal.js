import { useEffect, useRef } from "react";

// Plays a diagram once, the first time it scrolls into view. The finished diagram is the default:
// it is only hidden ("armed") when the animation can actually run.
export function useReveal() {
  const ref = useRef(null);

  useEffect(() => {
    const node = ref.current;
    if (!node || typeof IntersectionObserver === "undefined") return undefined;
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return undefined;
    node.classList.add("armed");
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        node.classList.add("play");
        observer.disconnect();
      },
      { threshold: 0.3 }
    );
    observer.observe(node);
    return () => {
      observer.disconnect();
      node.classList.remove("armed", "play");
    };
  }, []);

  return ref;
}
