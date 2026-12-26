import { initTRPC, TRPCError } from '@trpc/server';
import { z } from 'zod';

export interface Context { tenant: string | null }
const t = initTRPC.context<Context>().create();
const authenticated = t.procedure.use(({ ctx, next }) => {
  if (!ctx.tenant) throw new TRPCError({ code: 'UNAUTHORIZED' });
  return next({ ctx: { tenant: ctx.tenant } });
});
const accounts = [
  { id: 1, tenant: 'A', name: 'Ada', internalNote: 'never return this' },
  { id: 2, tenant: 'B', name: 'Ben', internalNote: 'also private' },
];
export const appRouter = t.router({
  account: authenticated
    .input(z.object({ id: z.number().int().positive() }))
    .output(z.object({ id: z.number().int(), name: z.string() }))
    .query(({ input, ctx }) => {
      const row = accounts.find(x => x.id === input.id && x.tenant === ctx.tenant);
      if (!row) throw new TRPCError({ code: 'NOT_FOUND' });
      // The output schema projects away tenant and internalNote.
      return row;
    }),
  brokenOutput: authenticated
    .output(z.object({ name: z.string() }))
    .query(() => {
      // Demonstrates a database/legacy JS value that escapes static guarantees.
      const row: any = { name: 42 };
      return row;
    }),
});
export type AppRouter = typeof appRouter;
