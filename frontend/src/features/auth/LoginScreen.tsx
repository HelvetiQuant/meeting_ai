import { useState } from 'react';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import { Mail, Lock, User as UserIcon, ArrowRight, Eye, EyeOff, Mic } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Button } from '@/components/Button';
import { Input } from '@/components/Input';
import { useAuthStore } from '@/stores/authStore';
import { useNotifications } from '@/components/NotificationContainer';

const loginSchema = z.object({
  email: z.string().email('Invalid email'),
  password: z.string().min(6, 'Min 6 characters'),
});

const registerSchema = z.object({
  email: z.string().email('Invalid email'),
  password: z.string().min(6, 'Min 6 characters'),
  fullName: z.string().min(2, 'Min 2 characters'),
});

type LoginForm = z.infer<typeof loginSchema>;
type RegisterForm = z.infer<typeof registerSchema>;

export function LoginScreen() {
  const [isRegister, setIsRegister] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const { login, register: registerFn, isLoading } = useAuthStore();
  const { show } = useNotifications();
  const navigate = useNavigate();

  const { register, handleSubmit, formState: { errors } } = useForm<LoginForm & RegisterForm>({
    resolver: zodResolver(isRegister ? registerSchema : loginSchema),
  });

  const onSubmit = async (data: LoginForm & RegisterForm) => {
    try {
      if (isRegister) {
        await registerFn(data.email, data.password, data.fullName);
      } else {
        await login(data.email, data.password);
      }
      show({ type: 'success', title: 'Welcome to MeetingAI', message: 'Login successful' });
      navigate('/dashboard');
    } catch {
      show({ type: 'error', title: 'Authentication failed', message: 'Check your credentials' });
    }
  };

  return (
    <div className="h-full w-full flex items-center justify-center gradient-mesh relative overflow-hidden">
      {/* Ambient orbs */}
      <motion.div
        animate={{ x: [0, 100, 0], y: [0, -50, 0] }}
        transition={{ duration: 20, repeat: Infinity, ease: 'linear' }}
        className="absolute w-96 h-96 rounded-full bg-[var(--color-primary)]/10 blur-3xl pointer-events-none select-none z-0"
      />
      <motion.div
        animate={{ x: [0, -80, 0], y: [0, 60, 0] }}
        transition={{ duration: 25, repeat: Infinity, ease: 'linear' }}
        className="absolute right-0 bottom-0 w-80 h-80 rounded-full bg-[var(--color-accent)]/8 blur-3xl pointer-events-none select-none z-0"
      />

      <motion.div
        initial={{ opacity: 0, y: 20, scale: 0.96 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.5, ease: [0.2, 0, 0, 1] }}
        className="relative z-10 w-full max-w-md mx-4"
      >
        <div className="glass shadow-floating rounded-2xl p-8">
          {/* Logo */}
          <div className="flex flex-col items-center mb-8">
            <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-[var(--color-primary)] to-[var(--color-accent)] flex items-center justify-center shadow-elevated">
              <Mic size={28} className="text-white" />
            </div>
            <h1 className="mt-4 text-2xl font-bold tracking-tight">MeetingAI</h1>
            <p className="mt-1 text-sm text-[var(--color-on-surface-variant)]">
              Enterprise Meeting Intelligence
            </p>
          </div>

          {/* Toggle */}
          <div className="flex p-1 rounded-lg bg-[var(--color-surface-hover)] mb-6">
            <button
              onClick={() => setIsRegister(false)}
              className={`flex-1 h-9 rounded-md text-sm font-medium transition-all ${
                !isRegister ? 'bg-[var(--color-surface)] text-[var(--color-on-surface)] shadow-soft' : 'text-[var(--color-on-surface-variant)]'
              }`}
            >
              Sign In
            </button>
            <button
              onClick={() => setIsRegister(true)}
              className={`flex-1 h-9 rounded-md text-sm font-medium transition-all ${
                isRegister ? 'bg-[var(--color-surface)] text-[var(--color-on-surface)] shadow-soft' : 'text-[var(--color-on-surface-variant)]'
              }`}
            >
              Register
            </button>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            {isRegister && (
              <Input
                label="Full Name"
                placeholder="Mario Rossi"
                icon={<UserIcon size={16} />}
                error={errors.fullName?.message}
                {...register('fullName')}
              />
            )}
            <Input
              label="Email"
              type="email"
              placeholder="mario@example.com"
              icon={<Mail size={16} />}
              error={errors.email?.message}
              {...register('email')}
            />
            <div className="relative">
              <Input
                label="Password"
                type={showPassword ? 'text' : 'password'}
                placeholder="••••••••"
                icon={<Lock size={16} />}
                error={errors.password?.message}
                {...register('password')}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-9 text-[var(--color-on-surface-variant)] hover:text-[var(--color-on-surface)]"
              >
                {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>

            <Button type="submit" size="lg" loading={isLoading} className="w-full" icon={<ArrowRight size={18} />}>
              {isRegister ? 'Create Account' : 'Sign In'}
            </Button>
          </form>

          <p className="mt-6 text-center text-xs text-[var(--color-on-surface-variant)]">
            By continuing, you agree to our Terms & Privacy Policy
          </p>
        </div>
      </motion.div>
    </div>
  );
}

