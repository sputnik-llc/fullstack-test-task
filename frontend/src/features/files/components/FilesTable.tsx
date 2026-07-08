"use client";

import { Badge, Button, Spinner, Table } from "react-bootstrap";
import { formatDate, formatMetadata, formatSize } from "@/shared/lib/format";
import { processingVariant } from "@/shared/lib/badges";
import { downloadUrl } from "@/features/files/api";
import type { FileItem } from "@/features/files/types";

type Props = {
  files: FileItem[];
  isLoading: boolean;
  onEdit: (file: FileItem) => void;
  onDelete: (file: FileItem) => void;
};

export function FilesTable({ files, isLoading, onEdit, onDelete }: Props) {
  if (isLoading && files.length === 0) {
    return (
      <div className="d-flex justify-content-center py-5">
        <Spinner animation="border" />
      </div>
    );
  }

  return (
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
            <th>Метаданные</th>
            <th>Создан</th>
            <th aria-label="Действия" />
          </tr>
        </thead>
        <tbody>
          {files.length === 0 ? (
            <tr>
              <td colSpan={9} className="text-center py-4 text-secondary">
                Файлы пока не загружены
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
                  <Badge bg={processingVariant(file.processing_status)}>
                    {file.processing_status}
                  </Badge>
                </td>
                <td>
                  <div className="d-flex flex-column gap-1">
                    <Badge bg={file.requires_attention ? "warning" : "success"}>
                      {file.scan_status ?? "pending"}
                    </Badge>
                    <span className="small text-secondary">
                      {file.scan_details ?? "Ожидает обработки"}
                    </span>
                  </div>
                </td>
                <td className="small text-secondary">{formatMetadata(file.metadata_json)}</td>
                <td>{formatDate(file.created_at)}</td>
                <td className="text-nowrap">
                  <Button
                    as="a"
                    href={downloadUrl(file.id)}
                    variant="outline-primary"
                    size="sm"
                    className="me-1"
                  >
                    Скачать
                  </Button>
                  <Button
                    variant="outline-secondary"
                    size="sm"
                    className="me-1"
                    onClick={() => onEdit(file)}
                  >
                    Изменить
                  </Button>
                  <Button variant="outline-danger" size="sm" onClick={() => onDelete(file)}>
                    Удалить
                  </Button>
                </td>
              </tr>
            ))
          )}
        </tbody>
      </Table>
    </div>
  );
}
