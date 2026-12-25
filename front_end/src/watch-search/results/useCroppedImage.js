import { useEffect, useState } from "react";

const BLANK = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7";

// The part of the photo the server identified. area: [left, top, right, bottom] as shares of the upright photo,
// or nothing when the whole photo was used. Falls back to the whole photo if it cannot be cut.
export function useCroppedImage(image, area) {
  const [cut, setCut] = useState(null);

  useEffect(() => {
    if (!area) return undefined;
    let current = true;
    const source = new Image();
    source.src = image;
    source.decode()
      .then(() => {
        const [left, top, right, bottom] = area;
        const { naturalWidth: fullWidth, naturalHeight: fullHeight } = source;
        const canvas = document.createElement("canvas");
        canvas.width = Math.max(1, Math.round((right - left) * fullWidth));
        canvas.height = Math.max(1, Math.round((bottom - top) * fullHeight));
        canvas.getContext("2d").drawImage(source, -Math.round(left * fullWidth), -Math.round(top * fullHeight));
        return canvas.toDataURL("image/jpeg", 0.92);
      })
      .catch(() => image)
      .then((src) => current && setCut({ image, area, src }));
    return () => {
      current = false;
    };
  }, [image, area]);

  if (!area) return image;
  return cut?.image === image && cut.area === area ? cut.src : BLANK;
}
