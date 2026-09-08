import { useState } from "react";
import { uploadFile } from "../api/upload-file.api";

export function useUploadFile() {
  const [title, setTitle] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  async function submit(): Promise<boolean> {
    if (!title.trim() || !selectedFile) {
      setErrorMessage("Укажите название и выберите файл");
      return false;
    }

    setIsSubmitting(true);
    setErrorMessage(null);
    try {
      await uploadFile(title.trim(), selectedFile);
      setTitle("");
      setSelectedFile(null);
      return true;
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Произошла ошибка");
      return false;
    } finally {
      setIsSubmitting(false);
    }
  }

  return { title, setTitle, setSelectedFile, isSubmitting, errorMessage, submit };
}
