import { apiConfig } from "./config.js";
import { NO_WATCH } from "../utils/format.js";

function invalidResponse() {
  const error = new Error("Invalid API response");
  error.kind = "server";
  return error;
}

// These kinds are the UI contract. The original payload remains available to
// the existing result panels, including optional engine-specific fields.
export function normalizeResult(result, mode) {
  if (mode === "rolex") {
    if (!result?.predicted_class || !result?.probabilities) throw invalidResponse();
    const kind = result.predicted_class === NO_WATCH ? "no_watch"
      : result.unknown_watch ? "unknown_watch" : "rolex_match";
    return { kind, data: result };
  }
  if (mode === "watchid") {
    if (result?.provider !== "watchid" || !Array.isArray(result.candidates) || result.candidates.length > 1) {
      throw invalidResponse();
    }
    return { kind: result.candidates.length ? "catalog_match" : "catalog_no_match", data: result };
  }
  const states = { match: "catalog_match", candidates: "catalog_candidates", no_match: "catalog_no_match", no_watch: "catalog_no_watch" };
  if (result?.provider !== "local" || !Object.hasOwn(states, result.status) ||
      !Object.prototype.hasOwnProperty.call(result, "candidate") ||
      (result.status === "match" ? !result.candidate : result.candidate !== null)) {
    throw invalidResponse();
  }
  if (result.status === "candidates" &&
      (!Array.isArray(result.candidates) || result.candidates.length < 1 || result.candidates.length > 3)) {
    throw invalidResponse();
  }
  return { kind: states[result.status], data: result };
}

async function request(url, options = {}, parseJson = false) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), apiConfig.timeoutMs);
  try {
    const response = await fetch(url, { ...options, signal: controller.signal });
    if (!response.ok) {
      const error = new Error("HTTP error");
      error.kind = response.status >= 500 ? "server" : "file";
      throw error;
    }
    return parseJson ? await response.json() : response;
  } catch (error) {
    if (error.name === "AbortError") error.kind = "timeout";
    else if (error instanceof TypeError) error.kind = "network";
    else error.kind ||= "server";
    throw error;
  } finally {
    clearTimeout(timer);
  }
}

export async function identifyImage(file, mode) {
  const body = new FormData();
  body.append("file", file);
  if (mode === "watchid") body.append("mode", "watchid");
  const payload = await request(mode === "rolex" ? apiConfig.predict : apiConfig.identify, { method: "POST", body }, true);
  return normalizeResult(payload, mode);
}

export async function rolexHealth() {
  try {
    await request(apiConfig.health);
    return true;
  } catch {
    return false;
  }
}

export async function watchCapabilities() {
  if (!apiConfig.capabilities) return null;
  return request(apiConfig.capabilities, {}, true);
}
