"use client";

import { useState } from "react";
import { Navbar } from "@/components/Navbar";
import { Dashboard } from "@/components/Dashboard";
import { ExpenseList } from "@/components/ExpenseList";
import { ExpenseForm } from "@/components/ExpenseForm";
import { Expense } from "@/types/expense";

export default function Home() {
  const [activeTab, setActiveTab] = useState<"dashboard" | "expenses">("dashboard");
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingExpense, setEditingExpense] = useState<Expense | null>(null);

  const handleAddExpense = () => {
    setEditingExpense(null);
    setIsFormOpen(true);
  };

  const handleEditExpense = (expense: Expense) => {
    setEditingExpense(expense);
    setIsFormOpen(true);
  };

  const handleCloseForm = () => {
    setIsFormOpen(false);
    setEditingExpense(null);
  };

  return (
    <main className="min-h-screen bg-background">
      <Navbar
        activeTab={activeTab}
        onTabChange={setActiveTab}
        onAddExpense={handleAddExpense}
      />

      <div className="container mx-auto px-4 py-8 max-w-6xl">
        {/* Mobile Tab Navigation */}
        <div className="flex sm:hidden mb-6 gap-2">
          <button
            onClick={() => setActiveTab("dashboard")}
            className={`flex-1 py-2 px-4 rounded-lg font-medium transition-colors ${
              activeTab === "dashboard"
                ? "bg-primary text-white"
                : "bg-default-100 text-default-600"
            }`}
          >
            Dashboard
          </button>
          <button
            onClick={() => setActiveTab("expenses")}
            className={`flex-1 py-2 px-4 rounded-lg font-medium transition-colors ${
              activeTab === "expenses"
                ? "bg-primary text-white"
                : "bg-default-100 text-default-600"
            }`}
          >
            Expenses
          </button>
        </div>

        {/* Page Title */}
        <h1 className="text-2xl font-bold mb-6">
          {activeTab === "dashboard" ? "Dashboard" : "My Expenses"}
        </h1>

        {/* Content */}
        {activeTab === "dashboard" ? (
          <Dashboard />
        ) : (
          <ExpenseList onEditExpense={handleEditExpense} />
        )}
      </div>

      {/* Expense Form Modal */}
      <ExpenseForm
        isOpen={isFormOpen}
        onClose={handleCloseForm}
        expense={editingExpense}
      />
    </main>
  );
}
