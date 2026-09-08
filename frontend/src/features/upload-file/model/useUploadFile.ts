import { useState } from "react";
import { uploadFile } from "../api/upload-file.api";

export function useUploadFile(
  setErrorMessage: (message: string | null) => void,
  onUploaded: () => Promise<void>,
) {
  const [title, setTitle] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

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
      await onUploaded();
      return true;
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Произошла ошибка");
      return false;
    } finally {
      setIsSubmitting(false);
    }
  }

  return { title, setTitle, setSelectedFile, isSubmitting, submit };
}
