import { forwardRef, type InputHTMLAttributes } from "react";

type InputProps = InputHTMLAttributes<HTMLInputElement> & {
  error?: string;
  label: string;
};

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ error, id, label, ...props }, ref) => {
    const inputId = id ?? props.name;
    const errorId = error && inputId ? `${inputId}-error` : undefined;

    return (
      <div className="field">
        <label htmlFor={inputId}>{label}</label>
        <input
          aria-describedby={errorId}
          aria-invalid={Boolean(error)}
          id={inputId}
          ref={ref}
          {...props}
        />
        {error ? (
          <p className="field-error" id={errorId}>
            {error}
          </p>
        ) : null}
      </div>
    );
  }
);

Input.displayName = "Input";
