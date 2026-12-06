import { createContext, useCallback, useContext, useRef, useState, type ReactNode } from 'react';
import { Icon } from './Icons';

type ToastVariant = 'success' | 'error' | 'info';

type ToastInput = {
  title: string;
  message?: string;
  variant?: ToastVariant;
};

type ToastItem = ToastInput & { id: number; variant: ToastVariant };

type ToastContextValue = {
  toast: (input: ToastInput) => void;
  success: (title: string, message?: string) => void;
  error: (title: string, message?: string) => void;
  info: (title: string, message?: string) => void;
};

const ToastContext = createContext<ToastContextValue | null>(null);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const counter = useRef(0);

  const dismiss = useCallback((id: number) => {
    setItems((current) => current.filter((item) => item.id !== id));
  }, []);

  const toast = useCallback((input: ToastInput) => {
    counter.current += 1;
    const item: ToastItem = {
      id: counter.current,
      variant: input.variant ?? 'info',
      title: input.title,
      message: input.message,
    };
    setItems((current) => [...current.slice(-3), item]);
    window.setTimeout(() => dismiss(item.id), 5200);
  }, [dismiss]);

  const success = useCallback((title: string, message?: string) => toast({ title, message, variant: 'success' }), [toast]);
  const error = useCallback((title: string, message?: string) => toast({ title, message, variant: 'error' }), [toast]);
  const info = useCallback((title: string, message?: string) => toast({ title, message, variant: 'info' }), [toast]);

  return (
    <ToastContext.Provider value={{ toast, success, error, info }}>
      {children}
      <div className="toast-stack" aria-live="polite" aria-atomic="false">
        {items.map((item) => (
          <div key={item.id} className={`toast toast-${item.variant}`} role="status">
            <span className="toast-icon">
              <Icon name={item.variant === 'success' ? 'check' : item.variant === 'error' ? 'alert' : 'info'} size={17} />
            </span>
            <div className="toast-copy">
              <strong>{item.title}</strong>
              {item.message && <span>{item.message}</span>}
            </div>
            <button className="toast-close" onClick={() => dismiss(item.id)} aria-label="Dismiss notification">
              <Icon name="close" size={15} />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastContextValue {
  const context = useContext(ToastContext);
  if (!context) throw new Error('useToast must be used inside ToastProvider');
  return context;
}
