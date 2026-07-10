import { FormEvent, useState } from "react";
import { uploadFile } from "@/lib/api/files";

type UseUploadFileOptions = {
  onUploaded: () => Promise<void> | void;
  onError: (message: string | null) => void;
};

export function useUploadFile({ onUploaded, onError }: UseUploadFileOptions) {
  const [showModal, setShowModal] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [title, setTitle] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  function openModal() {
    setShowModal(true);
  }

  function closeModal() {
    setShowModal(false);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!title.trim() || !selectedFile) {
      onError("Укажите название и выберите файл");
      return;
    }

    setIsSubmitting(true);
    onError(null);

    try {
      await uploadFile(title.trim(), selectedFile);
      setShowModal(false);
      setTitle("");
      setSelectedFile(null);
      await onUploaded();
    } catch (error) {
      onError(error instanceof Error ? error.message : "Произошла ошибка");
    } finally {
      setIsSubmitting(false);
    }
  }

  return {
    showModal,
    isSubmitting,
    title,
    setTitle,
    selectedFile,
    setSelectedFile,
    openModal,
    closeModal,
    handleSubmit,
  };
}
