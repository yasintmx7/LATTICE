import type { components } from "./generated-api";
const configuredApi = process.env.NEXT_PUBLIC_API_URL;
const localBrowser =
  typeof window !== "undefined" &&
  (window.location.hostname === "localhost" ||
    window.location.hostname === "127.0.0.1");
export const API =
  configuredApi ||
  (localBrowser ? "http://127.0.0.1:8000" : "");
export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
  }
}
export async function api<T>(
  path: string,
  options: RequestInit = {},
  csrf?: string,
): Promise<T> {
  const response = await fetch(`${API}/v1${path}`, {
    ...options,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      "X-Lattice-Client": "web",
      ...(csrf ? { "X-CSRF-Token": csrf } : {}),
      ...options.headers,
    },
  });
  const body = await response.json();
  if (!response.ok)
    throw new ApiError(
      response.status,
      body.error?.code || "REQUEST_FAILED",
      body.error?.message || "Request failed",
    );
  return body as T;
}
export type Session = {
  csrf_token: string;
  profile: {
    id: string;
    display_name: string;
    email: string;
    preferences: Preferences;
  };
  workspaces: { id: string; name: string }[];
};
export type Preferences = {
  theme?: "dark" | "light";
  density?: "Comfortable" | "Compact";
  reduced_motion?: boolean;
  language?: string;
};
export type Job = components["schemas"]["JobView"];
export type ResearchRequest = components["schemas"]["ResearchRequest"];
export type Investigation = {
  id: string;
  title: string;
  saved: boolean;
  created_at: string;
  job: Job;
};
export type ResearchEvent = components["schemas"]["EventView"];
export type StoredFile = {
  id: string;
  filename: string;
  mime_type: string;
  size_bytes: number;
  expires_at: string;
  state: string;
};
export type Evidence = {
  id: string;
  content: string;
  content_hash: string;
  source_id: string;
  provenance: { file_id?: string };
  verification_status: string;
  retrieved_at: string;
};
export type Connector = {
  id: string;
  availability: string;
  operations: string[];
  limitations: string[];
};
export const finished = (status?: string) =>
  !!status &&
  ["completed", "partially_completed", "failed", "cancelled"].includes(status);

export function uploadFile(
  file: File,
  workspace: string,
  csrf: string,
  progress: (value: number) => void,
): Promise<StoredFile> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API}/v1/files`);
    xhr.withCredentials = true;
    xhr.timeout = 60000;
    xhr.setRequestHeader("X-Lattice-Client", "web");
    xhr.setRequestHeader("X-CSRF-Token", csrf);
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) progress(Math.round((e.loaded / e.total) * 100));
    };
    xhr.onerror = () =>
      reject(new Error("Upload connection failed; retry when connected"));
    xhr.ontimeout = () =>
      reject(new Error("Upload timed out; check your files before retrying"));
    xhr.onload = () => {
      try {
        const body = JSON.parse(xhr.responseText);
        if (xhr.status < 200 || xhr.status >= 300)
          reject(new Error(body.error?.message || "Upload failed"));
        else resolve(body);
      } catch {
        reject(new Error("Upload response could not be read"));
      }
    };
    const data = new FormData();
    data.append("workspace_id", workspace);
    data.append("file", file);
    xhr.send(data);
  });
}
