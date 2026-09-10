"use client";

import { type FormEvent, useState } from "react";
import { Button, Form, Modal } from "react-bootstrap";

type Props = {
  show: boolean;
  onHide: () => void;
  onSubmit: (title: string, file: File) => Promise<void>;
};

export function UploadFileModal({ show, onHide, onSubmit }: Props) {
  const [title, setTitle] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  function close() {
    setTitle("");
    setFile(null);
    setValidationError(null);
    onHide();
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!title.trim() || !file) {
      setValidationError("Укажите название и выберите файл");
      return;
    }

    setIsSubmitting(true);
    setValidationError(null);

    try {
      await onSubmit(title.trim(), file);
      close();
    } catch {
      // Текст ошибки показывает страница: он приходит из состояния хука.
      // Модалку не закрываем, чтобы можно было поправить ввод.
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <Modal show={show} onHide={close} centered>
      <Form onSubmit={handleSubmit}>
        <Modal.Header closeButton>
          <Modal.Title>Добавить файл</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {validationError ? (
            <div className="text-danger mb-3">{validationError}</div>
          ) : null}
          <Form.Group className="mb-3">
            <Form.Label>Название</Form.Label>
            <Form.Control
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Например, Договор с подрядчиком"
            />
          </Form.Group>
          <Form.Group>
            <Form.Label>Файл</Form.Label>
            <Form.Control
              type="file"
              onChange={(event) =>
                setFile((event.target as HTMLInputElement).files?.[0] ?? null)
              }
            />
          </Form.Group>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={close}>
            Отмена
          </Button>
          <Button type="submit" variant="primary" disabled={isSubmitting}>
            {isSubmitting ? "Загрузка..." : "Сохранить"}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}
