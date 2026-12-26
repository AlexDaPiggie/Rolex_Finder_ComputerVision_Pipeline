import "./UploadBox.css";
import { useState } from "react";
import WatchIcon from "../../components/UI/WatchIcon";
import "../status/States.css";
import ExamplePicker from "../examples/ExamplePicker";

function UploadBox({
  image, fileName, canScan, activeExample, localError, isScanning,
  serverState, inputRef, selectImage, pickExample, removeImage,
  findWatch,
}) {
  const [dragging, setDragging] = useState(false);

  function handleDrop(event) {
    event.preventDefault();
    setDragging(false);
    const dropped = event.dataTransfer?.files?.[0];
    if (dropped) selectImage(dropped);
  }

  function handleImage(event) {
    const selectedFile = event.target.files[0];
    if (selectedFile) selectImage(selectedFile);
  }

  function handleRemove() {
    removeImage();
    inputRef.current.value = "";
  }

  return (
    <div className="upload-box">
      <h1 className="logo">
        <span>ROLEX</span>
        Finder
      </h1>

      <div
        className={`drop-zone${image ? " has-image" : ""}${dragging ? " dragging" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        {image ? (
          <img
            src={image}
            alt="Preview"
            className="preview-image"
          />
        ) : (
          <>
            <WatchIcon />

            <p>Ctrl + V to paste, or drop a photo</p>

            <span>or</span>

            <button
              type="button"
              className="browse-btn"
              onClick={() => inputRef.current.click()}
            >
              Browse File
            </button>
          </>
        )}
      </div>

      {/* Only show after an image is selected */}
      {image && (
        <div className="image-meta">
          <p className="filename">{fileName}</p>

          <div className="image-actions">
            <button
              type="button"
              className="replace-btn"
              onClick={() => inputRef.current.click()}
            >
              Replace
            </button>

            <button
              type="button"
              className="remove-btn"
              onClick={handleRemove}
            >
              Remove
            </button>
          </div>
        </div>
      )}

      <input
        type="file"
        accept="image/*"
        ref={inputRef}
        style={{ display: "none" }}
        onChange={handleImage}
      />

      <button
        className="find-btn"
        disabled={!canScan}
        onClick={findWatch}
      >
        {isScanning ? "IDENTIFYING" : "FIND"}
      </button>
      {localError && (
        <p className="upload-error" role="alert">
          {localError}
        </p>
      )}
      {serverState !== "ready" && !isScanning && (
        <p className="server-note">The server is waking up. The first scan can take up to 45 seconds.</p>
      )}

      <ExamplePicker onPick={pickExample} activeId={activeExample} />
    </div>
  );
}

export default UploadBox;
