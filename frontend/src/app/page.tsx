"use client";

import { useState } from "react";
import { Alert, Button, Card, Col, Container, Row } from "react-bootstrap";

import type { FileItem } from "@/api/types";
import { AlertsTable } from "@/components/AlertsTable";
import { DeleteFileDialog } from "@/components/DeleteFileDialog";
import { FilesTable } from "@/components/FilesTable";
import { RenameFileModal } from "@/components/RenameFileModal";
import { SectionCard } from "@/components/SectionCard";
import { UploadFileModal } from "@/components/UploadFileModal";
import { useAlerts } from "@/hooks/useAlerts";
import { useFiles } from "@/hooks/useFiles";

export default function Page() {
  const files = useFiles();
  const alerts = useAlerts({ pollWhile: files.isProcessing });

  const [showUpload, setShowUpload] = useState(false);
  const [fileToRename, setFileToRename] = useState<FileItem | null>(null);
  const [fileToDelete, setFileToDelete] = useState<FileItem | null>(null);

  const errorMessage = files.error ?? alerts.error;
  const isLoading = files.isLoading || alerts.isLoading;

  async function refreshAll() {
    await Promise.all([files.refresh(), alerts.refresh()]);
  }

  async function handleUpload(title: string, file: File) {
    await files.upload(title, file);
    await alerts.refresh();
  }

  async function handleDelete(id: string) {
    await files.remove(id);
    await alerts.refresh();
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
                    onClick={() => void refreshAll()}
                  >
                    Обновить
                  </Button>
                  <Button variant="primary" onClick={() => setShowUpload(true)}>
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

          <SectionCard
            title="Файлы"
            count={files.files.length}
            isLoading={isLoading}
            className="mb-4"
          >
            <FilesTable
              files={files.files}
              onRename={setFileToRename}
              onDelete={setFileToDelete}
            />
          </SectionCard>

          <SectionCard
            title="Алерты"
            count={alerts.alerts.length}
            isLoading={isLoading}
          >
            <AlertsTable alerts={alerts.alerts} />
          </SectionCard>
        </Col>
      </Row>

      <UploadFileModal
        show={showUpload}
        onHide={() => setShowUpload(false)}
        onSubmit={handleUpload}
      />

      <RenameFileModal
        file={fileToRename}
        onHide={() => setFileToRename(null)}
        onSubmit={files.rename}
      />

      <DeleteFileDialog
        file={fileToDelete}
        onHide={() => setFileToDelete(null)}
        onConfirm={handleDelete}
      />
    </Container>
  );
}
