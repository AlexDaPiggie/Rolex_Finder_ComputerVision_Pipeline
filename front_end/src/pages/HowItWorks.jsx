import "./HowItWorks.css";
import Overview from "../how-it-works/Overview";
import PrepareStep from "../how-it-works/PrepareStep";
import EncodeStep from "../how-it-works/EncodeStep";
import WatchStep from "../how-it-works/WatchStep";
import FamilyStep from "../how-it-works/FamilyStep";
import VariantStep from "../how-it-works/VariantStep";
import AnswerStep from "../how-it-works/AnswerStep";
import Results from "../how-it-works/Results";

function HowItWorks() {
  return (
    <div className="info-view">
      <article className="how">
        <h2>How it works</h2>
        <p className="how-lead">
          Your photo is turned into a list of numbers, and those numbers are compared with watches the system
          already knows. Here is one real photo going through it.
        </p>

        <Overview />
        <PrepareStep />
        <EncodeStep />
        <WatchStep />
        <FamilyStep />
        <VariantStep />
        <AnswerStep />
        <Results />

        <p className="how-note">
          <a href="https://github.com/AlexDaPiggie/Rolex_Finder_ComputerVision_Pipeline" target="_blank" rel="noopener noreferrer">
            Source code on GitHub
          </a>
        </p>
      </article>
    </div>
  );
}

export default HowItWorks;
