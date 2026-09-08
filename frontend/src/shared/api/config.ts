export const apiConfig = {
  baseUrl: "http://localhost:8000",
};

export function apiUrl(path: string): string {
  return `${apiConfig.baseUrl}${path}`;
}
