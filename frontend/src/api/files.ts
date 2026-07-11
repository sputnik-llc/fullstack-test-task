import { FileItem } from "../types/api";
import { httpGet, httpPostForm } from "./http";

export function fetchFiles(): Promise<FileItem[]> {
  return httpGet<FileItem[]>("/files");
}

export function uploadFile(title: string, file: File): Promise<FileItem> {
  const formData = new FormData();
  formData.append("title", title);
  formData.append("file", file);
  return httpPostForm<FileItem>("/files", formData);
}
