import "./HowItWorks.css";

function HowItWorks() {
  return (
    <div className="info-view">
      <article className="intro case-study">
        <h2 className="intro-title">How the watch search works</h2>
        <p className="intro-lead">
          Add a photo, then compare its visual features with a small, reviewed catalog. The results are candidates,
          not an exact identification or an authentication.
        </p>

        <section className="intro-section">
          <h3>From photo to candidates</h3>
          <div className="intro-text">
            <p>
              The browser sends the uploaded image to the local search API. The API makes a full view and a center crop,
              encodes both with CLIP, and ranks catalog photos by their highest cosine similarity. Each result keeps the
              brand, model, full reference and attributed photo from one catalog record.
            </p>
            <p>
              The demo index covers 10 exact references across Rolex, Omega, Seiko, Casio and Citizen. Its 12 catalog
              photos have public source and license records. The private research collection is much larger and is not
              included in the demo build.
            </p>
          </div>
        </section>

        <section className="intro-section">
          <h3>What the larger experiment measured</h3>
          <p className="intro-text">
            The P4 experiment used 10,051 source-reviewed photos across 13 brands. It held out whole product listings,
            so photos from the same listing could not appear in both the gallery and query set. These repeated-test
            results use 140 queries whose exact references were in the gallery; 138 were Rolex.
          </p>
          <table className="intro-table">
            <thead><tr><th>Method</th><th>Exact reference in top 1</th><th>In top 5</th><th>Absent refs rejected</th></tr></thead>
            <tbody>
              <tr><td>Original maximum photo score</td><td>58/140 (41.4%)</td><td>103/140 (73.6%)</td><td>0/25</td></tr>
              <tr><td>Average full and center views</td><td>71/140 (50.7%)</td><td>112/140 (80.0%)</td><td>0/25</td></tr>
            </tbody>
          </table>
          <p className="intro-note">
            Both methods returned candidates for all 25 absent-reference queries. The experiment did not establish a
            confidence threshold or independent accuracy. The demo therefore labels every result as a candidate.
          </p>
          <p className="intro-note">
            Reproducible evidence is saved in <code>data/swe_milestone4/expansion/p4_final_original.json</code>,
            <code> p4_final_averaged.json</code>, and the accompanying P4 evidence report.
          </p>
        </section>

        <section className="intro-section">
          <h3>Examples and limits</h3>
          <div className="intro-text">
            <p>
              Try the Casio F-91W sample to see a supported-brand candidate returned with its source photo and credit.
              That sample is also in the demo catalog, so it demonstrates the upload and result path, not independent
              recognition accuracy.
            </p>
            <p>
              A watch outside the catalog can still receive plausible candidates. For example, an unindexed Omega
              Flightmaster scored 0.8268 against an earlier pilot catalog and produced a wrong shortlist at the pilot's
              0.70 floor. This is a limitation example, not a result from the final 12-photo demo index.
            </p>
          </div>
        </section>

        <section className="intro-section">
          <h3>Run the demo locally</h3>
          <p className="intro-text">Install the API dependencies and cache the CLIP checkpoint once with an internet connection.</p>
          <pre><code>{`python -m pip install -r requirements-api.txt
python -c "from transformers import CLIPImageProcessor, CLIPVisionModelWithProjection; checkpoint = 'openai/clip-vit-base-patch16'; CLIPImageProcessor.from_pretrained(checkpoint); CLIPVisionModelWithProjection.from_pretrained(checkpoint)"
python -m src.training.watch_index --encoder clip-vit-base-patch16 --licensed-only --output models/watch_search_demo.npz
$env:WATCH_INDEX = "models/watch_search_demo.npz"
$env:WATCH_ORIGINS = "http://localhost:5173"
python -m uvicorn src.api.watch_search:app --host 127.0.0.1 --port 8000
# In a second terminal:
npm --prefix front_end ci
$env:VITE_WATCH_API_URL = "http://127.0.0.1:8000"
npm --prefix front_end run dev`}</code></pre>
          <p className="intro-note">
            Keep WatchID credentials unset for local-only search. For a hosted demo, set <code>VITE_WATCH_API_URL</code>
            to the API origin, allow the site origin with <code>WATCH_ORIGINS</code>, and point <code>WATCH_INDEX</code>
            at the reviewed demo index. Set <code>VITE_WATCH_API_URL</code> before the production build because Vite
            embeds it in the bundle. The production frontend build copies only the approved demo photos and credits.
          </p>
        </section>
      </article>
    </div>
  );
}

export default HowItWorks;
