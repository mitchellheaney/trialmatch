"use server";

import { redirect } from "next/navigation";

import { createClient } from "~/server/supabase/server";

/** A Server Action, so Next's origin check protects it from CSRF. */
export async function signOut() {
  const supabase = await createClient();
  await supabase.auth.signOut();
  redirect("/");
}
