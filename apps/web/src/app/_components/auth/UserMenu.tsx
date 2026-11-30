import Link from "next/link";

import { signOut } from "~/app/(app)/auth/actions";
import { Stamp } from "~/app/_components/ui/Stamp";
import { getCurrentUser } from "~/server/auth";

const cell =
  "flex items-center border-l border-rule px-4 text-sm font-medium transition-colors hover:bg-field hover:text-pen sm:px-5";

/**
 * The header's navigation cells. Reads the session, so render it inside
 * <Suspense>.
 */
export async function UserMenu() {
  const user = await getCurrentUser();

  if (!user) {
    return (
      <nav aria-label="Account" className="flex">
        <Link href="/login" className={cell}>
          Log in
        </Link>
        <div className="flex items-center border-l border-rule px-3 sm:px-4">
          <Stamp href="/signup" size="sm">
            Sign up
          </Stamp>
        </div>
      </nav>
    );
  }

  return (
    <nav aria-label="Account" className="flex">
      <Link href="/match" className={cell}>
        Find trials
      </Link>
      <Link
        href="/account"
        className={`${cell} hidden max-w-60 sm:flex`}
        title={user.email ?? undefined}
      >
        <span className="truncate text-ink-muted">
          {user.email ?? "Account"}
        </span>
      </Link>
      <form action={signOut} className="flex">
        <button type="submit" className={cell}>
          Log out
        </button>
      </form>
    </nav>
  );
}
