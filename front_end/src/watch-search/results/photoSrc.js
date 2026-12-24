const photoDirectories = { variant: "variant_gallery", variants: "variants", preview: "reference_previews" };

// A photo is either one of our gallery files or a retailer's own address.
export const photoSrc = (photo) =>
  photo && (photo.src ?? `/${photoDirectories[photo.gallery] ?? "reference_gallery"}/${photo.file}`);
