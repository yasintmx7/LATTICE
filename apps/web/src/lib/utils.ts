import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
export function detectInputs(value: string) {
  const types = new Set<string>();
  if (/https?:\/\/\S+/i.test(value)) types.add("URL");
  if (/\b0x[a-fA-F0-9]{40}\b/.test(value)) types.add("Wallet / contract");
  if (/@[\w.]+/.test(value)) types.add("Username");
  if (value.trim())
    types.add(types.size ? "Combined text" : "Natural language");
  return [...types];
}
export function downloadFile(name: string, value: string, type: string) {
  const url = URL.createObjectURL(new Blob([value], { type }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export function csvCell(value: string) {
  const safe = /^[=+\-@\t\r\n]/.test(value) ? `'${value}` : value;
  return `"${safe.replaceAll('"', '""')}"`;
}
