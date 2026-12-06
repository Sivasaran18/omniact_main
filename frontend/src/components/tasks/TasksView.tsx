import React, { useEffect, useState } from 'react';
import { CheckSquare, Square, Trash2, Plus, Calendar, CheckCircle2, Clock, CalendarClock } from 'lucide-react';
import { api } from '../../api/client';
import { TaskItem } from '../../types';
import { useApp } from '../../context/AppContext';

export const TasksView: React.FC = () => {
  const { setCurrentView } = useApp();
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [filter, setFilter] = useState<'all' | 'pending' | 'completed'>('all');
  const [newTitle, setNewTitle] = useState('');
  const [newDue, setNewDue] = useState('');
  const [loading, setLoading] = useState(false);

  const fetchTasks = async () => {
    setLoading(true);
    try {
      const res = await api.getTasks(filter);
      setTasks(res.tasks || []);
    } catch (err) {
      console.error('Failed to fetch tasks:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTasks();
  }, [filter]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;
    try {
      await api.createTask(newTitle.trim(), newDue.trim());
      setNewTitle('');
      setNewDue('');
      fetchTasks();
    } catch (err) {
      console.error('Failed to create task:', err);
    }
  };

  const handleToggleComplete = async (taskId: number, currentDone: number) => {
    if (currentDone === 1) return;
    try {
      await api.completeTask(taskId);
      fetchTasks();
    } catch (err) {
      console.error('Failed to complete task:', err);
    }
  };

  const handleDelete = async (taskId: number) => {
    try {
      await api.deleteTask(taskId);
      fetchTasks();
    } catch (err) {
      console.error('Failed to delete task:', err);
    }
  };

  const pendingCount = tasks.filter(t => t.done === 0).length;
  const completedCount = tasks.filter(t => t.done === 1).length;

  return (
    <div className="flex-1 flex flex-col h-full bg-[#F8FAFC] dark:bg-[#1B222B] overflow-hidden">
      {/* Header bar */}
      <div className="px-6 py-3.5 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between bg-white dark:bg-[#242D38]">
        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-1 bg-[#F1F5F9] dark:bg-[#2E3A48] p-1 rounded-xl border border-[#E2E8F0] dark:border-[#354252] text-xs">
            {(['all', 'pending', 'completed'] as const).map(tab => (
              <button
                key={tab}
                onClick={() => setFilter(tab)}
                className={`px-3 py-1 rounded-lg font-semibold capitalize transition-all ${
                  filter === tab
                    ? 'bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] shadow-2xs'
                    : 'text-[#475569] hover:text-[#0D1117] dark:text-[#B1BDCA] dark:hover:text-white'
                }`}
              >
                {tab}
              </button>
            ))}
          </div>

          <div className="hidden sm:flex items-center space-x-3 text-xs text-[#475569] dark:text-[#B1BDCA]">
            <span className="flex items-center space-x-1 font-medium">
              <Clock className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400" />
              <span>{pendingCount} Pending</span>
            </span>
            <span className="flex items-center space-x-1 font-medium">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
              <span>{completedCount} Completed</span>
            </span>
          </div>
        </div>

        <button
          onClick={() => setCurrentView('automations')}
          className="px-3 py-1.5 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#2E3A48] hover:bg-[#F1F5F9] dark:hover:bg-[#232630] text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA] transition-colors flex items-center space-x-1.5 shadow-2xs"
          title="Open Autonomous Background Automations & Scheduler"
        >
          <CalendarClock className="w-3.5 h-3.5 text-[#2563EB] dark:text-[#3B82F6]" />
          <span>Automations Hub</span>
        </button>
      </div>

      {/* Task Creation Input */}
      <div className="p-6 border-b border-[#E2E8F0] dark:border-[#354252] bg-white/60 dark:bg-[#242D38]/60 backdrop-blur-xs">
        <form onSubmit={handleCreate} className="max-w-4xl mx-auto flex flex-col sm:flex-row items-center gap-2.5">
          <input
            type="text"
            placeholder="Assign task to OMNIACT (e.g. 'Audit client presentation deck')..."
            value={newTitle}
            onChange={e => setNewTitle(e.target.value)}
            className="flex-1 w-full text-xs sm:text-sm px-4 py-2.5 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] focus:border-[#2563EB] text-[#0D1117] dark:text-[#F5F7FA] placeholder-[#8A9096] focus:outline-none shadow-2xs"
          />
          <div className="flex items-center space-x-2 w-full sm:w-auto">
            <input
              type="text"
              placeholder="Due date (optional)"
              value={newDue}
              onChange={e => setNewDue(e.target.value)}
              className="w-full sm:w-44 text-xs px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] focus:border-[#2563EB] text-[#0D1117] dark:text-[#F5F7FA] placeholder-[#8A9096] focus:outline-none shadow-2xs"
            />
            <button
              type="submit"
              disabled={!newTitle.trim()}
              className="px-4 py-2.5 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] disabled:opacity-40 text-white transition-colors flex items-center space-x-1.5 flex-shrink-0 shadow-2xs"
            >
              <Plus className="w-4 h-4" />
              <span>Add</span>
            </button>
          </div>
        </form>
      </div>

      {/* Tasks List */}
      <div className="flex-1 overflow-y-auto p-6">
        <div className="max-w-4xl mx-auto space-y-2">
          {loading ? (
            <div className="text-center py-12 text-xs text-[#8C959F]">Loading verified tasks from SQLite...</div>
          ) : tasks.length === 0 ? (
            <div className="text-center py-16">
              <CheckSquare className="w-9 h-9 text-[#D1D5DB] dark:text-zinc-700 mx-auto mb-2" />
              <p className="text-xs font-medium text-[#8C959F]">No tasks in this view.</p>
            </div>
          ) : (
            tasks.map(task => {
              const isDone = task.done === 1;
              return (
                <div
                  key={task.id}
                  className={`flex items-center justify-between p-4 rounded-xl border transition-all text-xs ${
                    isDone
                      ? 'bg-[#F1F5F9]/60 dark:bg-[#242D38]/60 border-[#E2E8F0] dark:border-[#354252] text-[#8C959F] line-through'
                      : 'bg-white dark:bg-[#242D38] border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] hover:border-[#2563EB]/40 shadow-2xs'
                  }`}
                >
                  <div className="flex items-center space-x-3.5 truncate">
                    <button
                      onClick={() => handleToggleComplete(task.id, task.done)}
                      className="text-[#475569] hover:text-emerald-600 transition-colors flex-shrink-0"
                    >
                      {isDone ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                      ) : (
                        <Square className="w-4 h-4 hover:border-[#2563EB]" />
                      )}
                    </button>
                    <span className="truncate font-semibold sm:text-xs">{task.title}</span>
                  </div>

                  <div className="flex items-center space-x-3 flex-shrink-0 ml-3">
                    {task.due_text && (
                      <span className="flex items-center space-x-1 text-[11px] text-[#475569] dark:text-[#B1BDCA] bg-[#F1F5F9] dark:bg-[#2E3A48] px-2 py-0.5 rounded-md font-medium border border-[#E2E8F0] dark:border-[#354252]">
                        <Calendar className="w-3 h-3 text-[#2563EB] dark:text-[#3B82F6]" />
                        <span>{task.due_text}</span>
                      </span>
                    )}
                    <button
                      onClick={() => handleDelete(task.id)}
                      className="p-1 rounded text-[#8C959F] hover:text-rose-600 transition-colors"
                      title="Delete task"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
};
