interface SwitchProps {
  checked: boolean;
  onCheckedChange: (checked: boolean) => void;
  label?: string;
  isDark?: boolean;
}

export function Switch({
  checked,
  onCheckedChange,
  label,
  isDark = true,
}: SwitchProps) {
  return (
    <div className="flex items-center gap-3">
      {label && (
        <span
          className={`text-sm transition-colors duration-300 ${isDark ? 'text-white' : 'text-gray-700'}`}
        >
          {label}
        </span>
      )}
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        onClick={() => onCheckedChange(!checked)}
        className={`
          relative inline-flex h-6 w-11 shrink-0 cursor-pointer rounded-full border-2 border-transparent 
          transition-colors duration-200 ease-in-out focus:outline-none focus-visible:ring-2 
          focus-visible:ring-white/75
          ${checked ? 'bg-blue-500' : 'bg-gray-400'}
        `}
      >
        <span className="sr-only">Use setting</span>
        <span
          aria-hidden="true"
          className={`
            pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow-lg ring-0 
            transition duration-200 ease-in-out
            ${checked ? 'translate-x-5' : 'translate-x-0'}
          `}
        />
      </button>
    </div>
  );
}
