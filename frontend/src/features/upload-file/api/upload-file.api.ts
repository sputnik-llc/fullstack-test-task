import type { FileItem } from "@/entities/file/model/types";
import { ApiError, apiRequest } from "@/shared/api/http";

export async function uploadFile(title: string, file: File): Promise<FileItem> {
  const body = new FormData();
  body.append("title", title);
  body.append("file", file);

  try {
    return await apiRequest<FileItem>("/files", {
      method: "POST",
      body,
      errorMessage: "Не удалось загрузить файл",
    });
  } catch (error) {
    if (error instanceof ApiError && error.status === 409 && error.code === "file_already_exists") {
      throw new ApiError("Такой файл уже загружен", error.status, error.code);
    }
    throw error;
  }
}
