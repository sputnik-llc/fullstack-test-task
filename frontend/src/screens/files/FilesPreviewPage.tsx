"use client";

import { useState } from "react";
import { Button, ButtonGroup, Card, Col, Container, Row } from "react-bootstrap";
import { FilesTable } from "@/widgets/files-table/FilesTable";
import { AlertsTable } from "@/widgets/alerts-table/AlertsTable";
import { previewAlerts, previewFiles } from "./model/preview-data";

export function FilesPreviewPage() {
  const [view, setView] = useState<"data" | "empty" | "loading">("data");

  const [page, setPage] = useState(1);
  const pageSize = 5;

  return (
    <Container fluid className="py-4 px-4 bg-light min-vh-100">
      <Row className="justify-content-center">
        <Col xxl={10} xl={11}>
          <Card className="shadow-sm border-0 mb-4">
            <Card.Body className="p-4">
              <h1 className="h3">Предпросмотр файлов и алертов</h1>
              <p className="text-secondary">Демонстрационные данные. Скачивание отключено.</p>
              <ButtonGroup aria-label="Состояние таблиц">
                <Button variant={view === "data" ? "primary" : "outline-primary"} onClick={() => { setView("data"); setPage(1); }}>Примеры</Button>
                <Button variant={view === "empty" ? "primary" : "outline-primary"} onClick={() => { setView("empty"); setPage(1); }}>Пустые списки</Button>
                <Button variant={view === "loading" ? "primary" : "outline-primary"} onClick={() => { setView("loading"); setPage(1); }}>Загрузка</Button>
              </ButtonGroup>
            </Card.Body>
          </Card>
          <FilesTable files={view === "data" ? previewFiles.slice((page - 1) * pageSize, page * pageSize) : []} isLoading={view === "loading"} downloadsEnabled={false} pagination={{ page, hasNext: view === "data" && page * pageSize < previewFiles.length, onNext: () => setPage(page + 1), onPrevious: () => setPage(page - 1) }} />
          <AlertsTable alerts={view === "data" ? previewAlerts : []} isLoading={view === "loading"} />
        </Col>
      </Row>
    </Container>
  );
}
