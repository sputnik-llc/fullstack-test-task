"use client";

import { FormEvent, useEffect, useState } from "react";
import { Alert, Button, Form, Modal, Spinner } from "react-bootstrap";
import { ApiError } from "@/shared/api/client";
import { updateFileTitle } from "@/features/files/api";
import type { FileItem } from "@/features/files/types";

type Props = {
  show: boolean;
  file: FileItem | null;
  onClose: () => void;
  onSubmitted: () => void;
};

export function EditFileModal({ show, file, onClose, onSubmitted }: Props) {
  const [title, setTitle] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setTitle(file?.title ?? "");
    setError(null);
  }, [file, show]);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!file || !title.trim()) return;
    setIsSubmitting(true);
    setError(null);
    try {
      await updateFileTitle(file.id, title.trim());
      onSubmitted();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Не удалось сохранить");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal show={show} onHide={onClose} centered>
      <Form onSubmit={handleSubmit}>
        <Modal.Header closeButton>
          <Modal.Title>Изменить название</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {error ? <Alert variant="danger">{error}</Alert> : null}
          <Form.Group>
            <Form.Label>Название</Form.Label>
            <Form.Control value={title} onChange={(event) => setTitle(event.target.value)} />
          </Form.Group>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={onClose} disabled={isSubmitting}>
            Отмена
          </Button>
          <Button type="submit" variant="primary" disabled={isSubmitting}>
            {isSubmitting ? (
              <>
                <Spinner as="span" size="sm" animation="border" /> Сохранение…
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
