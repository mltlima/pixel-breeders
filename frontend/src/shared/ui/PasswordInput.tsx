import { forwardRef, useState, type InputHTMLAttributes } from "react";
import { Eye, EyeOff } from "lucide-react";

type PasswordInputProps = InputHTMLAttributes<HTMLInputElement> & {
  error?: string;
  label: string;
};

export const PasswordInput = forwardRef<HTMLInputElement, PasswordInputProps>(
  ({ error, id, label, ...props }, ref) => {
    const [isVisible, setIsVisible] = useState(false);
    const inputId = id ?? props.name;
    const errorId = error && inputId ? `${inputId}-error` : undefined;

    return (
      <div className="field">
        <label htmlFor={inputId}>{label}</label>
        <div className="password-control">
          <input
            aria-describedby={errorId}
            aria-invalid={Boolean(error)}
            id={inputId}
            ref={ref}
            type={isVisible ? "text" : "password"}
            {...props}
          />
          <button
            aria-label={isVisible ? "Hide password" : "Show password"}
            className="icon-button"
            onClick={() => setIsVisible((value) => !value)}
            type="button"
          >
            {isVisible ? <EyeOff size={18} /> : <Eye size={18} />}
          </button>
        </div>
        {error ? (
          <p className="field-error" id={errorId}>
            {error}
          </p>
        ) : null}
      </div>
    );
  }
);

PasswordInput.displayName = "PasswordInput";
