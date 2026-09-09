"use client";

import { Badge, Button, Card, Spinner, Table } from "react-bootstrap";
import { getFileDownloadUrl } from "@/entities/file/api/files.api";
import type { FileItem } from "@/entities/file/model/types";
import { FileScanStatusBadge, FileStatusBadge } from "@/entities/file/ui/FileStatusBadge";
import { formatScanDetails } from "@/entities/file/lib/scan";
import { formatDate } from "@/shared/lib/date";
import { formatSize } from "@/shared/lib/file-size";

type Props = {
  files: FileItem[];
  isLoading: boolean;
  downloadsEnabled?: boolean;
  pagination?: {
    page: number;
    hasNext: boolean;
    onNext: () => void;
    onPrevious: () => void;
  };
};

export function FilesTable({ files, isLoading, downloadsEnabled = true, pagination }: Props) {
  return (
    <Card className="shadow-sm border-0 mb-4">
      <Card.Header className="bg-white border-0 pt-4 px-4">
        <div className="d-flex justify-content-between align-items-center">
          <h2 className="h5 mb-0">Файлы</h2>
          <Badge bg="secondary">{pagination ? "На странице: " : ""}{files.length}</Badge>
        </div>
      </Card.Header>
      <Card.Body className="px-4 pb-4">
        {isLoading ? (
          <div className="d-flex justify-content-center py-5">
            <Spinner animation="border" />
          </div>
        ) : (
          <div className="table-responsive">
            <Table hover bordered className="align-middle mb-0">
              <thead className="table-light">
                <tr>
                  <th>Название</th>
                  <th>Файл</th>
                  <th>MIME</th>
                  <th>Размер</th>
                  <th>Статус</th>
                  <th>Проверка</th>
                  <th>Создан</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {files.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="text-center py-4 text-secondary">
                      {pagination && pagination.page > 1 ? "На этой странице нет файлов" : "Файлы пока не загружены"}
                    </td>
                  </tr>
                ) : (
                  files.map((file) => (
                    <tr key={file.id}>
                      <td>
                        <div className="fw-semibold">{file.title}</div>
                        <div className="small text-secondary">{file.id}</div>
                      </td>
                      <td>{file.original_name}</td>
                      <td>{file.mime_type}</td>
                      <td>{formatSize(file.size)}</td>
                      <td>
                        <FileStatusBadge status={file.processing_status} />
                      </td>
                      <td>
                        <div className="d-flex flex-column gap-1">
                          <FileScanStatusBadge status={file.scan_status} requiresAttention={file.requires_attention} />
                          <span className="small text-secondary">
                            {formatScanDetails(file)}
                          </span>
                        </div>
                      </td>
                      <td>{formatDate(file.created_at)}</td>
                      <td className="text-nowrap">
                        <Button
                          as="a"
                          href={downloadsEnabled ? getFileDownloadUrl(file.id) : undefined}
                          disabled={!downloadsEnabled}
                          variant="outline-primary"
                          size="sm"
                        >
                          Скачать
                        </Button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </Table>
          </div>
        )}
      </Card.Body>
      {pagination ? (
        <Card.Footer className="bg-white border-0 px-4 pb-4">
          <nav aria-label="Страницы файлов" className="d-flex align-items-center justify-content-between gap-3">
            <Button variant="outline-secondary" disabled={isLoading || pagination.page === 1} onClick={pagination.onPrevious}>
              Назад
            </Button>
            <span aria-live="polite">Страница {pagination.page}</span>
            <Button variant="outline-secondary" disabled={isLoading || !pagination.hasNext} onClick={pagination.onNext}>
              Далее
            </Button>
          </nav>
        </Card.Footer>
      ) : null}
    </Card>

  );
}
