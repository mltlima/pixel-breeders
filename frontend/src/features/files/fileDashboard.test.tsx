import { QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { createTestQueryClient } from "../../test/renderWithProviders";
import { FileDashboard } from "./components/FileDashboard";
import type { FileAssetMetadata, UploadedFileAsset } from "./types";

vi.mock("./api", () => ({
  createExpiringDownloadLink: vi.fn(),
  deleteFile: vi.fn(),
  downloadFile: vi.fn(),
  filesKeys: {
    all: ["files"],
    detail: (id: string) => ["files", "detail", id],
    preview: (id: string) => ["files", "preview", id]
  },
  getFileDetail: vi.fn(),
  getFilePreview: vi.fn(),
  listFiles: vi.fn(),
  uploadFile: vi.fn()
}));

const filesApi = await import("./api");

const pdfFile: FileAssetMetadata = {
  id: "file-1",
  original_filename: "report.pdf",
  mime_type: "application/pdf",
  size: 2_400_000,
  current_version_number: 1,
  uploaded_at: "2026-06-25T12:00:00Z",
  updated_at: "2026-06-25T12:00:00Z"
};

const imageFile: FileAssetMetadata = {
  ...pdfFile,
  id: "file-2",
  original_filename: "photo.png",
  mime_type: "image/png",
  size: 1200
};

const textFile: FileAssetMetadata = {
  ...pdfFile,
  id: "file-3",
  original_filename: "notes.txt",
  mime_type: "text/plain",
  size: 20
};

const uploadedFile: UploadedFileAsset = {
  ...textFile,
  version: {
    id: "version-1",
    version_number: 1,
    mime_type: "text/plain",
    size: 20,
    uploaded_at: "2026-06-25T12:00:00Z",
    checksum_sha256: "a".repeat(64)
  }
};

const originalCreateObjectUrl = URL.createObjectURL;
const originalRevokeObjectUrl = URL.revokeObjectURL;
const originalClipboard = navigator.clipboard;

function renderDashboard() {
  const queryClient = createTestQueryClient();

  return {
    queryClient,
    ...render(
      <QueryClientProvider client={queryClient}>
        <FileDashboard />
      </QueryClientProvider>
    )
  };
}

function apiError(data: unknown, status = 400) {
  return {
    response: {
      status,
      data
    }
  };
}

function installClipboard(writeText = vi.fn().mockResolvedValue(undefined)) {
  Object.defineProperty(navigator, "clipboard", {
    configurable: true,
    value: { writeText }
  });
  return writeText;
}

beforeEach(() => {
  URL.createObjectURL = vi.fn(() => "blob:preview-url");
  URL.revokeObjectURL = vi.fn();
  installClipboard();
});

afterEach(() => {
  URL.createObjectURL = originalCreateObjectUrl;
  URL.revokeObjectURL = originalRevokeObjectUrl;
  Object.defineProperty(navigator, "clipboard", {
    configurable: true,
    value: originalClipboard
  });
  vi.clearAllMocks();
});

describe("FileDashboard", () => {
  it("shows a loading state while files load", () => {
    vi.mocked(filesApi.listFiles).mockReturnValue(new Promise(() => undefined));

    renderDashboard();

    expect(screen.getByLabelText("Loading files")).toBeInTheDocument();
  });

  it("shows an empty state", async () => {
    vi.mocked(filesApi.listFiles).mockResolvedValue([]);

    renderDashboard();

    expect(await screen.findByText("No files yet")).toBeInTheDocument();
  });

  it("shows an error state with retry", async () => {
    vi.mocked(filesApi.listFiles).mockRejectedValue(apiError({ detail: "Failed" }, 503));

    renderDashboard();

    expect(await screen.findByText("Files could not be loaded")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument();
  });

  it("renders file metadata and actions", async () => {
    vi.mocked(filesApi.listFiles).mockResolvedValue([pdfFile]);

    renderDashboard();

    expect(await screen.findByText("report.pdf")).toBeInTheDocument();
    expect(screen.getByText("PDF")).toBeInTheDocument();
    expect(screen.getByText("2.3 MB")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Preview" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Download" })).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Copy temporary link for report.pdf" })
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Delete" })).toBeInTheDocument();
  });

  it("rejects unsupported uploads before calling the API", async () => {
    const user = userEvent.setup();
    vi.mocked(filesApi.listFiles).mockResolvedValue([]);
    renderDashboard();

    fireEvent.change(await screen.findByLabelText("Choose file to upload"), {
      target: {
        files: [new File(["bad"], "bad.exe", { type: "application/x-msdownload" })]
      }
    });

    expect(await screen.findByText("Only PNG, JPG, PDF, and TXT files are allowed.")).toBeInTheDocument();
    expect(filesApi.uploadFile).not.toHaveBeenCalled();
  });

  it("shows upload progress and refreshes after successful upload", async () => {
    const user = userEvent.setup();
    let resolveUpload: (value: UploadedFileAsset) => void = () => undefined;
    vi.mocked(filesApi.listFiles).mockResolvedValue([]);
    vi.mocked(filesApi.uploadFile).mockImplementation((_file, onProgress) => {
      onProgress?.(42);
      return new Promise((resolve) => {
        resolveUpload = resolve;
      });
    });

    renderDashboard();

    await user.upload(
      await screen.findByLabelText("Choose file to upload"),
      new File(["hello"], "notes.txt", { type: "text/plain" })
    );

    expect(await screen.findByRole("progressbar", { name: "Upload progress" })).toHaveAttribute(
      "aria-valuenow",
      "42"
    );

    resolveUpload(uploadedFile);

    expect(await screen.findByText("notes.txt uploaded successfully.")).toBeInTheDocument();
    await waitFor(() => expect(filesApi.listFiles).toHaveBeenCalledTimes(2));
  });

  it("shows backend upload validation errors", async () => {
    const user = userEvent.setup();
    vi.mocked(filesApi.listFiles).mockResolvedValue([]);
    vi.mocked(filesApi.uploadFile).mockRejectedValue(
      apiError({ errors: { file: ["Uploaded file type is not allowed."] } })
    );

    renderDashboard();

    await user.upload(
      await screen.findByLabelText("Choose file to upload"),
      new File(["hello"], "notes.txt", { type: "text/plain" })
    );

    expect(await screen.findByText("Uploaded file type is not allowed.")).toBeInTheDocument();
  });

  it("opens image previews and revokes object URLs on close", async () => {
    const user = userEvent.setup();
    vi.mocked(filesApi.listFiles).mockResolvedValue([imageFile]);
    vi.mocked(filesApi.getFileDetail).mockResolvedValue(imageFile);
    vi.mocked(filesApi.getFilePreview).mockResolvedValue(
      new Blob(["png"], { type: "image/png" })
    );

    renderDashboard();

    await user.click(await screen.findByRole("button", { name: "Preview" }));

    expect(await screen.findByRole("img", { name: "photo.png" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Close dialog" }));

    expect(URL.revokeObjectURL).toHaveBeenCalledWith("blob:preview-url");
  });

  it("renders PDF previews", async () => {
    const user = userEvent.setup();
    vi.mocked(filesApi.listFiles).mockResolvedValue([pdfFile]);
    vi.mocked(filesApi.getFileDetail).mockResolvedValue(pdfFile);
    vi.mocked(filesApi.getFilePreview).mockResolvedValue(
      new Blob(["pdf"], { type: "application/pdf" })
    );

    renderDashboard();

    await user.click(await screen.findByRole("button", { name: "Preview" }));

    const dialog = await screen.findByRole("dialog", { name: "report.pdf" });
    expect(within(dialog).getByTitle("report.pdf")).toBeInTheDocument();
  });

  it("renders TXT previews", async () => {
    const user = userEvent.setup();
    vi.mocked(filesApi.listFiles).mockResolvedValue([textFile]);
    vi.mocked(filesApi.getFileDetail).mockResolvedValue(textFile);
    vi.mocked(filesApi.getFilePreview).mockResolvedValue(
      new Blob(["hello from preview"], { type: "text/plain" })
    );

    renderDashboard();

    await user.click(await screen.findByRole("button", { name: "Preview" }));

    expect(await screen.findByText("hello from preview")).toBeInTheDocument();
  });

  it("downloads a file through the download mutation", async () => {
    const user = userEvent.setup();
    vi.mocked(filesApi.listFiles).mockResolvedValue([pdfFile]);
    vi.mocked(filesApi.downloadFile).mockResolvedValue(undefined);

    renderDashboard();

    await user.click(await screen.findByRole("button", { name: "Download" }));

    await waitFor(() => expect(filesApi.downloadFile).toHaveBeenCalledWith(pdfFile));
  });

  it("copies authenticated temporary download links", async () => {
    const user = userEvent.setup();
    const writeText = installClipboard();
    vi.mocked(filesApi.listFiles).mockResolvedValue([pdfFile]);
    vi.mocked(filesApi.createExpiringDownloadLink).mockResolvedValue({
      url: "http://localhost:8000/api/files/file-1/download-link/?token=signed",
      expires_at: "2026-06-26T12:05:00Z",
      expires_in_seconds: 300
    });

    renderDashboard();

    await user.click(
      await screen.findByRole("button", { name: "Copy temporary link for report.pdf" })
    );

    await waitFor(() =>
      expect(filesApi.createExpiringDownloadLink).toHaveBeenCalledWith("file-1")
    );
    expect(writeText).toHaveBeenCalledWith(
      "http://localhost:8000/api/files/file-1/download-link/?token=signed"
    );
    expect(
      await screen.findByText("Temporary authenticated link copied. It expires in 5 minutes.")
    ).toBeInTheDocument();
  });

  it("shows a clipboard error when temporary link copy fails", async () => {
    const user = userEvent.setup();
    installClipboard(vi.fn().mockRejectedValue(new Error("clipboard blocked")));
    vi.mocked(filesApi.listFiles).mockResolvedValue([pdfFile]);
    vi.mocked(filesApi.createExpiringDownloadLink).mockResolvedValue({
      url: "http://localhost:8000/api/files/file-1/download-link/?token=signed",
      expires_at: "2026-06-26T12:05:00Z",
      expires_in_seconds: 300
    });

    renderDashboard();

    await user.click(
      await screen.findByRole("button", { name: "Copy temporary link for report.pdf" })
    );

    expect(
      await screen.findByText(
        "Temporary link was created, but it could not be copied. Please try again."
      )
    ).toBeInTheDocument();
  });

  it("shows an api error when temporary link creation fails", async () => {
    const user = userEvent.setup();
    const writeText = installClipboard();
    vi.mocked(filesApi.listFiles).mockResolvedValue([pdfFile]);
    vi.mocked(filesApi.createExpiringDownloadLink).mockRejectedValue(
      apiError({ detail: "File not found." }, 404)
    );

    renderDashboard();

    await user.click(
      await screen.findByRole("button", { name: "Copy temporary link for report.pdf" })
    );

    expect(await screen.findByText("File not found or no longer available.")).toBeInTheDocument();
    expect(writeText).not.toHaveBeenCalled();
  });

  it("scopes temporary link loading state to the selected row", async () => {
    const user = userEvent.setup();
    let resolveLink: (value: {
      url: string;
      expires_at: string;
      expires_in_seconds: number;
    }) => void = () => undefined;
    vi.mocked(filesApi.listFiles).mockResolvedValue([pdfFile, imageFile]);
    vi.mocked(filesApi.createExpiringDownloadLink).mockReturnValue(
      new Promise((resolve) => {
        resolveLink = resolve;
      })
    );

    renderDashboard();

    const reportRow = (await screen.findByText("report.pdf")).closest("tr") as HTMLTableRowElement;
    const photoRow = screen.getByText("photo.png").closest("tr") as HTMLTableRowElement;

    await user.click(
      within(reportRow).getByRole("button", { name: "Copy temporary link for report.pdf" })
    );

    expect(
      within(reportRow).getByRole("button", { name: /Copy temporary link/ })
    ).toBeDisabled();
    expect(
      within(photoRow).getByRole("button", { name: "Copy temporary link for photo.png" })
    ).not.toBeDisabled();

    resolveLink({
      url: "http://localhost:8000/api/files/file-1/download-link/?token=signed",
      expires_at: "2026-06-26T12:05:00Z",
      expires_in_seconds: 300
    });

    await screen.findByText("Temporary authenticated link copied. It expires in 5 minutes.");
  });

  it("deletes only after confirmation", async () => {
    const user = userEvent.setup();
    vi.mocked(filesApi.listFiles).mockResolvedValue([pdfFile]);
    vi.mocked(filesApi.deleteFile).mockResolvedValue(undefined);

    renderDashboard();

    await user.click(await screen.findByRole("button", { name: "Delete" }));

    expect(filesApi.deleteFile).not.toHaveBeenCalled();

    const dialog = screen.getByRole("dialog", { name: "Delete file" });
    await user.click(within(dialog).getByRole("button", { name: "Delete" }));

    await waitFor(() => expect(filesApi.deleteFile).toHaveBeenCalledWith("file-1"));
  });
});
