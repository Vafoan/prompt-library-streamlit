"use client";

import { useState } from "react";
import {
  Input,
  Select,
  SelectItem,
  Card,
  CardBody,
  Spinner,
  Button,
} from "@nextui-org/react";
import { useExpenses } from "@/context/ExpenseContext";
import { ExpenseCard } from "./ExpenseCard";
import { Expense, EXPENSE_CATEGORIES, ExpenseCategory } from "@/types/expense";

interface ExpenseListProps {
  onEditExpense: (expense: Expense) => void;
}

export function ExpenseList({ onEditExpense }: ExpenseListProps) {
  const {
    filteredExpenses,
    isLoading,
    searchTerm,
    categoryFilter,
    setSearchTerm,
    setCategoryFilter,
    deleteExpense,
  } = useExpenses();

  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);

  const handleDelete = (id: string) => {
    if (deleteConfirm === id) {
      deleteExpense(id);
      setDeleteConfirm(null);
    } else {
      setDeleteConfirm(id);
      // Auto-clear after 3 seconds
      setTimeout(() => setDeleteConfirm(null), 3000);
    }
  };

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <Spinner size="lg" />
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      {/* Filters */}
      <Card>
        <CardBody className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <Input
              placeholder="Search expenses..."
              value={searchTerm}
              onValueChange={setSearchTerm}
              startContent={
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="text-default-400"
                >
                  <circle cx="11" cy="11" r="8"></circle>
                  <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
                </svg>
              }
              isClearable
              onClear={() => setSearchTerm("")}
              className="flex-1"
            />
            <Select
              placeholder="All Categories"
              selectedKeys={categoryFilter === "all" ? [] : [categoryFilter]}
              onChange={(e) =>
                setCategoryFilter(
                  e.target.value ? (e.target.value as ExpenseCategory) : "all"
                )
              }
              className="w-full sm:w-48"
            >
              {EXPENSE_CATEGORIES.map((cat) => (
                <SelectItem key={cat.value} value={cat.value}>
                  {cat.label}
                </SelectItem>
              ))}
            </Select>
            {(searchTerm || categoryFilter !== "all") && (
              <Button
                variant="light"
                color="danger"
                onClick={() => {
                  setSearchTerm("");
                  setCategoryFilter("all");
                }}
              >
                Clear Filters
              </Button>
            )}
          </div>
        </CardBody>
      </Card>

      {/* Results Summary */}
      <div className="flex items-center justify-between px-1">
        <p className="text-small text-default-500">
          Showing {filteredExpenses.length} expense
          {filteredExpenses.length !== 1 ? "s" : ""}
        </p>
        {filteredExpenses.length > 0 && (
          <p className="text-small text-default-500">
            Total: $
            {filteredExpenses
              .reduce((sum, exp) => sum + exp.amount, 0)
              .toFixed(2)}
          </p>
        )}
      </div>

      {/* Expense Cards */}
      {filteredExpenses.length === 0 ? (
        <Card>
          <CardBody className="py-12 text-center">
            <div className="flex flex-col items-center gap-3">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                width="48"
                height="48"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.5"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="text-default-300"
              >
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                <polyline points="7 10 12 15 17 10"></polyline>
                <line x1="12" y1="15" x2="12" y2="3"></line>
              </svg>
              <p className="text-default-500">
                {searchTerm || categoryFilter !== "all"
                  ? "No expenses match your filters"
                  : "No expenses yet. Add your first expense!"}
              </p>
            </div>
          </CardBody>
        </Card>
      ) : (
        <div className="flex flex-col gap-3">
          {filteredExpenses.map((expense) => (
            <div key={expense.id} className="relative">
              <ExpenseCard
                expense={expense}
                onEdit={onEditExpense}
                onDelete={handleDelete}
              />
              {deleteConfirm === expense.id && (
                <div className="absolute inset-0 bg-danger/10 backdrop-blur-sm rounded-lg flex items-center justify-center gap-2">
                  <span className="text-danger font-medium">Delete this expense?</span>
                  <Button
                    size="sm"
                    color="danger"
                    onClick={() => handleDelete(expense.id)}
                  >
                    Confirm
                  </Button>
                  <Button
                    size="sm"
                    variant="light"
                    onClick={() => setDeleteConfirm(null)}
                  >
                    Cancel
                  </Button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
