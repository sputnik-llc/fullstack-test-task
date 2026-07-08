"use client";

import { useState } from "react";
import { Alert, Badge, Button, Card, Col, Container, Row } from "react-bootstrap";

import { AlertsTable } from "@/features/alerts/components/AlertsTable";
import { useAlerts } from "@/features/alerts/hooks";
import { EditFileModal } from "@/features/files/components/EditFileModal";
import { FilesTable } from "@/features/files/components/FilesTable";
import { UploadFileModal } from "@/features/files/components/UploadFileModal";
import { deleteFile } from "@/features/files/api";
import { useFiles } from "@/features/files/hooks";
import type { FileItem } from "@/features/files/types";

export default function Page() {
  const { files, isLoading: filesLoading, error: filesError, reload: reloadFiles } = useFiles();
  const { alerts, isLoading: alertsLoading, error: alertsError, reload: reloadAlerts } =
    useAlerts();

  const [showUpload, setShowUpload] = useState(false);
  const [editing, setEditing] = useState<FileItem | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const error = actionError ?? filesError ?? alertsError;

  const handleDelete = async (file: FileItem) => {
    if (!window.confirm(`Удалить файл «${file.title}»?`)) return;
    try {
      await deleteFile(file.id);
      await Promise.all([reloadFiles(), reloadAlerts()]);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Не удалось удалить файл");
    }
  };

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
                    Загрузка файлов, просмотр статусов обработки и ленты алертов.
                  </p>
                </div>
                <div className="d-flex gap-2">
                  <Button
                    variant="outline-secondary"
                    onClick={() => {
                      void reloadFiles();
                      void reloadAlerts();
                    }}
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

          {error ? (
            <Alert variant="danger" className="shadow-sm">
              {error}
            </Alert>
          ) : null}

          <Card className="shadow-sm border-0 mb-4">
            <Card.Header className="bg-white border-0 pt-4 px-4">
              <div className="d-flex justify-content-between align-items-center">
                <h2 className="h5 mb-0">Файлы</h2>
                <Badge bg="secondary">{files.length}</Badge>
              </div>
            </Card.Header>
            <Card.Body className="px-4 pb-4">
              <FilesTable
                files={files}
                isLoading={filesLoading}
                onEdit={setEditing}
                onDelete={(file) => void handleDelete(file)}
              />
            </Card.Body>
          </Card>

          <Card className="shadow-sm border-0">
            <Card.Header className="bg-white border-0 pt-4 px-4">
              <div className="d-flex justify-content-between align-items-center">
                <h2 className="h5 mb-0">Алерты</h2>
                <Badge bg="secondary">{alerts.length}</Badge>
              </div>
            </Card.Header>
            <Card.Body className="px-4 pb-4">
              <AlertsTable alerts={alerts} isLoading={alertsLoading} />
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <UploadFileModal
        show={showUpload}
        onClose={() => setShowUpload(false)}
        onSubmitted={() => {
          setShowUpload(false);
          void reloadFiles();
          void reloadAlerts();
        }}
      />
      <EditFileModal
        show={editing !== null}
        file={editing}
        onClose={() => setEditing(null)}
        onSubmitted={() => {
          setEditing(null);
          void reloadFiles();
        }}
      />
    </Container>
  );
}
