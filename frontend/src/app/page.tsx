"use client";

import {FormEvent, useEffect, useState} from "react";
import {Alert, Col, Container, Row} from "react-bootstrap";
import CustomModal from "../components/modal";
import CardFileManagement from "../components/cardFileManagement";
import CardFiles from "../components/cardFiles";
import CardAlerts from "../components/cardAlerts";

export type FileItem = {
  id: string;
  title: string;
  original_name: string;
  mime_type: string;
  size: number;
  processing_status: string;
  scan_status: string | null;
  scan_details: string | null;
  metadata_json: Record<string, unknown> | null;
  requires_attention: boolean;
  created_at: string;
  updated_at: string;
};

export type AlertItem = {
  id: number;
  file_id: string;
  level: string;
  message: string;
  created_at: string;
};


export default function Page() {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showModal, setShowModal] = useState(false);
  const [title, setTitle] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  async function loadData() {
    setIsLoading(true);
    setErrorMessage(null);

    try {
      const [filesResponse, alertsResponse] = await Promise.all([
        fetch(`http://localhost:8000/files`, { cache: "no-store" }),
        fetch(`http://localhost:8000/alerts`, { cache: "no-store" }),
      ]);

      if (!filesResponse.ok || !alertsResponse.ok) {
        throw new Error("Не удалось загрузить данные");
      }

      const [filesData, alertsData] = await Promise.all([
        filesResponse.json() as Promise<FileItem[]>,
        alertsResponse.json() as Promise<AlertItem[]>,
      ]);

      setFiles(filesData);
      setAlerts(alertsData);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Произошла ошибка");
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    void loadData();
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!title.trim() || !selectedFile) {
      setErrorMessage("Укажите название и выберите файл");
      return;
    }

    setIsSubmitting(true);
    setErrorMessage(null);

    const formData = new FormData();
    formData.append("title", title.trim());
    formData.append("file", selectedFile);

    try {
      const response = await fetch(`http://localhost:8000/files`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error("Не удалось загрузить файл");
      }

      setShowModal(false);
      setTitle("");
      setSelectedFile(null);
      await loadData();
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Произошла ошибка");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <Container fluid className="py-4 px-4 bg-light min-vh-100">
      <Row className="justify-content-center">
        <Col xxl={10} xl={11}>

          <CardFileManagement loadData={loadData} setShowModal={setShowModal} />

          {errorMessage ? (
            <Alert variant="danger" className="shadow-sm">
              {errorMessage}
            </Alert>
          ) : null}

          <CardFiles files={files} isLoading={isLoading} />

          <CardAlerts alerts={alerts} isLoading={isLoading} />
        </Col>
      </Row>

      <CustomModal show={showModal} onHide={setShowModal} handleSubmit={handleSubmit} title={title} setTitle={setTitle} setSelectedFile={setSelectedFile} setShowModal={setShowModal} isSubmitting={isSubmitting} />

    </Container>
  );
}
