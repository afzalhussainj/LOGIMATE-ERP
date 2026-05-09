import { useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { accountsApi } from '@/api/accounts';
import { foundationApi } from '@/api/foundation';

/** Shared chartofaccounts / foundation data for operational finance forms. */
export function useOperationalLookups() {
  const currencies = useQuery({
    queryKey: ['foundation', 'currencies'],
    queryFn: foundationApi.listCurrencies,
  });
  const jobs = useQuery({
    queryKey: ['foundation', 'jobs', 'all'],
    queryFn: () => foundationApi.listJobs({ page_size: 500 }),
  });
  const parties = useQuery({
    queryKey: ['foundation', 'parties', 'all'],
    queryFn: () => foundationApi.listParties({ page_size: 500 }),
  });
  const chart = useQuery({
    queryKey: ['accounts', 'chart', 'all'],
    queryFn: () => accountsApi.listChart({ page_size: 500 }),
  });

  const accounts = chart.data?.results ?? [];

  const buckets = useMemo(
    () => ({
      expenseAccounts: accounts.filter((a) => a.account_type === 'expense' && a.is_active),
      revenueAccounts: accounts.filter((a) => a.account_type === 'revenue' && a.is_active),
      payableCandidates: accounts.filter((a) => a.account_type === 'liability' && a.is_active),
      receivableCandidates: accounts.filter((a) => a.account_type === 'asset' && a.is_active),
    }),
    [accounts]
  );

  return {
    currencies: currencies.data ?? [],
    jobs: jobs.data?.results ?? [],
    parties: parties.data?.results ?? [],
    ...buckets,
    isLoading: currencies.isLoading || jobs.isLoading || parties.isLoading || chart.isLoading,
    isError: currencies.isError || jobs.isError || parties.isError || chart.isError,
  };
}
