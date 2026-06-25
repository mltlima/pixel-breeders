type ProgressProps = {
  label?: string;
  value: number;
};

export function Progress({ label = "Progress", value }: ProgressProps) {
  const safeValue = Math.min(100, Math.max(0, Math.round(value)));

  return (
    <div className="progress" aria-label={label} aria-valuemax={100} aria-valuemin={0} aria-valuenow={safeValue} role="progressbar">
      <span style={{ width: `${safeValue}%` }} />
    </div>
  );
}
