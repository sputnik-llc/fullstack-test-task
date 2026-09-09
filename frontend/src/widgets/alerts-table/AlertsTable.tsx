"use client";

import { Badge, Card, Spinner, Table } from "react-bootstrap";
import type { AlertItem } from "@/entities/alert/model/types";
import { AlertLevelBadge } from "@/entities/alert/ui/AlertLevelBadge";
import { formatDate } from "@/shared/lib/date";

import { PageNavigation, type Pagination } from "@/shared/ui/PageNavigation";

type Props = { alerts: AlertItem[]; isLoading: boolean; pagination?: Pagination };

export function AlertsTable({ alerts, isLoading, pagination }: Props) {
  return (
    <Card className="shadow-sm border-0">
      <Card.Header className="bg-white border-0 pt-4 px-4">
        <div className="d-flex justify-content-between align-items-center">
          <h2 className="h5 mb-0">Алерты</h2>
          <Badge bg="secondary">{pagination ? "На странице: " : ""}{alerts.length}</Badge>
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
                  <th>ID</th>
                  <th>File ID</th>
                  <th>Уровень</th>
                  <th>Сообщение</th>
                  <th>Создан</th>
                </tr>
              </thead>
              <tbody>
                {alerts.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="text-center py-4 text-secondary">
                      {pagination && pagination.page > 1 ? "На этой странице нет алертов" : "Алертов пока нет"}
                    </td>
                  </tr>
                ) : (
                  alerts.map((item) => (
                    <tr key={item.id}>
                      <td>{item.id}</td>
                      <td className="small">{item.file_id}</td>
                      <td>
                        <AlertLevelBadge level={item.level} />
                      </td>
                      <td>{item.message}</td>
                      <td>{formatDate(item.created_at)}</td>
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
          <PageNavigation {...pagination} isLoading={isLoading} label="Страницы алертов" />
        </Card.Footer>
      ) : null}
    </Card>
  );
}
