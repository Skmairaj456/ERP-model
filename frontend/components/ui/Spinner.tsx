"use client";

import { type HTMLAttributes } from "react";

export function Spinner({ className = "", ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={`inline-block h-6 w-6 animate-spin rounded-full border-2 border-slate-200 border-t-slate-600 ${className}`}
      role="status"
      aria-label="Loading"
      {...props}
    />
  );
}
