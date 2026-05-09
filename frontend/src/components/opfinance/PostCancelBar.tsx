import { Button } from '@/components/ui/Button';
import type { OperationalDocStatus } from '@/types/opfinance';

interface PostCancelBarProps {
  status: OperationalDocStatus;
  docLabel: string;
  onPost: () => Promise<unknown>;
  onCancel: () => Promise<unknown>;
  posting?: boolean;
  cancelling?: boolean;
}

/** Post / cancel actions with browser confirmation (shared across operational documents). */
export function PostCancelBar({
  status,
  docLabel,
  onPost,
  onCancel,
  posting,
  cancelling,
}: PostCancelBarProps) {
  if (status === 'cancelled') {
    return <p className="text-sm opacity-70">This document is cancelled.</p>;
  }

  return (
    <div className="flex flex-wrap gap-2 items-center">
      {status === 'draft' && (
        <Button
          type="button"
          isLoading={posting}
          onClick={async () => {
            if (!window.confirm(`Post ${docLabel}? This will create ledger entries.`)) return;
            await onPost();
          }}
        >
          Post to ledger
        </Button>
      )}
      {(status === 'draft' || status === 'posted') && (
        <Button
          type="button"
          variant="secondary"
          isLoading={cancelling}
          onClick={async () => {
            if (
              !window.confirm(
                `Cancel ${docLabel}? Posted documents will be reversed with an offsetting journal.`
              )
            )
              return;
            await onCancel();
          }}
        >
          Cancel document
        </Button>
      )}
    </div>
  );
}
