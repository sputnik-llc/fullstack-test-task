import { Button } from "react-bootstrap";

export type Pagination = {
  page: number;
  hasNext: boolean;
  onNext: () => void;
  onPrevious: () => void;
};

type Props = Pagination & { isLoading: boolean; label: string };

export function PageNavigation({ page, hasNext, onNext, onPrevious, isLoading, label }: Props) {
  return (
    <nav aria-label={label} className="d-flex align-items-center justify-content-between gap-3">
      <Button variant="outline-secondary" disabled={isLoading || page === 1} onClick={onPrevious}>
        Назад
      </Button>
      <span aria-live="polite">Страница {page}</span>
      <Button variant="outline-secondary" disabled={isLoading || !hasNext} onClick={onNext}>
        Далее
      </Button>
    </nav>
  );
}
