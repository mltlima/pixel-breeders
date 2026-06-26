export type FileAssetMetadata = {
  id: string;
  original_filename: string;
  mime_type: string;
  size: number;
  current_version_number: number;
  uploaded_at: string;
  updated_at: string;
};

export type FileVersion = {
  id: string;
  version_number: number;
  mime_type: string;
  size: number;
  uploaded_at: string;
  checksum_sha256: string;
};

export type UploadedFileAsset = FileAssetMetadata & {
  version: FileVersion;
};

export type ExpiringDownloadLink = {
  url: string;
  expires_at: string;
  expires_in_seconds: number;
};

export type UploadProgressHandler = (progress: number) => void;
