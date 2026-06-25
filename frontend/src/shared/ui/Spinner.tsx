type SpinnerProps = {
  label?: string;
  size?: "sm" | "md";
};

export function Spinner({ label = "Loading", size = "md" }: SpinnerProps) {
  return (
    <span className={`spinner spinner-${size}`} role="status" aria-label={label} />
  );
}
