import type { ReactNode } from "react";

type AlertProps = {
  children: ReactNode;
  tone?: "error" | "info" | "success";
};

export function Alert({ children, tone = "info" }: AlertProps) {
  return (
    <div className={`alert alert-${tone}`} role={tone === "error" ? "alert" : "status"}>
      {children}
    </div>
  );
}
