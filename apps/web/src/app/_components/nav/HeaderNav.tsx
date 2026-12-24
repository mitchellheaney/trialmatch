import Link from "next/link";

import { signOut } from "~/app/(app)/auth/actions";
import { NavLink } from "~/app/_components/nav/NavLink";
import { Stamp } from "~/app/_components/ui/Stamp";
import { getCurrentUser } from "~/server/auth";

// Tighter below sm so the signed-in row fits a 360px phone.
const cell =
  "flex items-center border-l border-rule px-2.5 text-sm font-medium whitespace-nowrap transition-colors hover:bg-field hover:text-pen max-[359px]:px-1.5 sm:px-5";

/**
 * The header row after the wordmark: the main nav beside it when signed in,
 * and the account cells at the far right. Reads the session, so render it
 * inside <Suspense>.
 */
export async function HeaderNav() {
  const user = await getCurrentUser();

  if (!user) {
    return (
      <div className="flex">
        <nav aria-label="Account" className="ml-auto flex">
          <Link href="/login" className={cell}>
            Log in
          </Link>
          <div className="flex items-center border-l border-rule px-3 sm:px-4">
            <Stamp href="/signup" size="sm">
              Sign up
            </Stamp>
          </div>
        </nav>
      </div>
    );
  }

  return (
    <div className="flex">
      <nav aria-label="Main" className="flex md:border-r md:border-rule">
        <NavLink href="/match" className={cell}>
          Find trials
        </NavLink>
        <NavLink href="/history" className={cell}>
          History
        </NavLink>
      </nav>
      <nav aria-label="Account" className="ml-auto flex">
        <Link
          href="/account"
          className={`${cell} hidden max-w-60 md:flex`}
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
    </div>
  );
}
