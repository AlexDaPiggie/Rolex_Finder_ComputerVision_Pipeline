# Reference labeling pilot

The pilot compares WatchID's first candidate with a candidate supported by a reviewed source page. Google Cloud Vision Web Detection provides the pages to review. The workflow uses public Commons image URLs with recorded reuse rights.

Run the following from the repository root after configuring the WatchID key in the environment and Google Cloud Application Default Credentials. The first command prepares a fresh output directory. Skip it when resuming an existing pilot.

```powershell
python -m src.collection.reference_label_pilot prepare data/manifests/label_pilot/commons_import.csv --controls data/manifests/label_pilot/provisional_controls.csv
python -m src.collection.reference_label_pilot run --provider watchid --limit 1
python -m src.collection.reference_label_pilot run --provider vision --limit 1
python -m src.collection.reference_label_pilot report
```

After confirming the single-image calls and confirming that the provider agreement permits retaining results for this purpose, repeat both run commands without `--limit`. Saved responses are skipped. The script stores responses and evidence in the project data directory. It does not edit the training dataset.

In `control_labels.csv`, mark a label reviewed only after checking a source that identifies that exact photo independently of the providers. The provider request contains only the image URL. In `source_evidence.csv`, record a reviewed manufacturer or original dealer page returned by Google that uses the same image and explicitly identifies its reference. For the combined result, the brand and complete reference must agree with a WatchID candidate. Leave the reference open if credible pages disagree. Review dial or bracelet labels separately whenever a reference appears in more than one configuration.

Read `comparison.json` for correct, wrong, unresolved, and untested counts on reviewed controls and the accepted count on unlabeled photos. Report exact-reference accuracy and coverage together. This first pilot checks whether the workflow is worth extending to a larger, more varied benchmark.
