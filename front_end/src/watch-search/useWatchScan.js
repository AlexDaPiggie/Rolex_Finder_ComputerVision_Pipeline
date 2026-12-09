import { useCallback, useEffect, useRef, useState } from "react";
import { identifyImage, normalizeResult } from "../api/client";
import { apiConfig } from "../api/config";

const MAX_BYTES = 15 * 1024 * 1024;
const IMAGE_KEY = "rolex_image";
const NAME_KEY = "rolex_filename";
const RESULT_KEY = "rolex_prediction";

function readSession(key) {
  try {
    return sessionStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeSession(key, value) {
  try {
    if (value === null) sessionStorage.removeItem(key);
    else sessionStorage.setItem(key, value);
  } catch {
    // The current scan remains usable when storage is blocked or full.
  }
}

function restorePhoto() {
  const image = readSession(IMAGE_KEY);
  if (!image) return null;

  const name = readSession(NAME_KEY) || "Pasted image";
  try {
    const [header, encoded] = image.split(",");
    const type = header.match(/^data:(image\/[^;]+);base64$/)?.[1];
    if (!type) return null;
    const bytes = Uint8Array.from(atob(encoded), (character) => character.charCodeAt(0));
    return { image, name, file: new File([bytes], name, { type }) };
  } catch {
    return null;
  }
}

function restorePrediction() {
  try {
    const saved = JSON.parse(readSession(RESULT_KEY));
    if (!saved || !readSession(IMAGE_KEY)) return null;
    if (saved.kind && saved.data) return saved;
    const mode = saved.provider === "watchid" ? "watchid" : saved.provider === "local" ? "all" : "rolex";
    return normalizeResult(saved, mode);
  } catch {
    return null;
  }
}

function initialSearchMode(prediction) {
  const kind = prediction?.kind;
  const rolexResult = kind?.startsWith("rolex") || kind === "no_watch" || kind === "unknown_watch";
  return apiConfig.identify && !rolexResult ? "all" : "rolex";
}

function readImage(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

function clearStoredPhoto() {
  writeSession(IMAGE_KEY, null);
  writeSession(NAME_KEY, null);
}

// Navigation within the app keeps the scan. Reloading starts a fresh session.
if (performance.getEntriesByType("navigation")[0]?.type === "reload") {
  clearStoredPhoto();
  writeSession(RESULT_KEY, null);
}

export function useWatchScan() {
  const [photo, setPhoto] = useState(restorePhoto);
  const [prediction, setPrediction] = useState(restorePrediction);
  const [searchMode, setSearchMode] = useState(() => initialSearchMode(prediction));
  const [isScanning, setIsScanning] = useState(false);
  const [error, setError] = useState(null);
  const [localError, setLocalError] = useState("");
  const [showAnyway, setShowAnyway] = useState(false);
  const selectionId = useRef(0);
  const scanId = useRef(0);

  const resetScan = useCallback(() => {
    scanId.current += 1;
    setIsScanning(false);
    setError(null);
    setPrediction(null);
    setShowAnyway(false);
    writeSession(RESULT_KEY, null);
  }, []);

  const startSelection = useCallback((nextPhoto) => {
    resetScan();
    clearStoredPhoto();
    setLocalError("");
    setPhoto(nextPhoto);
    return ++selectionId.current;
  }, [resetScan]);

  const selectImage = useCallback(async (file) => {
    if (!file.type.startsWith("image/")) {
      setLocalError("That file is not an image. Choose a JPG, PNG or WebP photo.");
      return;
    }
    if (file.size > MAX_BYTES) {
      setLocalError("That image is over 15 MB. Choose a smaller photo.");
      return;
    }

    const id = startSelection(null);
    const name = file.name || "Pasted image";
    try {
      const image = await readImage(file);
      if (id !== selectionId.current) return;
      setPhoto({ image, name, file });
      writeSession(IMAGE_KEY, image);
      writeSession(NAME_KEY, name);
    } catch {
      if (id === selectionId.current) {
        setLocalError("That file could not be read. Choose another photo.");
      }
    }
  }, [startSelection]);

  useEffect(() => {
    function handlePaste(event) {
      const file = Array.from(event.clipboardData?.items ?? [])
        .find((item) => item.type.startsWith("image/"))
        ?.getAsFile();
      if (!file) return;

      event.preventDefault();
      selectImage(file);
    }

    document.addEventListener("paste", handlePaste);
    return () => {
      document.removeEventListener("paste", handlePaste);
      selectionId.current += 1;
      scanId.current += 1;
    };
  }, [selectImage]);

  async function pickExample(example) {
    const sample = {
      image: example.image,
      name: `Sample: ${example.label ?? example.id.replaceAll("_", " ")}`,
      exampleId: example.id,
    };
    const id = startSelection(sample);
    if (searchMode === "rolex") setPrediction(normalizeResult(example.result, "rolex"));

    try {
      const response = await fetch(example.image);
      if (!response.ok) throw new Error("Sample unavailable");
      const blob = await response.blob();
      if (id !== selectionId.current) return;
      setPhoto({ ...sample, file: new File([blob], `${example.id}.jpg`, { type: blob.type }) });
    } catch {
      if (id === selectionId.current) setLocalError("That sample could not be loaded.");
    }
  }

  const canScan = Boolean(photo?.file) && !isScanning;

  async function findWatch() {
    if (!canScan) return;

    resetScan();
    const id = scanId.current;
    setIsScanning(true);
    setLocalError("");

    try {
      const result = await identifyImage(photo.file, searchMode);
      if (id !== scanId.current) return;
      setPrediction(result);
      if (!photo.exampleId) writeSession(RESULT_KEY, JSON.stringify(result));
    } catch (err) {
      if (id === scanId.current) setError({ kind: err.kind ?? "server" });
    } finally {
      if (id === scanId.current) setIsScanning(false);
    }
  }

  function changeSearchMode(mode) {
    setSearchMode(mode);
    resetScan();
  }

  return {
    prediction, isScanning, error, searchMode, showAnyway, findWatch,
    showUnknownResult: () => setShowAnyway(true),
    upload: {
      image: photo?.image,
      fileName: photo?.name,
      activeExample: photo?.exampleId,
      canScan, localError, isScanning, searchMode, selectImage, pickExample,
      removeImage: () => startSelection(null),
      findWatch, changeSearchMode,
      canSearchCatalog: Boolean(apiConfig.identify),
    },
  };
}
