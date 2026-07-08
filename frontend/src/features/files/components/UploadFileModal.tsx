"use client";

import { FormEvent, useState } from "react";
import { Alert, Button, Form, Modal, Spinner } from "react-bootstrap";
import { ApiError } from "@/shared/api/client";
import { createFile } from "@/features/files/api";

type Props = {
  show: boolean;
  onClose: () => void;
  onSubmitted: () => void;
};

export function UploadFileModal({ show, onClose, onSubmitted }: Props) {
  const [title, setTitle] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const reset = () => {
    setTitle("");
    setSelectedFile(null);
    setError(null);
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!title.trim() || !selectedFile) {
      setError("Укажите название и выберите файл");
      return;
    }
    setIsSubmitting(true);
    setError(null);
    try {
      await createFile(title.trim(), selectedFile);
      reset();
      onSubmitted();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Не удалось загрузить файл");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal show={show} onHide={onClose} centered>
      <Form onSubmit={handleSubmit}>
        <Modal.Header closeButton>
          <Modal.Title>Добавить файл</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {error ? <Alert variant="danger">{error}</Alert> : null}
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
                setSelectedFile((event.target as HTMLInputElement).files?.[0] ?? null)
              }
            />
          </Form.Group>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={onClose} disabled={isSubmitting}>
            Отмена
          </Button>
          <Button type="submit" variant="primary" disabled={isSubmitting}>
            {isSubmitting ? (
              <>
                <Spinner as="span" size="sm" animation="border" /> Загрузка…
              </>
            ) : (
              "Сохранить"
            )}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}
