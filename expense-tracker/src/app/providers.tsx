"use client";

import { NextUIProvider } from "@nextui-org/react";
import { ExpenseProvider } from "@/context/ExpenseContext";

export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <NextUIProvider>
      <ExpenseProvider>{children}</ExpenseProvider>
    </NextUIProvider>
  );
}
