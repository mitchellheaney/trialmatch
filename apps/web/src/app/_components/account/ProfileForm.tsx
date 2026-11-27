"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";

import { Button } from "~/app/_components/ui/Button";
import { FormMessage } from "~/app/_components/ui/FormMessage";
import { Input } from "~/app/_components/ui/Input";
import { Label } from "~/app/_components/ui/Label";
import { useTRPC } from "~/trpc/react";

export function ProfileForm({ fullName }: { fullName: string }) {
  const trpc = useTRPC();
  const queryClient = useQueryClient();
  const [saved, setSaved] = useState(false);

  const update = useMutation(
    trpc.profile.update.mutationOptions({
      onSuccess: async () => {
        setSaved(true);
        await queryClient.invalidateQueries({
          queryKey: trpc.profile.me.queryKey(),
        });
      },
    }),
  );

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaved(false);
    const form = new FormData(event.currentTarget);
    update.mutate({ fullName: String(form.get("fullName") ?? "") });
  }

  const error =
    update.error?.data?.code === "TOO_MANY_REQUESTS"
      ? update.error.message
      : update.error?.data?.code === "BAD_REQUEST"
        ? "Enter a name between 1 and 100 characters."
        : update.error
          ? "Couldn't save. Try again."
          : null;

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-4">
      <div className="flex flex-col gap-2">
        <Label htmlFor="fullName">Name</Label>
        <Input
          id="fullName"
          name="fullName"
          autoComplete="name"
          defaultValue={fullName}
          maxLength={100}
          required
        />
      </div>
      {error && <FormMessage tone="error">{error}</FormMessage>}
      {saved && !error && <FormMessage tone="success">Saved.</FormMessage>}
      <Button type="submit" disabled={update.isPending} className="self-start">
        {update.isPending ? "Saving…" : "Save"}
      </Button>
    </form>
  );
}
