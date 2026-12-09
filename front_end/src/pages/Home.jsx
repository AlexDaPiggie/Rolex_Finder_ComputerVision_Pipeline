import "./Home.css";
import { useRef } from "react";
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
    content = <PredictionPanel prediction={prediction.data} />;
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
