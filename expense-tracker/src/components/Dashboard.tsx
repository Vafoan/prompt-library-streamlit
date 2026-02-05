"use client";

import { Card, CardBody, CardHeader, Spinner } from "@nextui-org/react";
import { useExpenses } from "@/context/ExpenseContext";
import { EXPENSE_CATEGORIES } from "@/types/expense";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";

export function Dashboard() {
  const { isLoading, getSummary } = useExpenses();

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <Spinner size="lg" />
      </div>
    );
  }

  const summary = getSummary();

  const pieData = summary.categoryBreakdown.map((item) => ({
    name: EXPENSE_CATEGORIES.find((c) => c.value === item.category)?.label || item.category,
    value: item.amount,
    color: EXPENSE_CATEGORIES.find((c) => c.value === item.category)?.color || "#6b7280",
  }));

  const barData = summary.monthlyTrend;

  return (
    <div className="flex flex-col gap-6">
      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Card>
          <CardBody className="p-6">
            <div className="flex flex-col gap-1">
              <span className="text-small text-default-500">Total Expenses</span>
              <span className="text-3xl font-bold text-primary">
                ${summary.totalExpenses.toFixed(2)}
              </span>
            </div>
          </CardBody>
        </Card>
        <Card>
          <CardBody className="p-6">
            <div className="flex flex-col gap-1">
              <span className="text-small text-default-500">Number of Expenses</span>
              <span className="text-3xl font-bold text-secondary">
                {summary.expenseCount}
              </span>
            </div>
          </CardBody>
        </Card>
        <Card>
          <CardBody className="p-6">
            <div className="flex flex-col gap-1">
              <span className="text-small text-default-500">Average Expense</span>
              <span className="text-3xl font-bold text-success">
                ${summary.averageExpense.toFixed(2)}
              </span>
            </div>
          </CardBody>
        </Card>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Monthly Trend Chart */}
        <Card>
          <CardHeader className="pb-0">
            <h3 className="text-lg font-semibold">Monthly Spending Trend</h3>
          </CardHeader>
          <CardBody className="pt-2">
            {barData.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={barData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                  <XAxis dataKey="month" stroke="#9ca3af" fontSize={12} />
                  <YAxis stroke="#9ca3af" fontSize={12} tickFormatter={(value) => `$${value}`} />
                  <Tooltip
                    formatter={(value: number) => [`$${value.toFixed(2)}`, "Amount"]}
                    contentStyle={{
                      backgroundColor: "#1f2937",
                      border: "1px solid #374151",
                      borderRadius: "8px",
                    }}
                  />
                  <Bar dataKey="amount" fill="#6366f1" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-[300px] flex items-center justify-center text-default-500">
                No data available
              </div>
            )}
          </CardBody>
        </Card>

        {/* Category Breakdown Chart */}
        <Card>
          <CardHeader className="pb-0">
            <h3 className="text-lg font-semibold">Spending by Category</h3>
          </CardHeader>
          <CardBody className="pt-2">
            {pieData.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={2}
                    dataKey="value"
                    label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                    labelLine={false}
                  >
                    {pieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(value: number) => [`$${value.toFixed(2)}`, "Amount"]}
                    contentStyle={{
                      backgroundColor: "#1f2937",
                      border: "1px solid #374151",
                      borderRadius: "8px",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-[300px] flex items-center justify-center text-default-500">
                No data available
              </div>
            )}
          </CardBody>
        </Card>
      </div>

      {/* Category Breakdown Table */}
      <Card>
        <CardHeader className="pb-0">
          <h3 className="text-lg font-semibold">Category Breakdown</h3>
        </CardHeader>
        <CardBody className="pt-4">
          {summary.categoryBreakdown.length > 0 ? (
            <div className="flex flex-col gap-3">
              {summary.categoryBreakdown.map((item) => {
                const category = EXPENSE_CATEGORIES.find((c) => c.value === item.category);
                return (
                  <div key={item.category} className="flex items-center gap-4">
                    <div
                      className="w-3 h-3 rounded-full"
                      style={{ backgroundColor: category?.color }}
                    />
                    <span className="flex-1 text-foreground">{category?.label}</span>
                    <span className="text-default-500 w-16 text-right">
                      {item.percentage.toFixed(1)}%
                    </span>
                    <span className="font-semibold w-24 text-right">
                      ${item.amount.toFixed(2)}
                    </span>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="py-8 text-center text-default-500">
              No expenses to analyze yet
            </div>
          )}
        </CardBody>
      </Card>
    </div>
  );
}
