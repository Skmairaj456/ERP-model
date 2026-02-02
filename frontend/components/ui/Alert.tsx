"use client";

import { type HTMLAttributes } from "react";

type Variant = "info" | "success" | "warning" | "error";

const variants: Record<Variant, string> = {
  info: "bg-slate-50 border-slate-200 text-slate-800",
  success: "bg-emerald-50 border-emerald-200 text-emerald-800",
  warning: "bg-amber-50 border-amber-200 text-amber-800",
  error: "bg-red-50 border-red-200 text-red-800",
};

export interface AlertProps extends HTMLAttributes<HTMLDivElement> {
  variant?: Variant;
  title?: string;
}

export function Alert({
  className = "",
  variant = "info",
  title,
  children,
  ...props
}: AlertProps) {
  return (
    <div
      className={`rounded-2xl border px-5 py-4 ${variants[variant]} ${className}`}
      role="alert"
      {...props}
    >
      {title && <p className="mb-1.5 font-semibold">{title}</p>}
      <div className="text-sm">{children}</div>
    </div>
  );
}
