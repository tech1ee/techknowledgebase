import type { AppRouter } from './router.js';
import { createTRPCClient, httpLink } from '@trpc/client';

export function makeClient(url: string, token: string) {
  return createTRPCClient<AppRouter>({
    links: [httpLink({url, headers: {'authorization': `Bearer ${token}`}})],
  });
}

// Compiled but never called. An unused @ts-expect-error is a compiler error:
// removing the router's input/output type constraint must break this check.
export async function compileTimeContract(client: ReturnType<typeof makeClient>) {
  // @ts-expect-error String is not a valid numeric account ID.
  await client.account.query({ id: '1' });
  const account = await client.account.query({ id: 1 });
  // @ts-expect-error Private database fields are absent from the public output.
  account.internalNote;
  return account.name.toUpperCase();
}
