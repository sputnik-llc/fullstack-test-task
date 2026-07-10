import { FormEvent, useState } from "react";

import { uploadFile } from "@/lib/api";

type Options = {
  onUploaded: () => void | Promise<void>;
};

export function useFileUpload({ onUploaded }: Options) {
  const [title, setTitle] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function reset() {
    setTitle("");
    setSelectedFile(null);
  }

  async function submit(event: FormEvent<HTMLFormElement>): Promise<boolean> {
    event.preventDefault();

    if (!title.trim() || !selectedFile) {
      setError("Укажите название и выберите файл");
      return false;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      await uploadFile(title.trim(), selectedFile);
      reset();
      await onUploaded();
      return true;
    } catch (e) {
      setError(e instanceof Error ? e.message : "Произошла ошибка");
      return false;
    } finally {
      setIsSubmitting(false);
    }
  }

  return {
    title,
    setTitle,
    selectedFile,
    setSelectedFile,
    isSubmitting,
    error,
    submit,
  };
}
