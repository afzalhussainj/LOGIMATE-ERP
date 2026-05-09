import React, { forwardRef } from 'react';
import type { LucideIcon } from 'lucide-react';

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  icon?: LucideIcon;
  rightElement?: React.ReactNode;
  label?: string;
  error?: string;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ className, icon: Icon, rightElement, label, error, ...props }, ref) => {
    return (
      <div className="w-full relative">
        {label && (
          <label className="block text-sm font-medium text-gray-900 dark:text-white mb-1.5">
            {label}
          </label>
        )}
        <div className="relative group">
          {Icon && (
            <div className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none transition-colors group-focus-within:text-gray-600">
              <Icon className="h-5 w-5" strokeWidth={1.5} />
            </div>
          )}
          <input
            ref={ref}
            className={`
              w-full bg-white text-gray-900 placeholder:text-gray-500
              rounded-lg border border-black ring-0 focus:ring-2 focus:ring-blue-400
              py-3 ${Icon ? 'pl-10' : 'pl-4'} ${rightElement ? 'pr-12' : 'pr-4'}
              text-base transition-all duration-200
              ${className ?? ''}
            `}
            {...props}
          />
          {rightElement && (
            <div className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400">
              {rightElement}
            </div>
          )}
        </div>
        {error && (
          <p className="mt-1 text-xs font-medium text-red-500 dark:text-red-400">
            {error}
          </p>
        )}
      </div>
    );
  }
);
Input.displayName = 'Input';
