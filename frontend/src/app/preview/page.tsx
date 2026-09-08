import { notFound } from "next/navigation";
import { FilesPreviewPage } from "@/screens/files/FilesPreviewPage";

export default function PreviewPage() {
  if (process.env.NODE_ENV !== "development") notFound();
  return <FilesPreviewPage />;
}
