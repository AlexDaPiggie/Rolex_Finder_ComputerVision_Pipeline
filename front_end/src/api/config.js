// Keep the deployed default and the optional local catalog separate.
const env = import.meta.env || {};
const rolexBase = env.VITE_API_URL || "https://alexdapiggie--rolex-watch-recognizer-rolexwatchapi-web.modal.run";
const watchBase = env.VITE_WATCH_API_URL ? env.VITE_WATCH_API_URL.replace(/\/$/, "") : (env.DEV ? "" : null);

export const apiConfig = {
  predict: `${rolexBase}/predict`,
  health: `${rolexBase}/health`,
  identify: watchBase === null ? null : `${watchBase}/identify`,
  capabilities: watchBase === null ? null : `${watchBase}/identify/capabilities`,
  timeoutMs: 90000,
};
