// VITE_API_URL points the site at another backend, e.g. a local one.
const env = import.meta.env || {};
const rolexBase = env.VITE_API_URL || "https://alexdapiggie--rolex-watch-recognizer-rolexwatchapi-web.modal.run";

export const apiConfig = {
  predict: `${rolexBase}/predict`,
  health: `${rolexBase}/health`,
  timeoutMs: 90000,
};
