"use client";

import { Alert, Col, Container, Row } from "react-bootstrap";
import { AlertsTable } from "../components/AlertsTable";
import { DashboardHeader } from "../components/DashboardHeader";
import { FilesTable } from "../components/FilesTable";
import { UploadDialog } from "../components/UploadDialog";
import { useDashboardData } from "../hooks/useDashboardData";
import { useFileUpload } from "../hooks/useFileUpload";

export default function Page() {
  const {
    files,
    alerts,
    isLoading,
    isRefreshing,
    errorMessage,
    setErrorMessage,
    loadData,
    needsPolling,
  } = useDashboardData();

  const upload = useFileUpload({
    // Silent refresh: keep current table, then polling picks up processed state.
    onSuccess: () => loadData({ silent: true }),
    onError: setErrorMessage,
  });

  return (
    <Container fluid className="py-4 px-4 bg-light min-vh-100">
      <Row className="justify-content-center">
        <Col xxl={10} xl={11}>
          <DashboardHeader
            onRefresh={() => void loadData({ silent: true })}
            onAdd={() => upload.setShowModal(true)}
            isRefreshing={isRefreshing}
            isPolling={needsPolling}
          />

          {errorMessage ? (
            <Alert variant="danger" className="shadow-sm">
              {errorMessage}
            </Alert>
          ) : null}

          <FilesTable files={files} isLoading={isLoading} />
          <AlertsTable alerts={alerts} isLoading={isLoading} />
        </Col>
      </Row>

      <UploadDialog
        show={upload.showModal}
        title={upload.title}
        isSubmitting={upload.isSubmitting}
        onHide={() => upload.setShowModal(false)}
        onTitleChange={upload.setTitle}
        onFileChange={upload.setSelectedFile}
        onSubmit={upload.handleSubmit}
      />
    </Container>
  );
}
