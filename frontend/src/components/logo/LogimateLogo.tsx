/**
 * Complete LOGIMATE logo with dark/light theme support.
 */
interface LogimateLogoProps {
  /** Size variant for different contexts (login hero vs header). */
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

const sizeConfig = {
  sm: {
    height: 'h-12',
    width: 'w-auto',
  },
  md: {
    height: 'h-20',
    width: 'w-auto',
  },
  lg: {
    height: '',
    width: 'w-auto',
  },
};

export function LogimateLogo({ size = 'lg', className = '' }: LogimateLogoProps) {
  const config = sizeConfig[size];

  return (
    <img
      src="/svgs/LOGO.svg"
      alt="LOGIMATE - Partner In Every Move"
      className={`${config.height} ${config.width} object-contain shrink-0 dark:invert dark:hue-rotate-180 ${className}`}
    />
  );
}
