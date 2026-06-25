import { File, FileText, Image, type LucideIcon } from "lucide-react";

type FileIconProps = {
  mimeType: string;
};

function iconFor(mimeType: string): LucideIcon {
  if (mimeType.startsWith("image/")) {
    return Image;
  }

  if (mimeType === "application/pdf" || mimeType === "text/plain") {
    return FileText;
  }

  return File;
}

export function FileIcon({ mimeType }: FileIconProps) {
  const Icon = iconFor(mimeType);

  return (
    <span className="file-type-icon" aria-hidden="true">
      <Icon size={18} />
    </span>
  );
}
