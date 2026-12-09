import "./Home.css";
import { useEffect, useRef } from "react";
import UploadBox from "../watch-search/upload/UploadBox.jsx";
import PredictionPanel from "../watch-search/results/PredictionPanel.jsx";
import TutorialPanel from "../watch-search/tutorial/TutorialPanel.jsx";
import LoadingPanel from "../watch-search/status/LoadingPanel.jsx";
import ErrorPanel from "../watch-search/status/ErrorPanel.jsx";
import NoWatchPanel from "../watch-search/status/NoWatchPanel.jsx";
import UnknownWatchPanel from "../watch-search/status/UnknownWatchPanel.jsx";
import { useWatchScan } from "../watch-search/useWatchScan";
import "./Fit.css";

function Home({ serverState }) {
  const scan = useWatchScan();
  const { prediction, isScanning, error, showAnyway } = scan;
  const inputRef = useRef(null);
  const choosePhoto = () => inputRef.current?.click();
  const panelRef = useRef(null);
  const seen = useRef(prediction);

  // On phones the result sits below the upload panel, so bring a new one into view.
  useEffect(() => {
    if (seen.current === prediction) return;
    seen.current = prediction;
    if (!prediction || !window.matchMedia("(max-width: 900px)").matches) return;
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    panelRef.current?.scrollIntoView({ behavior: calm ? "auto" : "smooth" });
  }, [prediction]);

  let content;
  if (isScanning) {
    content = <LoadingPanel serverState={serverState} />;
  } else if (error) {
    content = <ErrorPanel kind={error.kind} onRetry={scan.findWatch} onChoose={choosePhoto} />;
  } else if (prediction?.kind === "no_watch") {
    content = <NoWatchPanel onChoose={choosePhoto} />;
  } else if (prediction?.kind === "unknown_watch" && !showAnyway) {
    content = <UnknownWatchPanel onChoose={choosePhoto} onShowAnyway={scan.showUnknownResult} />;
  } else if (prediction) {
    // keyed by photo, so each new result plays its entrance again
    content = <PredictionPanel key={scan.upload.image} prediction={prediction.data} image={scan.upload.image} />;
  } else {
    content = <TutorialPanel />;
  }

  return (
    <main className="home">
      <aside className="upload-panel">
        <UploadBox {...scan.upload} inputRef={inputRef} serverState={serverState} />
      </aside>

      <section className="prediction-panel" aria-live="polite" ref={panelRef}>
        {content}
      </section>
    </main>
  );
}

export default Home;
