"use client";

import { useState } from "react";
import { Button, Modal } from "react-bootstrap";

import type { FileItem } from "@/api/types";

type Props = {
  /** null - диалог закрыт. */
  file: FileItem | null;
  onHide: () => void;
  onConfirm: (id: string) => Promise<void>;
};

export function DeleteFileDialog({ file, onHide, onConfirm }: Props) {
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleConfirm() {
    if (!file) {
      return;
    }

    setIsSubmitting(true);
    try {
      await onConfirm(file.id);
      onHide();
    } catch {
      // Сообщение показывает страница, диалог оставляем открытым.
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <Modal show={file !== null} onHide={onHide} centered>
      <Modal.Header closeButton>
        <Modal.Title>Удалить файл</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <p className="mb-1">
          Файл <strong>{file?.title}</strong> будет удалён вместе со своими
          алертами.
        </p>
        <p className="text-secondary small mb-0">Действие необратимо.</p>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="outline-secondary" onClick={onHide}>
          Отмена
        </Button>
        <Button
          variant="danger"
          onClick={() => void handleConfirm()}
          disabled={isSubmitting}
        >
          {isSubmitting ? "Удаление..." : "Удалить"}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}
