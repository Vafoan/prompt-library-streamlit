export interface Expense {
  id: string;
  amount: number;
  category: ExpenseCategory;
  description: string;
  date: string;
  createdAt: string;
  updatedAt: string;
}

export type ExpenseCategory =
  | "food"
  | "transportation"
  | "entertainment"
  | "utilities"
  | "shopping"
  | "healthcare"
  | "education"
  | "travel"
  | "other";

export const EXPENSE_CATEGORIES: { value: ExpenseCategory; label: string; color: string; icon: string }[] = [
  { value: "food", label: "Food & Dining", color: "#f97316", icon: "food" },
  { value: "transportation", label: "Transportation", color: "#3b82f6", icon: "car" },
  { value: "entertainment", label: "Entertainment", color: "#8b5cf6", icon: "film" },
  { value: "utilities", label: "Utilities", color: "#eab308", icon: "bolt" },
  { value: "shopping", label: "Shopping", color: "#ec4899", icon: "cart" },
  { value: "healthcare", label: "Healthcare", color: "#ef4444", icon: "health" },
  { value: "education", label: "Education", color: "#14b8a6", icon: "book" },
  { value: "travel", label: "Travel", color: "#06b6d4", icon: "plane" },
  { value: "other", label: "Other", color: "#6b7280", icon: "dots" },
];

export interface ExpenseFormData {
  amount: string;
  category: ExpenseCategory;
  description: string;
  date: string;
}

export interface ExpenseSummary {
  totalExpenses: number;
  expenseCount: number;
  averageExpense: number;
  categoryBreakdown: { category: ExpenseCategory; amount: number; percentage: number }[];
  monthlyTrend: { month: string; amount: number }[];
}
