import { inject } from 'vue'

export const batchWorkspaceKey = Symbol('batchWorkspace')

export function useBatchWorkspaceContext() {
  const context = inject(batchWorkspaceKey)
  if (!context) {
    throw new Error('Batch workspace context is not provided')
  }
  return context
}
