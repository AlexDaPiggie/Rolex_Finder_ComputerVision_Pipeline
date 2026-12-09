import { apiConfig } from "./config.js";
import { NO_WATCH } from "../utils/format.js";

function invalidResponse() {
  const error = new Error("Invalid API response");
  error.kind = "server";
  return error;
}

// These kinds are the UI contract. The original payload remains available to
// the existing result panels, including optional engine-specific fields.
export function normalizeResult(result) {
  if (!result?.predicted_class || !result?.probabilities) throw invalidResponse();
  const kind = result.predicted_class === NO_WATCH ? "no_watch"
    : result.unknown_watch ? "unknown_watch" : "rolex_match";
  return { kind, data: result };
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

export async function identifyImage(file) {
  const body = new FormData();
  body.append("file", file);
  const payload = await request(apiConfig.predict, { method: "POST", body }, true);
  return normalizeResult(payload);
}

export async function rolexHealth() {
  try {
    await request(apiConfig.health);
    return true;
  } catch {
    return false;
  }
}
