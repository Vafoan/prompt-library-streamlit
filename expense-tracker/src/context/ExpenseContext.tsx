"use client";

import React, { createContext, useContext, useState, useEffect, useCallback, useMemo } from "react";
import { v4 as uuidv4 } from "uuid";
import { Expense, ExpenseCategory, ExpenseFormData, ExpenseSummary, EXPENSE_CATEGORIES } from "@/types/expense";
import { format, parseISO, startOfMonth, endOfMonth, isWithinInterval, subMonths } from "date-fns";

interface ExpenseContextType {
  expenses: Expense[];
  filteredExpenses: Expense[];
  isLoading: boolean;
  searchTerm: string;
  categoryFilter: ExpenseCategory | "all";
  dateRange: { start: string; end: string } | null;
  addExpense: (data: ExpenseFormData) => void;
  updateExpense: (id: string, data: ExpenseFormData) => void;
  deleteExpense: (id: string) => void;
  setSearchTerm: (term: string) => void;
  setCategoryFilter: (category: ExpenseCategory | "all") => void;
  setDateRange: (range: { start: string; end: string } | null) => void;
  getSummary: () => ExpenseSummary;
}

const ExpenseContext = createContext<ExpenseContextType | undefined>(undefined);

const STORAGE_KEY = "expense-tracker-data";

// Sample data for initial load
const generateSampleData = (): Expense[] => {
  const now = new Date();
  const sampleExpenses: Expense[] = [
    {
      id: uuidv4(),
      amount: 45.99,
      category: "food",
      description: "Grocery shopping at Whole Foods",
      date: format(subMonths(now, 0), "yyyy-MM-dd"),
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
    },
    {
      id: uuidv4(),
      amount: 25.00,
      category: "transportation",
      description: "Uber ride to airport",
      date: format(subMonths(now, 0), "yyyy-MM-dd"),
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
    },
    {
      id: uuidv4(),
      amount: 120.00,
      category: "utilities",
      description: "Monthly electricity bill",
      date: format(subMonths(now, 0), "yyyy-MM-dd"),
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
    },
    {
      id: uuidv4(),
      amount: 89.99,
      category: "shopping",
      description: "New running shoes",
      date: format(subMonths(now, 1), "yyyy-MM-dd"),
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
    },
    {
      id: uuidv4(),
      amount: 15.99,
      category: "entertainment",
      description: "Netflix subscription",
      date: format(subMonths(now, 1), "yyyy-MM-dd"),
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
    },
    {
      id: uuidv4(),
      amount: 200.00,
      category: "healthcare",
      description: "Doctor visit copay",
      date: format(subMonths(now, 1), "yyyy-MM-dd"),
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
    },
    {
      id: uuidv4(),
      amount: 350.00,
      category: "travel",
      description: "Flight tickets to NYC",
      date: format(subMonths(now, 2), "yyyy-MM-dd"),
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
    },
    {
      id: uuidv4(),
      amount: 49.99,
      category: "education",
      description: "Online course subscription",
      date: format(subMonths(now, 2), "yyyy-MM-dd"),
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
    },
    {
      id: uuidv4(),
      amount: 32.50,
      category: "food",
      description: "Dinner at Italian restaurant",
      date: format(subMonths(now, 2), "yyyy-MM-dd"),
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
    },
    {
      id: uuidv4(),
      amount: 75.00,
      category: "other",
      description: "Gift for friend's birthday",
      date: format(subMonths(now, 3), "yyyy-MM-dd"),
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
    },
  ];
  return sampleExpenses;
};

