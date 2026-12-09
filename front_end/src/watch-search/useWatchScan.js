import { useCallback, useEffect, useRef, useState } from "react";
import { identifyImage, normalizeResult } from "../api/client";
import { displayName } from "../utils/format";

const MAX_BYTES = 15 * 1024 * 1024;
const IMAGE_KEY = "rolex_image";
const NAME_KEY = "rolex_filename";
const RESULT_KEY = "rolex_prediction";
const EXAMPLE_KEY = "rolex_example";
// localStorage holds about 5 MB, so larger photos are saved as a smaller copy.
const MAX_SAVED_CHARS = 2_000_000;
const SAVED_EDGE = 1600;

function readSaved(key) {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeSaved(key, value) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    // The current scan remains usable when storage is blocked or full.
  }
}

function restorePhoto() {
  const image = readSaved(IMAGE_KEY);
  if (!image) return null;

  const name = readSaved(NAME_KEY) || "Pasted image";
  try {
    const [header, encoded] = image.split(",");
    const type = header.match(/^data:(image\/[^;]+);base64$/)?.[1];
    if (!type) return null;
    const bytes = Uint8Array.from(atob(encoded), (character) => character.charCodeAt(0));
    const exampleId = readSaved(EXAMPLE_KEY) || undefined;
    return { image, name, exampleId, file: new File([bytes], name, { type }) };
  } catch {
    return null;
  }
}

function restorePrediction() {
  try {
    const saved = JSON.parse(readSaved(RESULT_KEY));
    if (!saved || !readSaved(IMAGE_KEY)) return null;
    // A saved catalog result from the multi-brand pilot has no Rolex fields and is dropped.
    return normalizeResult(saved.kind && saved.data ? saved.data : saved);
  } catch {
    return null;
  }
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
  writeSaved(IMAGE_KEY, null);
  writeSaved(NAME_KEY, null);
  writeSaved(EXAMPLE_KEY, null);
}

async function shrinkImage(image) {
  if (image.length <= MAX_SAVED_CHARS) return image;

  const source = new Image();
  source.src = image;
  await source.decode();

  const scale = Math.min(1, SAVED_EDGE / Math.max(source.naturalWidth, source.naturalHeight));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(source.naturalWidth * scale);
  canvas.height = Math.round(source.naturalHeight * scale);
  const context = canvas.getContext("2d");
  context.fillStyle = "#fff"; // JPEG has no transparency
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(source, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", 0.85);
}

export function useWatchScan() {
  const [photo, setPhoto] = useState(restorePhoto);
  const [prediction, setPrediction] = useState(restorePrediction);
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
    writeSaved(RESULT_KEY, null);
  }, []);

  const startSelection = useCallback((nextPhoto) => {
    resetScan();
    clearStoredPhoto();
    setLocalError("");
    setPhoto(nextPhoto);
    return ++selectionId.current;
  }, [resetScan]);

  const savePhoto = useCallback(async (id, image, name, exampleId = null) => {
    try {
      const saved = await shrinkImage(image);
      if (id !== selectionId.current) return;
      writeSaved(IMAGE_KEY, saved);
      writeSaved(NAME_KEY, name);
      writeSaved(EXAMPLE_KEY, exampleId);
    } catch {
      // The current scan remains usable when the copy cannot be made.
    }
  }, []);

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
      savePhoto(id, image, name);
    } catch {
      if (id === selectionId.current) {
        setLocalError("That file could not be read. Choose another photo.");
      }
    }
  }, [startSelection, savePhoto]);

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
      name: `Sample: ${displayName(example.id)}`,
      exampleId: example.id,
    };
    const id = startSelection(sample);
    const result = normalizeResult(example.result);
    setPrediction(result);
    writeSaved(RESULT_KEY, JSON.stringify(result));

    try {
      const response = await fetch(example.image);
      if (!response.ok) throw new Error("Sample unavailable");
      const blob = await response.blob();
      if (id !== selectionId.current) return;
      setPhoto({ ...sample, file: new File([blob], `${example.id}.jpg`, { type: blob.type }) });
      const image = await readImage(blob);
      savePhoto(id, image, sample.name, example.id);
    } catch {
      if (id === selectionId.current) setLocalError("That sample could not be loaded.");
    }
  }

  const canScan = Boolean(photo?.file) && !isScanning;

  async function findWatch() {
    if (!canScan) return;
    // A sample already shows its saved result; there is nothing to ask the server.
    if (photo.exampleId) return;

    resetScan();
    const id = scanId.current;
    setIsScanning(true);
    setLocalError("");

    try {
      const result = await identifyImage(photo.file);
      if (id !== scanId.current) return;
      setPrediction(result);
      writeSaved(RESULT_KEY, JSON.stringify(result));
    } catch (err) {
      if (id === scanId.current) setError({ kind: err.kind ?? "server" });
    } finally {
      if (id === scanId.current) setIsScanning(false);
    }
  }

  return {
    prediction, isScanning, error, showAnyway, findWatch,
    showUnknownResult: () => setShowAnyway(true),
    upload: {
      image: photo?.image,
      fileName: photo?.name,
      activeExample: photo?.exampleId,
      canScan, localError, isScanning, selectImage, pickExample,
      removeImage: () => startSelection(null),
      findWatch,
    },
  };
}
