"use client";

import { Alert, Button, Card, Col, Container, Row } from "react-bootstrap";
import { UploadFileModal } from "@/features/upload-file/ui/UploadFileModal";
import { FilesTable } from "@/widgets/files-table/FilesTable";
import { AlertsTable } from "@/widgets/alerts-table/AlertsTable";
import { useFilesPage } from "./model/useFilesPage";

export function FilesPage() {
  const {
    files, alerts, refresh, showUploadModal,
    openUploadModal, closeUploadModal, onUploaded,
  } = useFilesPage();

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
                  <Button variant="outline-secondary" onClick={() => void refresh()}>
                    Обновить
                  </Button>
                  <Button variant="primary" onClick={openUploadModal}>
                    Добавить файл
                  </Button>
                </div>
              </div>
            </Card.Body>
          </Card>

          {files.errorMessage ? (
            <Alert variant="danger" className="shadow-sm">
              {files.errorMessage}
            </Alert>
          ) : null}

          <FilesTable files={files.items} isLoading={files.isLoading} pagination={files.pagination} />
          {alerts.errorMessage ? (
            <Alert variant="danger" className="shadow-sm">{alerts.errorMessage}</Alert>
          ) : null}
          <AlertsTable alerts={alerts.items} isLoading={alerts.isLoading} pagination={alerts.pagination} />
        </Col>
      </Row>
      <UploadFileModal
        show={showUploadModal}
        onClose={closeUploadModal}
        onUploaded={onUploaded}
      />
    </Container>
  );
}
