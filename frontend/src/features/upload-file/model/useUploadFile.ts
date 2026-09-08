import { useRef, useState } from "react";
import { uploadFile } from "../api/upload-file.api";

export function useUploadFile() {
  const [title, setTitle] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const submitting = useRef(false);

  async function submit(): Promise<boolean> {
    if (submitting.current) return false;
    if (!title.trim() || !selectedFile) {
      setErrorMessage("Укажите название и выберите файл");
      return false;
    }

    submitting.current = true;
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
      submitting.current = false;
      setIsSubmitting(false);
    }
  }

  return { title, setTitle, setSelectedFile, isSubmitting, errorMessage, submit };
}
