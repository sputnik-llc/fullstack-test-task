"use client";

import { Button, Card, Spinner } from "react-bootstrap";

type Props = {
  onRefresh: () => void;
  onAdd: () => void;
  isRefreshing?: boolean;
  isPolling?: boolean;
};

export function DashboardHeader({
  onRefresh,
  onAdd,
  isRefreshing = false,
  isPolling = false,
}: Props) {
  return (
    <Card className="shadow-sm border-0 mb-4">
      <Card.Body className="p-4">
        <div className="d-flex justify-content-between align-items-start gap-3 flex-wrap">
          <div>
            <h1 className="h3 mb-2">Управление файлами</h1>
            <p className="text-secondary mb-0">
              Загрузка файлов, просмотр статусов обработки и ленты алертов.
            </p>
            {isPolling ? (
              <p className="text-primary small mb-0 mt-2 d-flex align-items-center gap-2">
                <Spinner animation="border" size="sm" />
                Идёт фоновая обработка — статусы обновляются автоматически
              </p>
            ) : null}
          </div>
          <div className="d-flex gap-2">
            <Button
              variant="outline-secondary"
              onClick={onRefresh}
              disabled={isRefreshing}
            >
              {isRefreshing ? "Обновление…" : "Обновить"}
            </Button>
            <Button variant="primary" onClick={onAdd}>
              Добавить файл
            </Button>
          </div>
        </div>
      </Card.Body>
    </Card>
  );
}
