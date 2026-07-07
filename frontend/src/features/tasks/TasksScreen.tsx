import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion, AnimatePresence } from 'framer-motion';
import { Plus, Trash2, GripVertical } from 'lucide-react';
import { tasksApi } from '@/api';
import { Card } from '@/components/Card';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { Input } from '@/components/Input';
import { useNotifications } from '@/components/NotificationContainer';
import type { Task } from '@/types';

const columns = ['pending', 'in_progress', 'done'];
const labels: Record<string, string> = { pending: 'To Do', in_progress: 'In Progress', done: 'Done' };

export function TasksScreen() {
  const queryClient = useQueryClient();
  const { show } = useNotifications();
  const [showAdd, setShowAdd] = useState(false);
  const [newTask, setNewTask] = useState({ meeting_id: '', description: '', priority: 'medium', assignee_name: '' });

  const { data: tasks = [] } = useQuery({
    queryKey: ['tasks', 'all'],
    queryFn: () => tasksApi.list({ limit: 200 }).then((r) => r.data),
    refetchInterval: 15_000,
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: { status?: string; priority?: string } }) =>
      tasksApi.update(id, data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['tasks'] }),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => tasksApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      show({ type: 'success', title: 'Task deleted' });
    },
  });

  const createMutation = useMutation({
    mutationFn: (data: typeof newTask) => tasksApi.create(data as any),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      show({ type: 'success', title: 'Task created' });
      setShowAdd(false);
      setNewTask({ meeting_id: '', description: '', priority: 'medium', assignee_name: '' });
    },
  });

  const moveTo = (taskId: string, status: string) => {
    updateMutation.mutate({ id: taskId, data: { status } });
  };

  return (
    <div className="h-full flex flex-col">
      <div className="h-14 flex items-center justify-between px-6 border-b border-[var(--color-outline)]">
        <div>
          <h1 className="text-lg font-bold">Tasks</h1>
          <p className="text-xs text-[var(--color-on-surface-variant)]">{tasks.length} total</p>
        </div>
        <Button size="sm" icon={<Plus size={16} />} onClick={() => setShowAdd(!showAdd)}>New Task</Button>
      </div>

      <AnimatePresence>
        {showAdd && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="border-b border-[var(--color-outline)] overflow-hidden"
          >
            <div className="p-4 flex gap-3 items-end">
              <Input label="Meeting ID" placeholder="UUID" value={newTask.meeting_id} onChange={(e) => setNewTask({ ...newTask, meeting_id: e.target.value })} className="flex-1" />
              <Input label="Description" placeholder="Task description" value={newTask.description} onChange={(e) => setNewTask({ ...newTask, description: e.target.value })} className="flex-[2]" />
              <div className="flex flex-col gap-1.5">
                <label className="text-xs font-medium text-[var(--color-on-surface-variant)]">Priority</label>
                <select
                  value={newTask.priority}
                  onChange={(e) => setNewTask({ ...newTask, priority: e.target.value })}
                  className="h-10 px-3 rounded-lg bg-[var(--color-surface-hover)] border border-[var(--color-outline)] text-sm"
                >
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>
              </div>
              <Input label="Assignee" placeholder="Name" value={newTask.assignee_name} onChange={(e) => setNewTask({ ...newTask, assignee_name: e.target.value })} />
              <Button size="md" loading={createMutation.isPending} onClick={() => createMutation.mutate(newTask)}>Add</Button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="flex-1 overflow-y-auto p-6">
        <div className="grid grid-cols-3 gap-4">
          {columns.map((col) => (
            <div key={col}>
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-semibold">{labels[col]}</h3>
                <Badge label={tasks.filter((t) => t.status === col).length.toString()} size="sm" />
              </div>
              <div className="space-y-2">
                {tasks.filter((t) => t.status === col).map((task: Task) => (
                  <motion.div key={task.id} layout initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                    <Card className="p-3 group cursor-grab">
                      <div className="flex items-start gap-2">
                        <GripVertical size={14} className="text-[var(--color-on-surface-variant)] opacity-0 group-hover:opacity-100 mt-0.5" />
                        <div className="flex-1 min-w-0">
                          <p className="text-sm">{task.description}</p>
                          <div className="flex items-center gap-2 mt-2">
                            <Badge label={task.priority} variant={task.priority === 'high' ? 'error' : task.priority === 'medium' ? 'warning' : 'success'} size="sm" />
                            {task.assignee_name && <span className="text-xs text-[var(--color-on-surface-variant)]">@{task.assignee_name}</span>}
                          </div>
                          <div className="flex items-center gap-1 mt-2 opacity-0 group-hover:opacity-100 transition-opacity">
                            {columns.filter((c) => c !== col).map((c) => (
                              <button
                                key={c}
                                onClick={() => moveTo(task.id, c)}
                                className="text-[10px] px-2 h-5 rounded bg-[var(--color-surface-hover)] text-[var(--color-on-surface-variant)] hover:bg-[var(--color-primary)]/10 hover:text-[var(--color-primary)]"
                              >
                                → {labels[c]}
                              </button>
                            ))}
                            <button
                              onClick={() => deleteMutation.mutate(task.id)}
                              className="text-[10px] px-2 h-5 rounded bg-[var(--color-surface-hover)] text-[var(--color-on-surface-variant)] hover:text-[var(--color-error)]"
                            >
                              <Trash2 size={12} />
                            </button>
                          </div>
                        </div>
                      </div>
                    </Card>
                  </motion.div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
