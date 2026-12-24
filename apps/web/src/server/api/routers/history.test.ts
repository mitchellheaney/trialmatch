import {
  CamelCasePlugin,
  type CompiledQuery,
  DummyDriver,
  Kysely,
  PostgresAdapter,
  PostgresIntrospector,
  PostgresQueryCompiler,
} from "kysely";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { DB } from "~/server/db/types";

vi.mock("~/env", () => ({ env: {} }));
// Loading the router builds the real clients; the tests pass their own context.
vi.mock("~/server/supabase/server", () => ({ createClient: vi.fn() }));
vi.mock("~/server/db", () => ({ db: null }));

const { createCaller } = await import("~/server/api/root");

const USER = { id: "8d3c2a1e-0f4b-4c5d-9e6f-7a8b9c0d1e2f", email: null };
const RUN_ID = "5b0e3c1f-8f0a-4d7e-9c55-2f7d0b6f9a10";
const CREATED_AT = new Date("2026-12-24T03:14:00Z");
const NOTE = "58-year-old woman with HER2-positive breast cancer.";
const TRIALS = [
  { nctId: "NCT07299825", title: "A HER2 trial", score: 0.53, criteria: [] },
];

const queries: CompiledQuery[] = [];
let rows: Record<string, unknown>[] = [];
let countRows: Record<string, unknown>[] = [];

/** Postgres stand-in that records each query and answers with `rows`, or `countRows` for a count. */
class FakeDriver extends DummyDriver {
  override async acquireConnection() {
    const connection = await super.acquireConnection();
    connection.executeQuery = async (query) => {
      queries.push(query);
      const answer = query.sql.includes("count(*)") ? countRows : rows;
      return { rows: answer as never[] };
    };
    return connection;
  }
}

const context = {
  db: new Kysely<DB>({
    dialect: {
      createAdapter: () => new PostgresAdapter(),
      createDriver: () => new FakeDriver(),
      createIntrospector: (db) => new PostgresIntrospector(db),
      createQueryCompiler: () => new PostgresQueryCompiler(),
    },
    plugins: [new CamelCasePlugin()],
  }),
  user: USER,
  headers: new Headers(),
};
const caller = createCaller(context);

beforeEach(() => {
  queries.length = 0;
  rows = [];
  countRows = [];
});

const pageQuery = () => queries.find((q) => !q.sql.includes("count(*)"))!;
const countQuery = () => queries.find((q) => q.sql.includes("count(*)"))!;

describe("history", () => {
  it("rejects a signed-out caller without querying", async () => {
    const signedOut = createCaller({ ...context, user: null });
    await expect(signedOut.history.list()).rejects.toMatchObject({
      code: "UNAUTHORIZED",
    });
    await expect(signedOut.history.get({ id: RUN_ID })).rejects.toMatchObject({
      code: "UNAUTHORIZED",
    });
    await expect(
      signedOut.history.remove({ id: RUN_ID }),
    ).rejects.toMatchObject({ code: "UNAUTHORIZED" });
    expect(queries).toEqual([]);
  });

  it("lists one page of only the caller's runs, newest first, with the total", async () => {
    rows = [
      { id: RUN_ID, title: "Woman", createdAt: CREATED_AT, trialCount: 1 },
    ];
    // pg returns count(*) as a string.
    countRows = [{ total: "63" }];

    await expect(
      caller.history.list({ page: 2, pageSize: 10 }),
    ).resolves.toEqual({
      runs: [
        { id: RUN_ID, title: "Woman", createdAt: CREATED_AT, trialCount: 1 },
      ],
      total: 63,
      page: 2,
      pageSize: 10,
    });
    const page = pageQuery();
    // The list stays light: no note and no trials.
    expect(page.sql).not.toMatch(/"note"|"trials"/);
    expect(page.sql).toMatch(/where "user_id" = \$1/);
    expect(page.sql).toMatch(
      /order by "created_at" desc, "id" desc limit \$2 offset \$3$/,
    );
    expect(page.parameters).toEqual([USER.id, 10, 10]);
    const count = countQuery();
    expect(count.sql).toMatch(/where "user_id" = \$1$/);
    expect(count.parameters).toEqual([USER.id]);
  });

  it.each([undefined, {}])(
    "lists the first 25 runs when given %j",
    async (input) => {
      countRows = [{ total: "0" }];

      await expect(caller.history.list(input)).resolves.toEqual({
        runs: [],
        total: 0,
        page: 1,
        pageSize: 25,
      });
      expect(pageQuery().parameters).toEqual([USER.id, 25, 0]);
    },
  );

  it.each([
    { page: 1, pageSize: 20 },
    { page: 0, pageSize: 25 },
    { page: 1.5, pageSize: 25 },
  ])("rejects %j without querying", async (input) => {
    await expect(caller.history.list(input as never)).rejects.toMatchObject({
      code: "BAD_REQUEST",
    });
    expect(queries).toEqual([]);
  });

  it("gets a run by id only when it is the caller's", async () => {
    rows = [
      {
        id: RUN_ID,
        title: "Woman",
        createdAt: CREATED_AT,
        note: NOTE,
        trials: TRIALS,
      },
    ];

    await expect(caller.history.get({ id: RUN_ID })).resolves.toEqual({
      id: RUN_ID,
      title: "Woman",
      createdAt: CREATED_AT,
      note: NOTE,
      trials: TRIALS,
    });
    const [query] = queries;
    expect(query!.sql).toMatch(/"note"/);
    expect(query!.sql).toMatch(/where "id" = \$1 and "user_id" = \$2/);
    expect(query!.parameters).toEqual([RUN_ID, USER.id]);
  });

  it("is null for a run the caller cannot see", async () => {
    await expect(caller.history.get({ id: RUN_ID })).resolves.toBeNull();
  });

  it("rejects an id that is not a uuid without querying", async () => {
    await expect(caller.history.get({ id: "1 or 1=1" })).rejects.toMatchObject({
      code: "BAD_REQUEST",
    });
    await expect(
      caller.history.remove({ id: "1 or 1=1" }),
    ).rejects.toMatchObject({ code: "BAD_REQUEST" });
    expect(queries).toEqual([]);
  });

  it("deletes a run only when it is the caller's", async () => {
    await caller.history.remove({ id: RUN_ID });

    const [query] = queries;
    expect(query!.sql).toMatch(
      /^delete from "match_runs" where "id" = \$1 and "user_id" = \$2/,
    );
    expect(query!.parameters).toEqual([RUN_ID, USER.id]);
  });
});
