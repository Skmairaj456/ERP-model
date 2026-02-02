"use client";

import { type ButtonHTMLAttributes, forwardRef } from "react";
import { Spinner } from "./Spinner";

type Variant = "primary" | "secondary" | "ghost" | "danger";
type Size = "sm" | "md" | "lg";

const variants: Record<Variant, string> = {
  primary:
    "bg-indigo-600 text-white hover:bg-indigo-700 focus:ring-indigo-500/30 disabled:bg-slate-300 disabled:text-slate-500 shadow-sm",
  secondary:
    "bg-slate-100 text-slate-800 hover:bg-slate-200 focus:ring-slate-400/30 disabled:bg-slate-50 disabled:text-slate-400 border border-slate-200/80",
  ghost:
    "bg-transparent text-slate-700 hover:bg-slate-100 focus:ring-slate-400/30",
  danger:
    "bg-red-600 text-white hover:bg-red-700 focus:ring-red-500/30 disabled:bg-red-300 shadow-sm",
};

const sizes: Record<Size, string> = {
  sm: "px-3 py-1.5 text-sm rounded-lg",
  md: "px-5 py-2.5 text-sm rounded-xl",
  lg: "px-6 py-3 text-base rounded-xl",
};

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  loading?: boolean;
}

const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      className = "",
      variant = "primary",
      size = "md",
      loading = false,
      disabled,
      children,
      ...props
    },
    ref
  ) => (
    <button
      ref={ref}
      type="button"
      disabled={disabled ?? loading}
      className={[
        "inline-flex items-center justify-center font-medium transition-all focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-white",
        variants[variant],
        sizes[size],
        className,
      ].join(" ")}
      {...props}
    >
      {loading ? (
        <>
          <Spinner className="mr-2 h-4 w-4 border-2" />
          Loading…
        </>
      ) : (
        children
      )}
    </button>
  )
);

Button.displayName = "Button";

export { Button };
