import Link from "next/link";

import { signOut } from "~/app/(app)/auth/actions";
import { Button } from "~/app/_components/ui/Button";
import { getCurrentUser } from "~/server/auth";

/** Header controls. Reads the session, so render it inside <Suspense>. */
export async function UserMenu() {
  const user = await getCurrentUser();

  if (!user) {
    return (
      <nav className="flex items-center gap-2">
        <Link
          href="/login"
          className="rounded-lg px-3 py-1.5 text-sm font-medium hover:bg-surface-muted"
        >
          Log in
        </Link>
        <Link
          href="/signup"
          className="rounded-lg bg-accent px-3 py-1.5 text-sm font-medium text-accent-foreground hover:bg-accent-hover"
        >
          Sign up
        </Link>
      </nav>
    );
  }

  return (
    <nav className="flex items-center gap-2">
      <Link
        href="/account"
        className="max-w-48 truncate rounded-lg px-3 py-1.5 text-sm text-muted hover:bg-surface-muted hover:text-foreground"
      >
        {user.email ?? "Account"}
      </Link>
      <form action={signOut}>
        <Button type="submit" variant="ghost" size="sm">
          Log out
        </Button>
      </form>
    </nav>
  );
}
