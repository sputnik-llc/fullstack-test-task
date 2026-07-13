"use client";

import type { FormEvent } from "react";
import { useState } from "react";
import { Alert, Button, Card, Col, Container, Row } from "react-bootstrap";

import { FilesTable } from "../components/FilesTable";
import { AlertsTable } from "../components/AlertsTable";
import { UploadFileModal } from "../components/UploadFileModal";

import { useFileDashboard } from "../hooks/useFileDashboard";

export default function Page() {
  const {
    files,
    alerts,
    isLoading,
    isSubmitting,
    errorMessage,
    loadData,
    submitFile,
  } = useFileDashboard();
  const [showModal, setShowModal] = useState(false);
  const [title, setTitle] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const success = await submitFile(title, selectedFile);
    if (!success) {
      return;
    }

    setShowModal(false);
    setTitle("");
    setSelectedFile(null);
  }

  return (
    <Container fluid className="py-4 px-4 bg-light min-vh-100">
      <Row className="justify-content-center">
        <Col xxl={10} xl={11}>
          <Card className="shadow-sm border-0 mb-4">
            <Card.Body className="p-4">
              <div className="d-flex justify-content-between align-items-start gap-3 flex-wrap">
                <div>
                  <h1 className="h3 mb-2">Управление файлами</h1>
                  <p className="text-secondary mb-0">
                    Загрузка файлов, просмотр статусов обработки и ленты
                    алертов.
                  </p>
                </div>
                <div className="d-flex gap-2">
                  <Button
                    variant="outline-secondary"
                    onClick={() => void loadData()}
                  >
                    Обновить
                  </Button>
                  <Button variant="primary" onClick={() => setShowModal(true)}>
                    Добавить файл
                  </Button>
                </div>
              </div>
            </Card.Body>
          </Card>

          {errorMessage ? (
            <Alert variant="danger" className="shadow-sm">
              {errorMessage}
            </Alert>
          ) : null}

          <FilesTable files={files} isLoading={isLoading} />

          <AlertsTable alerts={alerts} isLoading={isLoading} />
        </Col>
      </Row>

      <UploadFileModal
        show={showModal}
        title={title}
        selectedFile={selectedFile}
        isSubmitting={isSubmitting}
        onClose={() => setShowModal(false)}
        onTitleChange={setTitle}
        onFileChange={setSelectedFile}
        onSubmit={handleSubmit}
      />
    </Container>
  );
}
