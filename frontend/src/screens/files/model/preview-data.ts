import type { AlertItem } from "@/entities/alert/model/types";
import type { FileItem } from "@/entities/file/model/types";

function file(index: number, values: Partial<FileItem>): FileItem {
  return {
    id: `00000000-0000-4000-8000-${String(index).padStart(12, "0")}`,
    title: "Документ",
    original_name: "document.txt",
    mime_type: "text/plain",
    size: 2048,
    processing_status: "processed",
    scan_status: "clean",
    scan_details: [],
    requires_attention: values.scan_status === "suspicious",
    metadata_json: null,
    created_at: `2026-09-08T09:${String(30 - index).padStart(2, "0")}:00Z`,
    updated_at: `2026-09-08T09:${String(30 - index).padStart(2, "0")}:30Z`,
    ...values,
  };
}

export const previewFiles: FileItem[] = [
  file(1, {
    title: "Только что загружен",
    original_name: "заметки.txt",
    processing_status: "uploaded", scan_status: null, scan_details: null,
  }),
  file(2, {
    title: "Проверяется",
    original_name: "отчёт за сентябрь.pdf", mime_type: "application/pdf", size: 512_000,
    processing_status: "processing", scan_status: null, scan_details: null,
  }),
  file(3, {
    title: "Договор с очень длинным названием — дополнительные соглашения и приложения к поставке оборудования",
    original_name: "Договор_поставки_оборудования_приложение_№12_финальная_версия_согласовано.pdf",
    mime_type: "application/pdf", size: 2_500_000,
  }),
  file(4, {
    title: "Несколько причин подозрительности",
    original_name: "installer.EXE", mime_type: "application/octet-stream", size: 25 * 1024 * 1024,
    scan_status: "suspicious", scan_details: ["suspicious_extension", "file_too_large"],
  }),
  file(5, {
    title: "PDF с несовпадением MIME",
    original_name: "invoice.pdf", mime_type: "text/plain",
    processing_status: "processing", scan_status: "suspicious", scan_details: ["pdf_mime_type_mismatch"],
  }),
  file(6, {
    title: "Ошибка обработки",
    original_name: "missing.txt",
    processing_status: "failed", scan_status: "failed", scan_details: ["stored_file_not_found"],
  }),
  file(7, {
    title: "Сканирование успешно, дальнейшая обработка упала",
    original_name: "report.csv", mime_type: "text/csv",
    processing_status: "failed", scan_details: ["stored_file_not_found"],
  }),
  file(8, {
    title: "Unicode, кавычки и неизвестная причина: «Пример» 📎",
    original_name: "資料_пример_📝.txt", size: 1,
    scan_status: "suspicious", scan_details: ["unrecognized_scan_reason"],
  }),
  file(9, {
    title: "Файл без расширения",
    original_name: "README", size: 128,
  }),
];

export const previewAlerts: AlertItem[] = [
  { id: 104, file_id: previewFiles[5].id, level: "critical", message: "File processing failed", created_at: "2026-09-08T09:35:00Z" },
  { id: 103, file_id: previewFiles[3].id, level: "warning", message: "File requires attention: suspicious extension .exe, file is larger than 10 MB", created_at: "2026-09-08T09:34:00Z" },
  { id: 102, file_id: previewFiles[7].id, level: "warning", message: "Длинное демонстрационное сообщение: файл «資料_пример_📝.txt» требует внимания. Проверяем перенос текста, отображение Unicode и то, как таблица выглядит на узком экране.", created_at: "2026-09-08T09:33:00Z" },
  { id: 101, file_id: previewFiles[2].id, level: "info", message: "File processed successfully", created_at: "2026-09-08T09:32:00Z" },
];
