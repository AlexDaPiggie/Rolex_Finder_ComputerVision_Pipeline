import "./Home.css";
import { useRef } from "react";
import UploadBox from "../watch-search/upload/UploadBox.jsx";
import PredictionPanel from "../watch-search/results/PredictionPanel.jsx";
import WatchMatches from "../watch-search/results/WatchMatches.jsx";
import TutorialPanel from "../watch-search/tutorial/TutorialPanel.jsx";
import LoadingPanel from "../watch-search/status/LoadingPanel.jsx";
import ErrorPanel from "../watch-search/status/ErrorPanel.jsx";
import NoWatchPanel from "../watch-search/status/NoWatchPanel.jsx";
import UnknownWatchPanel from "../watch-search/status/UnknownWatchPanel.jsx";
import { useWatchScan } from "../watch-search/useWatchScan";
import "./Fit.css";

function Home({ serverState }) {
  const scan = useWatchScan();
  const { prediction, isScanning, error, searchMode, showAnyway } = scan;
  const inputRef = useRef(null);
  const choosePhoto = () => inputRef.current?.click();

  let content;
  if (isScanning) {
    content = <LoadingPanel serverState={serverState} searchingCatalog={searchMode !== "rolex"} />;
  } else if (error) {
    content = <ErrorPanel kind={error.kind} onRetry={scan.findWatch} onChoose={choosePhoto} />;
  } else if (prediction?.kind === "no_watch") {
    content = <NoWatchPanel onChoose={choosePhoto} />;
  } else if (prediction?.kind?.startsWith("catalog_")) {
    content = <WatchMatches result={prediction.data} kind={prediction.kind} />;
  } else if (prediction?.kind === "unknown_watch" && !showAnyway) {
    content = <UnknownWatchPanel onChoose={choosePhoto} onShowAnyway={scan.showUnknownResult} />;
  } else if (prediction) {
    content = <PredictionPanel prediction={prediction.data} />;
  } else if (searchMode !== "rolex") {
    content = (
      <section className="watch-matches">
        <h2>Find a watch from a photo</h2>
        <p>Paste or upload a clear photo, then select Find to compare it with catalog watches.</p>
        <p>The local pilot includes Rolex, Omega, Seiko, Casio and Citizen.</p>
      </section>
    );
  } else {
    content = <TutorialPanel />;
  }

  return (
    <main className="home">
      <aside className="upload-panel">
        <UploadBox {...scan.upload} inputRef={inputRef} serverState={serverState} />
      </aside>

      <section className="prediction-panel" aria-live="polite">
        {content}
      </section>
    </main>
  );
}

export default Home;
