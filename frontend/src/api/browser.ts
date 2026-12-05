import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from './client';

// Ẩn/Hiện trình duyệt tự động (2026-12-05).
export interface BrowserAttention {
  id: number;
  message: string;
  ts: number;
}

export interface BrowserState {
  hidden: boolean;
  windows: number;
  attention: BrowserAttention[];
  platform: string;
}

export function useBrowserState() {
  return useQuery<BrowserState>({
    queryKey: ['browser-state'],
    queryFn: async () => (await api.get('/api/browser/state')).data,
    refetchInterval: 3000,
    retry: false,
  });
}

export function useSetBrowserHidden() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (hidden: boolean) =>
      (await api.post('/api/browser/visibility', { hidden })).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['browser-state'] }),
  });
}
