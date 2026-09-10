"use client";

import { type FormEvent, useEffect, useState } from "react";
import { Button, Form, Modal } from "react-bootstrap";

import type { FileItem } from "@/api/types";

type Props = {
  /** null - модалка закрыта. Файл здесь же задаёт начальное значение поля. */
  file: FileItem | null;
  onHide: () => void;
  onSubmit: (id: string, title: string) => Promise<void>;
};

export function RenameFileModal({ file, onHide, onSubmit }: Props) {
  const [title, setTitle] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Поле заполняем текущим названием при каждом открытии на другом файле.
  useEffect(() => {
    setTitle(file?.title ?? "");
  }, [file]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || !title.trim()) {
      return;
    }

    setIsSubmitting(true);
    try {
      await onSubmit(file.id, title.trim());
      onHide();
    } catch {
      // Сообщение показывает страница, модалку оставляем открытой.
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <Modal show={file !== null} onHide={onHide} centered>
      <Form onSubmit={handleSubmit}>
        <Modal.Header closeButton>
          <Modal.Title>Переименовать файл</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Form.Group>
            <Form.Label>Название</Form.Label>
            <Form.Control
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              autoFocus
            />
          </Form.Group>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={onHide}>
            Отмена
          </Button>
          <Button
            type="submit"
            variant="primary"
            disabled={isSubmitting || !title.trim()}
          >
            {isSubmitting ? "Сохранение..." : "Сохранить"}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}
