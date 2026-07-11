"use client";

import { FormEvent, useState } from "react";
import { uploadFile } from "../api/files";

type Options = {
  onSuccess: () => Promise<void> | void;
  onError: (message: string) => void;
};

export function useFileUpload({ onSuccess, onError }: Options) {
  const [showModal, setShowModal] = useState(false);
  const [title, setTitle] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  function resetForm() {
    setTitle("");
    setSelectedFile(null);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!title.trim() || !selectedFile) {
      onError("Укажите название и выберите файл");
      return;
    }
    setIsSubmitting(true);
    try {
      await uploadFile(title.trim(), selectedFile);
      setShowModal(false);
      resetForm();
      await onSuccess();
    } catch (error) {
      onError(error instanceof Error ? error.message : "Произошла ошибка");
    } finally {
      setIsSubmitting(false);
    }
  }

  return {
    showModal,
    setShowModal,
    title,
    setTitle,
    selectedFile,
    setSelectedFile,
    isSubmitting,
    handleSubmit,
  };
}
