const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";
const DOCS_BASE = import.meta.env.VITE_DOCS_BASE_URL || "/api";

export const endpoint = (path) => `${API_BASE}${path}`;
export const docsEndpoint = (path) => `${DOCS_BASE}${path}`;

function tryParseJson(text) {
  if (!text) {
    return null;
  }

  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

export function extractErrorMessage(payload, fallback = "Request failed.") {
  if (!payload) {
    return fallback;
  }

  if (typeof payload === "string") {
    return payload;
  }

  if (payload.detail) {
    return payload.detail;
  }

  const pairs = Object.entries(payload)
    .map(([field, value]) => {
      if (Array.isArray(value)) {
        return `${field}: ${value.join(", ")}`;
      }

      if (typeof value === "string") {
        return `${field}: ${value}`;
      }

      return null;
    })
    .filter(Boolean);

  return pairs[0] || fallback;
}

export async function request(path, options = {}) {
  const { headers: optionHeaders = {}, ...restOptions } = options;

  const response = await fetch(endpoint(path), {
    ...restOptions,
    headers: {
      "Content-Type": "application/json",
      ...optionHeaders,
    },
  });

  const text = await response.text();
  const data = tryParseJson(text) || text || null;

  if (!response.ok) {
    const error = new Error(extractErrorMessage(data, `Request failed with status ${response.status}.`));
    error.status = response.status;
    error.payload = data;
    throw error;
  }

  return data;
}
