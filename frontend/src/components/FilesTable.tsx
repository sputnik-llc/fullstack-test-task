import { Badge, Button, ButtonGroup, Table } from "react-bootstrap";

import { downloadUrl } from "@/api/files";
import type { FileItem } from "@/api/types";
import { processingVariant, scanVariant } from "@/lib/badges";
import { formatDate, formatSize } from "@/lib/format";
import { describeMetadata } from "@/lib/metadata";

type Props = {
  files: FileItem[];
  onRename: (file: FileItem) => void;
  onDelete: (file: FileItem) => void;
};

export function FilesTable({ files, onRename, onDelete }: Props) {
  return (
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
              Файлы пока не загружены
            </td>
          </tr>
        ) : (
          files.map((file) => {
            const metadata = describeMetadata(file.metadata_json);
            return (
              <tr key={file.id}>
                <td>
                  <div className="fw-semibold">{file.title}</div>
                  <div className="small text-secondary">{file.id}</div>
                </td>
                <td>
                  <div>{file.original_name}</div>
                  {metadata ? (
                    <div className="small text-secondary">{metadata}</div>
                  ) : null}
                </td>
                <td>{file.mime_type}</td>
                <td>{formatSize(file.size)}</td>
                <td>
                  <Badge bg={processingVariant(file.processing_status)}>
                    {file.processing_status}
                  </Badge>
                </td>
                <td>
                  <div className="d-flex flex-column gap-1">
                    <Badge bg={scanVariant(file.scan_status)}>
                      {file.scan_status}
                    </Badge>
                    <span className="small text-secondary">
                      {file.scan_details ?? "Ожидает обработки"}
                    </span>
                  </div>
                </td>
                <td>{formatDate(file.created_at)}</td>
                <td className="text-nowrap">
                  <ButtonGroup size="sm">
                    <Button
                      as="a"
                      href={downloadUrl(file.id)}
                      variant="outline-primary"
                    >
                      Скачать
                    </Button>
                    <Button
                      variant="outline-secondary"
                      onClick={() => onRename(file)}
                    >
                      Переименовать
                    </Button>
                    <Button
                      variant="outline-danger"
                      onClick={() => onDelete(file)}
                    >
                      Удалить
                    </Button>
                  </ButtonGroup>
                </td>
              </tr>
            );
          })
        )}
      </tbody>
    </Table>
  );
}
