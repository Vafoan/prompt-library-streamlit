"use client";

import { useState, useEffect } from "react";
import {
  Modal,
  ModalContent,
  ModalHeader,
  ModalBody,
  ModalFooter,
  Button,
  Input,
  Select,
  SelectItem,
  Textarea,
} from "@nextui-org/react";
import { useExpenses } from "@/context/ExpenseContext";
import { Expense, ExpenseCategory, ExpenseFormData, EXPENSE_CATEGORIES } from "@/types/expense";
import { format } from "date-fns";

interface ExpenseFormProps {
  isOpen: boolean;
  onClose: () => void;
  expense?: Expense | null;
}

export function ExpenseForm({ isOpen, onClose, expense }: ExpenseFormProps) {
  const { addExpense, updateExpense } = useExpenses();
  const [formData, setFormData] = useState<ExpenseFormData>({
    amount: "",
    category: "food",
    description: "",
    date: format(new Date(), "yyyy-MM-dd"),
  });
  const [errors, setErrors] = useState<Partial<Record<keyof ExpenseFormData, string>>>({});

  useEffect(() => {
    if (expense) {
      setFormData({
        amount: expense.amount.toString(),
        category: expense.category,
        description: expense.description,
        date: expense.date,
      });
    } else {
      setFormData({
        amount: "",
        category: "food",
        description: "",
        date: format(new Date(), "yyyy-MM-dd"),
      });
    }
    setErrors({});
  }, [expense, isOpen]);

  const validateForm = (): boolean => {
    const newErrors: Partial<Record<keyof ExpenseFormData, string>> = {};

    if (!formData.amount || parseFloat(formData.amount) <= 0) {
      newErrors.amount = "Please enter a valid amount greater than 0";
    }

    if (!formData.description.trim()) {
      newErrors.description = "Please enter a description";
    }

    if (!formData.date) {
      newErrors.date = "Please select a date";
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = () => {
    if (!validateForm()) return;

    if (expense) {
      updateExpense(expense.id, formData);
    } else {
      addExpense(formData);
    }

    onClose();
  };

  const handleAmountChange = (value: string) => {
    // Allow only numbers and one decimal point
    const cleaned = value.replace(/[^0-9.]/g, "");
    const parts = cleaned.split(".");
    if (parts.length > 2) return;
    if (parts[1] && parts[1].length > 2) return;
    setFormData({ ...formData, amount: cleaned });
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} placement="center" size="md">
      <ModalContent>
        <ModalHeader className="flex flex-col gap-1">
          {expense ? "Edit Expense" : "Add New Expense"}
        </ModalHeader>
        <ModalBody>
          <div className="flex flex-col gap-4">
            <Input
              label="Amount"
              placeholder="0.00"
              startContent={
                <div className="pointer-events-none flex items-center">
                  <span className="text-default-400 text-small">$</span>
                </div>
              }
              type="text"
              value={formData.amount}
              onValueChange={handleAmountChange}
              isInvalid={!!errors.amount}
              errorMessage={errors.amount}
              classNames={{
                input: "text-lg font-semibold",
              }}
            />

            <Select
              label="Category"
              placeholder="Select a category"
              selectedKeys={[formData.category]}
              onChange={(e) =>
                setFormData({ ...formData, category: e.target.value as ExpenseCategory })
              }
            >
              {EXPENSE_CATEGORIES.map((cat) => (
                <SelectItem key={cat.value} value={cat.value}>
                  {cat.label}
                </SelectItem>
              ))}
            </Select>

            <Textarea
              label="Description"
              placeholder="What was this expense for?"
              value={formData.description}
              onValueChange={(value) => setFormData({ ...formData, description: value })}
              isInvalid={!!errors.description}
              errorMessage={errors.description}
              minRows={2}
              maxRows={4}
            />

            <Input
              label="Date"
              type="date"
              value={formData.date}
              onChange={(e) => setFormData({ ...formData, date: e.target.value })}
              isInvalid={!!errors.date}
              errorMessage={errors.date}
            />
          </div>
        </ModalBody>
        <ModalFooter>
          <Button color="danger" variant="light" onPress={onClose}>
            Cancel
          </Button>
          <Button color="primary" onPress={handleSubmit}>
            {expense ? "Update" : "Add"} Expense
          </Button>
        </ModalFooter>
      </ModalContent>
    </Modal>
  );
}
