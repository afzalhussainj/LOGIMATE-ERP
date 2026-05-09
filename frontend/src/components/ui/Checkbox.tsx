import React, { forwardRef } from 'react';
import { Check } from 'lucide-react';

interface CheckboxProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  isDark?: boolean;
}

export const Checkbox = forwardRef<HTMLInputElement, CheckboxProps>(function Checkbox(
  {
    label,
    className,
    isDark = true,
    ...props
  },
  ref
) {
  return (
    <label className="inline-flex items-center cursor-pointer group">
      <div className="relative flex items-center justify-center">
        <input ref={ref} type="checkbox" className="peer sr-only" {...props} />
        <div
          className={`h-5 w-5 border-2 rounded bg-transparent transition-all peer-checked:bg-blue-500 peer-checked:border-blue-500 ${isDark ? 'border-gray-400 group-hover:border-gray-300' : 'border-gray-500 group-hover:border-gray-600'}`}
        />
        <Check
          className="absolute h-3.5 w-3.5 text-white opacity-0 peer-checked:opacity-100 transition-opacity pointer-events-none"
          strokeWidth={3}
        />
      </div>
      {label && (
        <span
          className={`ml-2 text-sm transition-colors uppercase tracking-wider ${isDark ? 'text-gray-300 group-hover:text-white' : 'text-gray-700 group-hover:text-gray-900'}`}
        >
          {label}
        </span>
      )}
    </label>
  );
});
