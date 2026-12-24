"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { cn } from "~/lib/cn";

/**
 * A header nav cell that marks itself as the current page, for its own
 * route and every route under it (/history/<id> keeps History current),
 * with a pen bar along the header's bottom rule.
 */
export function NavLink({
  href,
  className,
  children,
}: {
  href: string;
  className?: string;
  children: ReactNode;
}) {
  const pathname = usePathname();
  const current = pathname === href || pathname.startsWith(`${href}/`);

  return (
    <Link
      href={href}
      aria-current={current ? "page" : undefined}
      className={cn(
        className,
        current &&
          "relative text-pen after:absolute after:inset-x-0 after:-bottom-px after:h-0.75 after:bg-pen",
      )}
    >
      {children}
    </Link>
  );
}
