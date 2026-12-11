import '@testing-library/jest-dom/vitest';
import { vi } from 'vitest';

// Some legacy test stubs were written against Jest's global `jest`. Alias it to
// Vitest's `vi` so they keep working without a rewrite.
// @ts-expect-error - expose jest compatibility shim
globalThis.jest = vi;

// jsdom does not implement object URLs; stub them for export/download code.
if (!globalThis.URL.createObjectURL) {
  globalThis.URL.createObjectURL = vi.fn(() => 'blob:mock');
}
if (!globalThis.URL.revokeObjectURL) {
  globalThis.URL.revokeObjectURL = vi.fn();
}
