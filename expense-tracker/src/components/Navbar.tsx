"use client";

import {
  Navbar as NextUINavbar,
  NavbarBrand,
  NavbarContent,
  NavbarItem,
  Button,
  Link,
} from "@nextui-org/react";

interface NavbarProps {
  activeTab: "dashboard" | "expenses";
  onTabChange: (tab: "dashboard" | "expenses") => void;
  onAddExpense: () => void;
}

export function Navbar({ activeTab, onTabChange, onAddExpense }: NavbarProps) {
  return (
    <NextUINavbar
      isBordered
      maxWidth="full"
      className="bg-background/70 backdrop-blur-md"
    >
      <NavbarBrand>
        <div className="flex items-center gap-2">
          <svg
            xmlns="http://www.w3.org/2000/svg"
            width="28"
            height="28"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            className="text-primary"
          >
            <line x1="12" y1="1" x2="12" y2="23"></line>
            <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path>
          </svg>
          <p className="font-bold text-inherit text-lg">Expense Tracker</p>
        </div>
      </NavbarBrand>

      <NavbarContent className="hidden sm:flex gap-4" justify="center">
        <NavbarItem isActive={activeTab === "dashboard"}>
          <Link
            color={activeTab === "dashboard" ? "primary" : "foreground"}
            className="cursor-pointer"
            onClick={() => onTabChange("dashboard")}
          >
            Dashboard
          </Link>
        </NavbarItem>
        <NavbarItem isActive={activeTab === "expenses"}>
          <Link
            color={activeTab === "expenses" ? "primary" : "foreground"}
            className="cursor-pointer"
            onClick={() => onTabChange("expenses")}
          >
            Expenses
          </Link>
        </NavbarItem>
      </NavbarContent>

      <NavbarContent justify="end">
        <NavbarItem>
          <Button color="primary" variant="shadow" onClick={onAddExpense}>
            + Add Expense
          </Button>
        </NavbarItem>
      </NavbarContent>
    </NextUINavbar>
  );
}
