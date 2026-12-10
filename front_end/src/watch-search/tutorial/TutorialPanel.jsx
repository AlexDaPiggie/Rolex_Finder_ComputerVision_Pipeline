import { useEffect, useRef, useState } from "react";
import { FaPause, FaPlay } from "react-icons/fa6";
import "./TutorialPanel.css";

// A screen recording of the real app, with its steps as chapters.
// Re-record with experiments/scripts/record_landing_demo.py and copy its step starts here.
const STEPS = [
  { start: 0, title: "Copy a photo", detail: "Find a watch online." },
  { start: 11.6, title: "Paste it", detail: "Ctrl + V, drop or browse." },
  { start: 18.4, title: "Press Find", detail: "It reads the dial and case." },
  { start: 21.9, title: "See the match", detail: "Compare references side by side." },
  { start: 28.2, title: "Check it", detail: "Open the reference on Google." },
];

const prefersStill = () =>
  typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

function TutorialPanel() {
  const video = useRef(null);
  const bars = useRef([]);
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [still] = useState(() => Boolean(prefersStill()));

  // Fill the current step's line every frame; timeupdate is too coarse to look smooth.
  useEffect(() => {
    let frame;
    function tick() {
      const { currentTime = 0, duration } = video.current ?? {};
      const current = STEPS.findLastIndex(({ start }) => currentTime >= start);
      STEPS.forEach(({ start }, i) => {
        const end = STEPS[i + 1]?.start ?? duration;
        const done = i === current && end ? (currentTime - start) / (end - start) : 0;
        if (bars.current[i]) bars.current[i].style.transform = `scaleX(${Math.min(done, 1)})`;
      });
      setStep(Math.max(current, 0));
      frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, []);

  function toggle() {
    if (video.current.paused) video.current.play();
    else video.current.pause();
  }

  function jump(start) {
    video.current.currentTime = start;
    video.current.play();
  }

  return (
    <div className="tutorial-panel">
      <h2>Find the Rolex model from a photo.</h2>

      <div className="ht-stage">
        <video
          ref={video}
          src="/demo/rolex-demo.mp4"
          poster="/demo/rolex-demo.jpg"
          autoPlay={!still}
          muted
          loop
          playsInline
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          onClick={toggle}
          aria-label="Demo: a Daytona photo is copied from Google Images and pasted, Find is pressed, the matching references appear, and one is checked on Google in a new tab."
        />
        <button type="button" className="ht-play" onClick={toggle} aria-label={playing ? "Pause demo" : "Play demo"}>
          {playing ? <FaPause aria-hidden="true" /> : <FaPlay aria-hidden="true" />}
        </button>
      </div>

      <ol className="ht-steps" aria-label="How to use Rolex Finder">
        {STEPS.map(({ start, title, detail }, i) => (
          <li key={title}>
            <button type="button" aria-current={i === step ? "step" : undefined} onClick={() => jump(start)}>
              <span className="ht-track" aria-hidden="true">
                <span ref={(node) => (bars.current[i] = node)} />
              </span>
              <strong>{title}</strong>
              <span className="ht-detail">{detail}</span>
            </button>
          </li>
        ))}
      </ol>

      <footer className="ht-foot">
        <p>Results are estimates, not proof a watch is real.</p>
        <p>Demo photos: swisswatchexpo.com and Google Images results</p>
      </footer>
    </div>
  );
}

export default TutorialPanel;
