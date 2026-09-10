import type { Metadata } from "next";
import type { ReactNode } from "react";

import "bootstrap/dist/css/bootstrap.min.css";

export const metadata: Metadata = {
  title: "Тестовое задание Fullstack",
  description: "Управление файлами: загрузка, проверка и лента алертов",
};

export default function RootLayout({
  children,
}: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="ru">
      <body>{children}</body>
    </html>
  );
}
