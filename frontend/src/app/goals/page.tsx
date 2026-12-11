'use client';

import { useEffect, useState, useMemo, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { goalsAPI } from '@/lib/api';
import GoalCard from '@/components/GoalCard';
import FilterBar from '@/components/FilterBar';
import Loading, { SkeletonCard } from '@/components/Loading';
import { useApi } from '@/hooks/useApi';
import { useToast } from '@/components/Toast';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { validateGoalDates, validateRequired, validateNumber } from '@/lib/validation';

export default function GoalsPage() {
  const router = useRouter();
  const { showToast } = useToast();
  const [goals, setGoals] = useState<any[]>([]);
  const [showModal, setShowModal] = useState(false);
  const [editingGoal, setEditingGoal] = useState<any>(null);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    target_amount: '',
    current_amount: '0',
    start_date: '',
    end_date: '',
    category: 'saving',
    status: 'active',
  });
  const [formErrors, setFormErrors] = useState<Record<string, string>>({});
  
  // Filter states
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [startDateAfter, setStartDateAfter] = useState('');
  const [startDateBefore, setStartDateBefore] = useState('');
  const [minTarget, setMinTarget] = useState<number | undefined>();
  const [maxTarget, setMaxTarget] = useState<number | undefined>();

  const { execute: loadGoals, loading } = useApi({ showErrorToast: true });
  const { execute: createGoal, loading: creating } = useApi({ 
    showErrorToast: true, 
    showSuccessToast: true, 
    successMessage: 'Goal created successfully!' 
  });
  const { execute: updateGoal, loading: updating } = useApi({ 
    showErrorToast: true, 
    showSuccessToast: true, 
    successMessage: 'Goal updated successfully!' 
  });
  const { execute: deleteGoal, loading: deleting } = useApi({ 
    showErrorToast: true, 
    showSuccessToast: true, 
    successMessage: 'Goal deleted successfully!' 
  });

  useEffect(() => {
    loadGoalsData();
  }, [searchTerm, statusFilter, categoryFilter, startDateAfter, startDateBefore, minTarget, maxTarget]);

  const loadGoalsData = async () => {
    const params: any = {};
    if (searchTerm) params.search = searchTerm;
    if (statusFilter) params.status = statusFilter;
    if (categoryFilter) params.category = categoryFilter;
    if (startDateAfter) params.start_date_after = startDateAfter;
    if (startDateBefore) params.start_date_before = startDateBefore;
    if (minTarget !== undefined) params.min_target = minTarget;
    if (maxTarget !== undefined) params.max_target = maxTarget;

    try {
      const data = await loadGoals(() => goalsAPI.list(params));
      if (data) {
        setGoals(Array.isArray(data) ? data : (data.results || []));
      }
    } catch (error) {
      console.error('Error loading goals:', error);
    }
  };

  const validateForm = (): boolean => {
    const errors: Record<string, string> = {};
    
    const titleError = validateRequired(formData.title, 'Title');
    if (titleError) errors.title = titleError.message;
    
    const targetError = validateNumber(formData.target_amount, 'Target Amount', 0.01);
    if (targetError) errors.target_amount = targetError.message;
    
    const currentError = validateNumber(formData.current_amount, 'Current Amount', 0);
    if (currentError) errors.current_amount = currentError.message;
    
    const dateError = validateGoalDates(formData.start_date, formData.end_date);
    if (dateError) errors[dateError.field] = dateError.message;
    
    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!validateForm()) {
      return;
    }
    
    try {
      const goalData = {
        ...formData,
        target_amount: parseFloat(formData.target_amount),
        current_amount: parseFloat(formData.current_amount),
      };
      
      if (editingGoal) {
        await updateGoal(() => goalsAPI.update(editingGoal.id, goalData));
      } else {
        await createGoal(() => goalsAPI.create(goalData));
      }
      
      resetForm();
      loadGoalsData();
    } catch (error) {
      console.error('Error saving goal:', error);
    }
  };

  const handleEdit = (goal: any) => {
    setEditingGoal(goal);
    setFormData({
      title: goal.title || '',
      description: goal.description || '',
      target_amount: goal.target_amount?.toString() || '',
      current_amount: goal.current_amount?.toString() || '0',
      start_date: goal.start_date || '',
      end_date: goal.end_date || '',
      category: goal.category || 'saving',
      status: goal.status || 'active',
    });
    setShowModal(true);
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Are you sure you want to delete this goal?')) {
      return;
    }
    
    try {
      await deleteGoal(() => goalsAPI.delete(id));
      loadGoalsData();
    } catch (error) {
      console.error('Error deleting goal:', error);
    }
  };

  const resetForm = () => {
    setFormData({
      title: '',
      description: '',
      target_amount: '',
      current_amount: '0',
      start_date: '',
      end_date: '',
      category: 'saving',
      status: 'active',
    });
    setFormErrors({});
    setEditingGoal(null);
    setShowModal(false);
  };

  const resetFilters = () => {
    setSearchTerm('');
    setStatusFilter('');
    setCategoryFilter('');
    setStartDateAfter('');
    setStartDateBefore('');
    setMinTarget(undefined);
    setMaxTarget(undefined);
  };

  const filteredGoals = useMemo(() => {
    return goals;
  }, [goals]);

  if (loading && goals.length === 0) {
    return (
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-8">Goals</h1>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3].map((i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
      </div>
    );
  }

  return (
    <ErrorBoundary>
      <div className="container mx-auto px-4 py-8">
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-3xl font-bold">Goals</h1>
          <button
            onClick={() => {
              resetForm();
              setShowModal(true);
            }}
            className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 transition-colors shadow-md hover:shadow-lg"
          >
            + Add Goal
          </button>
        </div>

        <FilterBar
          filters={{
            search: {
              placeholder: 'Search goals...',
              value: searchTerm,
              onChange: setSearchTerm,
            },
            select: [
              {
                name: 'status',
                label: 'Status',
                options: [
                  { value: '', label: 'All' },
                  { value: 'active', label: 'Active' },
                  { value: 'achieved', label: 'Achieved' },
                  { value: 'failed', label: 'Failed' },
                ],
                value: statusFilter,
                onChange: setStatusFilter,
              },
              {
                name: 'category',
                label: 'Category',
                options: [
                  { value: '', label: 'All' },
                  { value: 'saving', label: 'Saving' },
                  { value: 'income', label: 'Income' },
                  { value: 'expense_reduction', label: 'Expense Reduction' },
                ],
                value: categoryFilter,
                onChange: setCategoryFilter,
              },
            ],
            dateRange: {
              startDate: startDateAfter,
              endDate: startDateBefore,
              onStartDateChange: setStartDateAfter,
              onEndDateChange: setStartDateBefore,
            },
            numberRange: [
              {
                name: 'target',
                label: 'Target Amount',
                min: 0,
                max: 1000000,
                value: { min: minTarget, max: maxTarget },
                onChange: (value) => {
                  setMinTarget(value.min);
                  setMaxTarget(value.max);
                },
              },
            ],
          }}
          onReset={resetFilters}
        />

        {filteredGoals.length === 0 ? (
          <div className="text-center py-12 bg-white rounded-lg shadow">
            <p className="text-gray-500 mb-4 text-lg">
              {goals.length === 0 ? 'No goals yet. Create your first goal!' : 'No goals match your filters'}
            </p>
            {goals.length === 0 && (
              <button
                onClick={() => {
                  resetForm();
                  setShowModal(true);
                }}
                className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 transition-colors"
              >
                Create Goal
              </button>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredGoals.map((goal: any) => (
              <div key={goal.id} className="relative group">
                <GoalCard goal={goal} />
                <div className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity flex gap-2">
                  <button
                    onClick={() => handleEdit(goal)}
                    className="bg-blue-500 text-white p-2 rounded hover:bg-blue-600 transition-colors"
                    title="Edit"
                  >
                    ✏️
                  </button>
                  <button
                    onClick={() => handleDelete(goal.id)}
                    className="bg-red-500 text-white p-2 rounded hover:bg-red-600 transition-colors"
                    title="Delete"
                  >
                    🗑️
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {showModal && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
            <div className="bg-white p-6 rounded-lg w-full max-w-md max-h-[90vh] overflow-y-auto shadow-xl">
              <h2 className="text-2xl font-bold mb-4">
                {editingGoal ? 'Edit Goal' : 'Add New Goal'}
              </h2>
              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <label className="block mb-2 font-medium">Title *</label>
                  <input
                    type="text"
                    value={formData.title}
                    onChange={(e) => {
                      setFormData({ ...formData, title: e.target.value });
                      if (formErrors.title) setFormErrors({ ...formErrors, title: '' });
                    }}
                    className={`w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 ${
                      formErrors.title ? 'border-red-500 focus:ring-red-500' : 'focus:ring-blue-500'
                    }`}
                    required
                  />
                  {formErrors.title && (
                    <p className="text-red-500 text-sm mt-1">{formErrors.title}</p>
                  )}
                </div>
                
                <div>
                  <label className="block mb-2 font-medium">Description</label>
                  <textarea
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    className="w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    rows={3}
                  />
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block mb-2 font-medium">Target Amount *</label>
                    <input
                      type="number"
                      value={formData.target_amount}
                      onChange={(e) => {
                        setFormData({ ...formData, target_amount: e.target.value });
                        if (formErrors.target_amount) setFormErrors({ ...formErrors, target_amount: '' });
                      }}
                      className={`w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 ${
                        formErrors.target_amount ? 'border-red-500 focus:ring-red-500' : 'focus:ring-blue-500'
                      }`}
                      required
                      step="0.01"
                      min="0.01"
                    />
                    {formErrors.target_amount && (
                      <p className="text-red-500 text-sm mt-1">{formErrors.target_amount}</p>
                    )}
                  </div>
                  <div>
                    <label className="block mb-2 font-medium">Current Amount</label>
                    <input
                      type="number"
                      value={formData.current_amount}
                      onChange={(e) => {
                        setFormData({ ...formData, current_amount: e.target.value });
                        if (formErrors.current_amount) setFormErrors({ ...formErrors, current_amount: '' });
                      }}
                      className={`w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 ${
                        formErrors.current_amount ? 'border-red-500 focus:ring-red-500' : 'focus:ring-blue-500'
                      }`}
                      step="0.01"
                      min="0"
                    />
                    {formErrors.current_amount && (
                      <p className="text-red-500 text-sm mt-1">{formErrors.current_amount}</p>
                    )}
                  </div>
                </div>
                
                <div>
                  <label className="block mb-2 font-medium">Category</label>
                  <select
                    value={formData.category}
                    onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                    className="w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="saving">Saving</option>
                    <option value="income">Income</option>
                    <option value="expense_reduction">Expense Reduction</option>
                  </select>
                </div>
                
                <div>
                  <label className="block mb-2 font-medium">Status</label>
                  <select
                    value={formData.status}
                    onChange={(e) => setFormData({ ...formData, status: e.target.value })}
                    className="w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="active">Active</option>
                    <option value="achieved">Achieved</option>
                    <option value="failed">Failed</option>
                  </select>
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block mb-2 font-medium">Start Date *</label>
                    <input
                      type="date"
                      value={formData.start_date}
                      onChange={(e) => {
                        setFormData({ ...formData, start_date: e.target.value });
                        if (formErrors.start_date) setFormErrors({ ...formErrors, start_date: '' });
                      }}
                      className={`w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 ${
                        formErrors.start_date ? 'border-red-500 focus:ring-red-500' : 'focus:ring-blue-500'
                      }`}
                      required
                    />
                    {formErrors.start_date && (
                      <p className="text-red-500 text-sm mt-1">{formErrors.start_date}</p>
                    )}
                  </div>
                  <div>
                    <label className="block mb-2 font-medium">End Date *</label>
                    <input
                      type="date"
                      value={formData.end_date}
                      onChange={(e) => {
                        setFormData({ ...formData, end_date: e.target.value });
                        if (formErrors.end_date) setFormErrors({ ...formErrors, end_date: '' });
                      }}
                      className={`w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 ${
                        formErrors.end_date ? 'border-red-500 focus:ring-red-500' : 'focus:ring-blue-500'
                      }`}
                      required
                    />
                    {formErrors.end_date && (
                      <p className="text-red-500 text-sm mt-1">{formErrors.end_date}</p>
                    )}
                  </div>
                </div>
                
                <div className="flex gap-2 pt-4">
                  <button
                    type="submit"
                    disabled={creating || updating}
                    className="flex-1 bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    {creating || updating ? 'Saving...' : editingGoal ? 'Update' : 'Create'}
                  </button>
                  <button
                    type="button"
                    onClick={resetForm}
                    className="flex-1 bg-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-400 transition-colors"
                  >
                    Cancel
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </ErrorBoundary>
  );
}