export function ExpenseProvider({ children }: { children: React.ReactNode }) {
  const [expenses, setExpenses] = useState<Expense[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState("");
  const [categoryFilter, setCategoryFilter] = useState<ExpenseCategory | "all">("all");
  const [dateRange, setDateRange] = useState<{ start: string; end: string } | null>(null);

  // Load expenses from localStorage on mount
  useEffect(() => {
    const loadExpenses = () => {
      try {
        const stored = localStorage.getItem(STORAGE_KEY);
        if (stored) {
          const parsed = JSON.parse(stored);
          setExpenses(parsed);
        } else {
          // Load sample data for first-time users
          const sampleData = generateSampleData();
          setExpenses(sampleData);
          localStorage.setItem(STORAGE_KEY, JSON.stringify(sampleData));
        }
      } catch (error) {
        console.error("Failed to load expenses:", error);
        const sampleData = generateSampleData();
        setExpenses(sampleData);
      }
      setIsLoading(false);
    };

    loadExpenses();
  }, []);

  // Save expenses to localStorage whenever they change
  useEffect(() => {
    if (!isLoading) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(expenses));
    }
  }, [expenses, isLoading]);

  const addExpense = useCallback((data: ExpenseFormData) => {
    const now = new Date().toISOString();
    const newExpense: Expense = {
      id: uuidv4(),
      amount: parseFloat(data.amount),
      category: data.category,
      description: data.description,
      date: data.date,
      createdAt: now,
      updatedAt: now,
    };
    setExpenses((prev) => [newExpense, ...prev]);
  }, []);

  const updateExpense = useCallback((id: string, data: ExpenseFormData) => {
    setExpenses((prev) =>
      prev.map((expense) =>
        expense.id === id
          ? {
              ...expense,
              amount: parseFloat(data.amount),
              category: data.category,
              description: data.description,
              date: data.date,
              updatedAt: new Date().toISOString(),
            }
          : expense
      )
    );
  }, []);

  const deleteExpense = useCallback((id: string) => {
    setExpenses((prev) => prev.filter((expense) => expense.id !== id));
  }, []);

  const filteredExpenses = useMemo(() => {
    return expenses.filter((expense) => {
      // Search filter
      if (searchTerm) {
        const searchLower = searchTerm.toLowerCase();
        const matchesSearch =
          expense.description.toLowerCase().includes(searchLower) ||
          expense.category.toLowerCase().includes(searchLower) ||
          expense.amount.toString().includes(searchLower);
        if (!matchesSearch) return false;
      }

      // Category filter
      if (categoryFilter !== "all" && expense.category !== categoryFilter) {
        return false;
      }

      // Date range filter
      if (dateRange) {
        const expenseDate = parseISO(expense.date);
        const start = parseISO(dateRange.start);
        const end = parseISO(dateRange.end);
        if (!isWithinInterval(expenseDate, { start, end })) {
          return false;
        }
      }

      return true;
    });
  }, [expenses, searchTerm, categoryFilter, dateRange]);

  const getSummary = useCallback((): ExpenseSummary => {
    const totalExpenses = filteredExpenses.reduce((sum, exp) => sum + exp.amount, 0);
    const expenseCount = filteredExpenses.length;
    const averageExpense = expenseCount > 0 ? totalExpenses / expenseCount : 0;

    // Category breakdown
    const categoryTotals: Record<ExpenseCategory, number> = {
      food: 0,
      transportation: 0,
      entertainment: 0,
      utilities: 0,
      shopping: 0,
      healthcare: 0,
      education: 0,
      travel: 0,
      other: 0,
    };

    filteredExpenses.forEach((exp) => {
      categoryTotals[exp.category] += exp.amount;
    });

    const categoryBreakdown = Object.entries(categoryTotals)
      .filter(([_, amount]) => amount > 0)
      .map(([category, amount]) => ({
        category: category as ExpenseCategory,
        amount,
        percentage: totalExpenses > 0 ? (amount / totalExpenses) * 100 : 0,
      }))
      .sort((a, b) => b.amount - a.amount);

    // Monthly trend (last 6 months)
    const monthlyTotals: Record<string, number> = {};
    const now = new Date();
    for (let i = 5; i >= 0; i--) {
      const month = subMonths(now, i);
      const monthKey = format(month, "MMM yyyy");
      monthlyTotals[monthKey] = 0;
    }

    expenses.forEach((exp) => {
      const expenseDate = parseISO(exp.date);
      const monthKey = format(expenseDate, "MMM yyyy");
      if (monthKey in monthlyTotals) {
        monthlyTotals[monthKey] += exp.amount;
      }
    });

    const monthlyTrend = Object.entries(monthlyTotals).map(([month, amount]) => ({
      month,
      amount,
    }));

    return {
      totalExpenses,
      expenseCount,
      averageExpense,
      categoryBreakdown,
      monthlyTrend,
    };
  }, [expenses, filteredExpenses]);

  const value = {
    expenses,
    filteredExpenses,
    isLoading,
    searchTerm,
    categoryFilter,
    dateRange,
    addExpense,
    updateExpense,
    deleteExpense,
    setSearchTerm,
    setCategoryFilter,
    setDateRange,
    getSummary,
  };

  return <ExpenseContext.Provider value={value}>{children}</ExpenseContext.Provider>;
}

export function useExpenses() {
  const context = useContext(ExpenseContext);
  if (context === undefined) {
    throw new Error("useExpenses must be used within an ExpenseProvider");
  }
  return context;
}
