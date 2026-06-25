import { useId } from "react";

type BrandLogoProps = {
  className?: string;
};

export function BrandLogo({ className = "" }: BrandLogoProps) {
  const rawId = useId().replace(/:/g, "");
  const bodyGradientId = `folder-body-${rawId}`;
  const tabGradientId = `folder-tab-${rawId}`;

  return (
    <div className={`brand-logo ${className}`.trim()}>
      <span className="brand-mark" aria-hidden="true">
        <svg viewBox="0 0 48 40" focusable="false">
          <defs>
            <linearGradient id={tabGradientId} x1="7" x2="31" y1="5" y2="22">
              <stop offset="0" stopColor="#3d8bff" />
              <stop offset="1" stopColor="#1764df" />
            </linearGradient>
            <linearGradient id={bodyGradientId} x1="6" x2="42" y1="13" y2="39">
              <stop offset="0" stopColor="#1f78f2" />
              <stop offset="1" stopColor="#1456d2" />
            </linearGradient>
          </defs>
          <path
            d="M5.5 11.4C5.5 7.9 8.4 5 11.9 5h9.6c1.9 0 3.7.9 4.9 2.4l2.4 3.2h8.3c3.5 0 6.4 2.9 6.4 6.4v2.5h-38v-8.1Z"
            fill={`url(#${tabGradientId})`}
          />
          <path
            d="M4.8 13.7h38.4c2.5 0 4.3 2.2 3.9 4.6l-2.3 13.2C44.2 35 41.2 37.5 37.7 37.5H10.3C6.8 37.5 3.8 35 3.2 31.5L.9 18.3c-.4-2.4 1.4-4.6 3.9-4.6Z"
            fill={`url(#${bodyGradientId})`}
          />
          <path
            d="M7.4 17.2h33.2"
            fill="none"
            opacity="0.35"
            stroke="#9fcbff"
            strokeLinecap="round"
            strokeWidth="2"
          />
        </svg>
      </span>
      <div className="brand-copy">
        <strong>Pixel Breeders</strong>
        <span>File Manager</span>
      </div>
    </div>
  );
}
