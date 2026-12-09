const APPROVED_PATHS = new Set([
  "/variants/datejust_fluted.jpg",
  "/watch-catalog/omega-121-1740-1.jpg",
  "/watch-catalog/omega-121-1740-2.jpg",
  "/watch-catalog/omega-121-1740-3.jpg",
  "/watch-catalog/seiko-sbtm323-1.jpg",
  "/watch-catalog/seiko-6138-0040-1.jpg",
  "/watch-catalog/casio-lin-163-1.jpg",
  "/watch-catalog/casio-f-91w-1.jpg",
  "/watch-catalog/casio-efr-529-1.jpg",
  "/watch-catalog/casio-liw-t100t-1.jpg",
  "/watch-catalog/casio-ltp-b165l-2bvef-1.jpg",
  "/watch-catalog/citizen-ny0040-09ee-1.jpg",
  "/examples/daytona.jpg",
  "/examples/cellini.jpg",
  "/examples/datejust.jpg",
  "/examples/submariner.jpg",
  "/examples/airking.jpg",
]);

export function isApprovedDemoPhoto(src) {
  return typeof src === "string"
    && src.startsWith("/")
    && !src.startsWith("//")
    && !src.split("/").includes("..")
    && APPROVED_PATHS.has(src);
}
