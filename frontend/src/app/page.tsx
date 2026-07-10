"use client";

import { useEffect, useState } from "react";
import { Alert, Button, Card, Col, Container, Row } from "react-bootstrap";

import { AlertTable } from "@/components/AlertTable";
import { FileTable } from "@/components/FileTable";
import { UploadModal } from "@/components/UploadModal";
import { useAlerts } from "@/hooks/useAlerts";
import { useFiles } from "@/hooks/useFiles";

export default function Page() {
  const { files, total: filesTotal, isLoading: filesLoading, error: filesError, load: loadFiles, upload } = useFiles();
  const { alerts, total: alertsTotal, isLoading: alertsLoading, error: alertsError, load: loadAlerts } = useAlerts();

  const [showModal, setShowModal] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    void loadFiles();
    void loadAlerts();
  }, []);

  const handleRefresh = () => {
    void loadFiles();
    void loadAlerts();
  };

  const handleUpload = async (title: string, file: File) => {
    setIsSubmitting(true);
    try {
      await upload(title, file);
    } finally {
      setIsSubmitting(false);
    }
  };

  const error = filesError ?? alertsError;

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
                  <Button variant="outline-secondary" onClick={handleRefresh}>
                    Обновить
                  </Button>
                  <Button variant="primary" onClick={() => setShowModal(true)}>
                    Добавить файл
                  </Button>
                </div>
              </div>
            </Card.Body>
          </Card>

          {error && (
            <Alert variant="danger" className="shadow-sm">
              {error}
            </Alert>
          )}

          <FileTable files={files} total={filesTotal} isLoading={filesLoading} />
          <AlertTable alerts={alerts} total={alertsTotal} isLoading={alertsLoading} />
        </Col>
      </Row>

      <UploadModal
        show={showModal}
        onHide={() => setShowModal(false)}
        onSubmit={handleUpload}
        isSubmitting={isSubmitting}
      />
    </Container>
  );
}
