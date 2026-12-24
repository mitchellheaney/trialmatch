import { createHash } from "node:crypto";

import { fetchRequestHandler } from "@trpc/server/adapters/fetch";
import {
  CamelCasePlugin,
  DummyDriver,
  Kysely,
  PostgresAdapter,
  PostgresIntrospector,
  PostgresQueryCompiler,
} from "kysely";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { DB } from "~/server/db/types";

const AGENT_TOKEN = "agent-token-for-tests";

vi.mock("~/env", () => ({
  env: { AGENT_URL: "https://agent.test/", AGENT_TOKEN },
}));
vi.mock("next/cache", () => ({ cacheLife: vi.fn() }));
// Loading the router builds the real clients; the tests pass their own context.
vi.mock("~/server/supabase/server", () => ({ createClient: vi.fn() }));
vi.mock("~/server/db", () => ({ db: null }));

const { appRouter, createCaller } = await import("~/server/api/root");

const NOTE = "58-year-old woman with HER2-positive breast cancer.";
const USER = { id: "user-1", email: "ada@example.com" };

/** The agent's JSON for one trial with a criterion from each section. */
const AGENT_RESPONSE = {
  run_id: "11c46942-e4b7-41a6-86dc-6077259589ff",
  patient: {
    age_months: 58 * 12 + 3,
    sex: "FEMALE",
    conditions: ["HER2-positive breast cancer"],
  },
  trials: [
    {
      trial: { nct_id: "NCT07299825", title: "A HER2 trial", status: "x" },
      score: 0.53,
      criteria: [
        { type: "unknown", index: 0, text: "Able to travel" },
        { type: "inclusion", index: 1, text: "Adult" },
        { type: "exclusion", index: 2, text: "HER2-positive disease" },
        { type: "inclusion", index: 3, text: "Male" },
      ],
      // Out of order: only criterion_index ties a verdict to its criterion.
      verdicts: [
        {
          criterion_index: 3,
          verdict: "not_met",
          evidence_sentence_ids: [0],
          evidence_quote: "woman",
          rationale: "The patient is a woman.",
        },
        {
          criterion_index: 2,
          verdict: "met",
          evidence_sentence_ids: [0],
          evidence_quote: "HER2-positive breast cancer",
          rationale: "The note states HER2-positive disease.",
        },
        {
          criterion_index: 1,
          verdict: "met",
          evidence_sentence_ids: [0],
          evidence_quote: "58-year-old",
          rationale: "58 is over 18.",
        },
        {
          criterion_index: 0,
          verdict: "unknown",
          evidence_sentence_ids: [],
          evidence_quote: null,
          rationale: "The note does not mention travel.",
        },
      ],
    },
    {
      trial: { nct_id: "NCT07610720", title: "A second trial" },
      score: -9.5,
      criteria: [],
      verdicts: [],
    },
  ],
  timings_ms: { total: 45_000 },
  usage: { input_tokens: 1 },
};

const SAVED_ID = "5b0e3c1f-8f0a-4d7e-9c55-2f7d0b6f9a10";
const HOUR_MS = 60 * 60 * 1000;

type CacheEntry = {
  agentRunId: unknown;
  title: unknown;
  trials: unknown;
  createdAt: Date;
};

/** The agent's /match and /warm endpoints; /index-status answers apart. */
const agent = vi.fn<typeof fetch>();
const rateLimitCalls: (readonly unknown[])[] = [];
const savedRows: Record<string, unknown>[] = [];
/** private.match_cache, keyed by note_sha256. */
const cache = new Map<string, CacheEntry>();
let allowed = true;
let cacheBroken = false;
let refreshedAt: string | null = null;

function sha256(text: string) {
  return createHash("sha256").update(text).digest("hex");
}

/** Make the cached run for `note` look `ageMs` old. */
function age(note: string, ageMs: number) {
  cache.get(sha256(note))!.createdAt = new Date(Date.now() - ageMs);
}

/** The row an `insert into "match_runs" (...) values (...)` query writes. */
function rowOf(sql: string, parameters: readonly unknown[]) {
  const columns = /\(([^)]*)\) values/.exec(sql)![1]!.split(", ");
  return Object.fromEntries(
    columns.map((column, i) => [column.replaceAll('"', ""), parameters[i]]),
  );
}

/** Postgres stand-in that answers check_rate_limit and records saved runs. */
class FakeDriver extends DummyDriver {
  override async acquireConnection() {
    const connection = await super.acquireConnection();
    connection.executeQuery = async ({ sql, parameters }) => {
      if (sql.includes("check_rate_limit")) {
        rateLimitCalls.push(parameters);
        return { rows: [{ allowed } as never] };
      }
      if (sql.startsWith('insert into "match_runs"')) {
        savedRows.push(rowOf(sql, parameters));
        return { rows: [{ id: SAVED_ID } as never] };
      }
      if (sql.includes("private.match_cache")) {
        if (cacheBroken) {
          throw new Error('relation "private.match_cache" does not exist');
        }
        if (sql.trimStart().startsWith("select")) {
          const [key, validAfter] = parameters as [string, Date];
          const entry = cache.get(key);
          return {
            rows: entry && entry.createdAt > validAfter ? [entry as never] : [],
          };
        }
        const [key, agentRunId, title, trials] = parameters as string[];
        cache.set(key!, {
          agentRunId,
          title,
          trials: JSON.parse(trials!),
          createdAt: new Date(),
        });
        return { rows: [] };
      }
      throw new Error(`unexpected query: ${sql}`);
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

const log = vi.spyOn(console, "log");
const logError = vi.spyOn(console, "error");

function logged() {
  return JSON.stringify([...log.mock.calls, ...logError.mock.calls]);
}

beforeEach(() => {
  vi.stubGlobal("fetch", (input: string, init?: RequestInit) =>
    input.endsWith("/index-status")
      ? Promise.resolve(Response.json({ refreshed_at: refreshedAt }))
      : agent(input, init),
  );
  agent.mockReset();
  // A fresh body per call: a test may run more than one match.
  agent.mockImplementation(async () => Response.json(AGENT_RESPONSE));
  log.mockReset();
  logError.mockReset();
  rateLimitCalls.length = 0;
  savedRows.length = 0;
  cache.clear();
  allowed = true;
  cacheBroken = false;
  refreshedAt = null;
});

afterEach(() => vi.unstubAllGlobals());

describe("match.run", () => {
  it("sends the trimmed note to the agent with the shared token", async () => {
    await caller.match.run({ note: `  ${NOTE}\n` });

    expect(agent).toHaveBeenCalledOnce();
    const request = new Request(...agent.mock.calls[0]!);
    expect(request.url).toBe("https://agent.test/match");
    expect(request.method).toBe("POST");
    expect(request.headers.get("authorization")).toBe(`Bearer ${AGENT_TOKEN}`);
    expect(request.headers.get("content-type")).toBe("application/json");
    expect(await request.json()).toEqual({ note: NOTE });
    expect(rateLimitCalls).toEqual([[USER.id, "match"]]);
  });

  it("returns the id of the run it saved", async () => {
    expect(await caller.match.run({ note: NOTE })).toEqual({ id: SAVED_ID });
  });

  it("saves the run for the caller with the trimmed note and a composed title", async () => {
    await caller.match.run({ note: `  ${NOTE}\n` });

    expect(savedRows).toHaveLength(1);
    const { trials, ...row } = savedRows[0]!;
    expect(row).toEqual({
      user_id: USER.id,
      agent_run_id: "11c46942-e4b7-41a6-86dc-6077259589ff",
      title: "58-year-old woman with HER2-positive breast cancer",
      note: NOTE,
    });
    expect(logged()).not.toContain(NOTE);
    expect(JSON.parse(trials as string)).toEqual([
      {
        nctId: "NCT07299825",
        title: "A HER2 trial",
        score: 0.53,
        criteria: [
          {
            code: "C1",
            kind: "unknown",
            text: "Able to travel",
            verdict: "unknown",
            quote: null,
            rationale: "The note does not mention travel.",
          },
          {
            code: "I1",
            kind: "inclusion",
            text: "Adult",
            verdict: "met",
            quote: "58-year-old",
            rationale: "58 is over 18.",
          },
          {
            code: "E1",
            kind: "exclusion",
            text: "HER2-positive disease",
            verdict: "met",
            quote: "HER2-positive breast cancer",
            rationale: "The note states HER2-positive disease.",
          },
          {
            code: "I2",
            kind: "inclusion",
            text: "Male",
            verdict: "not-met",
            quote: "woman",
            rationale: "The patient is a woman.",
          },
        ],
      },
      {
        nctId: "NCT07610720",
        title: "A second trial",
        score: -9.5,
        criteria: [],
      },
    ]);
  });

  it("rejects a signed-out caller before any paid work", async () => {
    const signedOut = createCaller({ ...context, user: null });
    await expect(signedOut.match.run({ note: NOTE })).rejects.toMatchObject({
      code: "UNAUTHORIZED",
    });
    expect(rateLimitCalls).toEqual([]);
    expect(agent).not.toHaveBeenCalled();
  });

  it("rejects a rate-limited caller without calling the agent", async () => {
    allowed = false;
    await expect(caller.match.run({ note: NOTE })).rejects.toMatchObject({
      code: "TOO_MANY_REQUESTS",
    });
    expect(agent).not.toHaveBeenCalled();
    expect(savedRows).toEqual([]);
  });

  it.each([
    ["blank", " \n\t "],
    ["over-long", "x".repeat(20_001)],
  ])("rejects a %s note without using up a run", async (_, note) => {
    await expect(caller.match.run({ note })).rejects.toMatchObject({
      code: "BAD_REQUEST",
    });
    expect(rateLimitCalls).toEqual([]);
    expect(agent).not.toHaveBeenCalled();
  });

  it("accepts a note of exactly 20,000 characters", async () => {
    await caller.match.run({ note: "x".repeat(20_000) });
    expect(agent).toHaveBeenCalledOnce();
  });

  it.each([
    [422, "BAD_REQUEST"],
    [504, "GATEWAY_TIMEOUT"],
    [502, "BAD_GATEWAY"],
    [401, "BAD_GATEWAY"],
  ])("turns an agent %i into %s", async (status, code) => {
    // The agent's own 422 for a malformed body echoes the input back.
    agent.mockResolvedValue(Response.json({ detail: NOTE }, { status }));
    await expect(caller.match.run({ note: NOTE })).rejects.toMatchObject({
      code,
      message: expect.not.stringContaining(NOTE),
    });
    expect(agent).toHaveBeenCalledOnce();
    expect(logged()).toContain(`status ${status}`);
    expect(logged()).not.toContain(NOTE);
    expect(logged()).not.toContain(AGENT_TOKEN);
    expect(savedRows).toEqual([]);
  });

  it("reports an unreachable agent as BAD_GATEWAY", async () => {
    agent.mockRejectedValue(new TypeError(`fetch failed for ${NOTE}`));
    await expect(caller.match.run({ note: NOTE })).rejects.toMatchObject({
      code: "BAD_GATEWAY",
    });
    expect(logged()).toContain("network error");
    expect(logged()).not.toContain(NOTE);
  });

  it("gives up after the agent's own 90 s limit but before the route's 120 s", async () => {
    const timer = new AbortController();
    const timeout = vi
      .spyOn(AbortSignal, "timeout")
      .mockReturnValue(timer.signal);
    agent.mockImplementation(
      (_, init) =>
        new Promise((_, reject) => {
          init?.signal?.addEventListener("abort", () =>
            reject(new DOMException("timed out", "TimeoutError")),
          );
          timer.abort();
        }),
    );

    await expect(caller.match.run({ note: NOTE })).rejects.toMatchObject({
      code: "GATEWAY_TIMEOUT",
    });
    const waitMs = timeout.mock.calls[0]![0];
    expect(waitMs).toBeGreaterThan(90_000);
    expect(waitMs).toBeLessThan(120_000);
    timeout.mockRestore();
  });

  it("fails rather than guess when a criterion has no verdict", async () => {
    const [first] = AGENT_RESPONSE.trials;
    agent.mockResolvedValue(
      Response.json({
        ...AGENT_RESPONSE,
        trials: [{ ...first, verdicts: first!.verdicts.slice(1) }],
      }),
    );
    await expect(caller.match.run({ note: NOTE })).rejects.toMatchObject({
      code: "BAD_GATEWAY",
    });
  });

  it.each([
    ["not JSON", new Response(`<html>${NOTE}</html>`)],
    ["the wrong shape", Response.json({ trials: [{ note: NOTE }] })],
    [
      "missing the patient",
      Response.json({ ...AGENT_RESPONSE, patient: undefined }),
    ],
  ])(
    "tells the browser nothing about a response that is %s",
    async (_, response) => {
      agent.mockResolvedValue(response);
      const reply = await fetchRequestHandler({
        endpoint: "/api/trpc",
        req: new Request("http://app.test/api/trpc/match.run", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ json: { note: NOTE } }),
        }),
        router: appRouter,
        createContext: () => context,
      });

      const body = await reply.text();
      expect(JSON.parse(body)).toMatchObject({
        error: { json: { data: { code: "BAD_GATEWAY", zodError: null } } },
      });
      expect(body).not.toContain(NOTE);
      expect(logged()).toContain("unexpected response body");
      expect(logged()).not.toContain(NOTE);
    },
  );
});

describe("match.run with a repeated note", () => {
  const otherCaller = createCaller({
    ...context,
    user: { id: "user-2", email: "grace@example.com" },
  });

  /** Forget the first run's calls, keeping what it cached. */
  function clearCalls() {
    agent.mockClear();
    rateLimitCalls.length = 0;
    savedRows.length = 0;
  }

  it("caches a fresh run under the note's hash, without the note", async () => {
    await caller.match.run({ note: `  ${NOTE}\n` });

    expect(agent).toHaveBeenCalledOnce();
    expect([...cache.keys()]).toEqual([sha256(NOTE)]);
    const entry = cache.get(sha256(NOTE))!;
    expect(entry.agentRunId).toBe(AGENT_RESPONSE.run_id);
    expect(entry.title).toBe(
      "58-year-old woman with HER2-positive breast cancer",
    );
    expect(JSON.stringify(entry)).not.toContain(NOTE);
  });

  it("reuses another user's run, without the agent, in the caller's history", async () => {
    await otherCaller.match.run({ note: NOTE });
    const [first] = savedRows;
    clearCalls();

    expect(await caller.match.run({ note: `${NOTE}\n` })).toEqual({
      id: SAVED_ID,
    });

    expect(agent).not.toHaveBeenCalled();
    expect(rateLimitCalls).toEqual([[USER.id, "match"]]);
    expect(savedRows).toEqual([
      {
        user_id: USER.id,
        agent_run_id: AGENT_RESPONSE.run_id,
        title: first!.title,
        note: NOTE,
        trials: first!.trials,
      },
    ]);
  });

  it("counts a reused run against the rate limit", async () => {
    await caller.match.run({ note: NOTE });
    clearCalls();
    allowed = false;

    await expect(caller.match.run({ note: NOTE })).rejects.toMatchObject({
      code: "TOO_MANY_REQUESTS",
    });
    expect(savedRows).toEqual([]);
  });

  it("runs a new note without waiting on the index refresh time", async () => {
    const asked: string[] = [];
    vi.stubGlobal("fetch", (input: string, init?: RequestInit) => {
      asked.push(new URL(input).pathname);
      return agent(input, init);
    });

    await caller.match.run({ note: NOTE });

    expect(asked).toEqual(["/match"]);
  });

  it("does not reuse the run of a different note", async () => {
    await caller.match.run({ note: NOTE });
    clearCalls();

    await caller.match.run({ note: `${NOTE} No prior chemotherapy.` });

    expect(agent).toHaveBeenCalledOnce();
    expect(rateLimitCalls).toEqual([[USER.id, "match"]]);
  });

  it.each([
    ["is 23 hours old", 23 * HOUR_MS, null, false],
    ["is over 24 hours old", 25 * HOUR_MS, null, true],
    ["predates the index refresh", 2 * HOUR_MS, 1 * HOUR_MS, true],
    ["follows the index refresh", 1 * HOUR_MS, 2 * HOUR_MS, false],
  ])(
    "a cached run that %s is rerun: %s",
    async (_, ageMs, refreshedAgoMs, rerun) => {
      await caller.match.run({ note: NOTE });
      age(NOTE, ageMs);
      refreshedAt =
        refreshedAgoMs === null
          ? null
          : new Date(Date.now() - refreshedAgoMs).toISOString();
      clearCalls();

      await caller.match.run({ note: NOTE });

      expect(agent).toHaveBeenCalledTimes(rerun ? 1 : 0);
    },
  );

  it("refreshes a stale entry with the new run", async () => {
    await caller.match.run({ note: NOTE });
    age(NOTE, 25 * HOUR_MS);
    clearCalls();

    await caller.match.run({ note: NOTE });
    clearCalls();
    await caller.match.run({ note: NOTE });

    expect(agent).not.toHaveBeenCalled();
  });

  it("still runs and saves the match when the cache table fails", async () => {
    cacheBroken = true;

    await expect(caller.match.run({ note: NOTE })).resolves.toEqual({
      id: SAVED_ID,
    });

    expect(agent).toHaveBeenCalledOnce();
    expect(savedRows).toHaveLength(1);
    expect(logged()).toContain("cache lookup failed");
    expect(logged()).toContain("cache save failed");
    expect(logged()).not.toContain(NOTE);
    expect(logged()).not.toContain(sha256(NOTE));
  });

  it("still saves the match when only the cache save fails", async () => {
    await caller.match.run({ note: NOTE });
    age(NOTE, 25 * HOUR_MS);
    clearCalls();
    // Fail on the save alone: the lookup already ran (a miss).
    agent.mockImplementation(async () => {
      cacheBroken = true;
      return Response.json(AGENT_RESPONSE);
    });

    await expect(caller.match.run({ note: NOTE })).resolves.toEqual({
      id: SAVED_ID,
    });
    expect(savedRows).toHaveLength(1);
    expect(logged()).not.toContain("cache lookup failed");
    expect(logged()).toContain("cache save failed");
    expect(logged()).not.toContain(NOTE);
  });
});

describe("match.warm", () => {
  it("asks the agent to start its GPU with the shared token", async () => {
    agent.mockResolvedValue(new Response(null, { status: 202 }));

    await caller.match.warm();

    expect(agent).toHaveBeenCalledOnce();
    const request = new Request(...agent.mock.calls[0]!);
    expect(request.url).toBe("https://agent.test/warm");
    expect(request.method).toBe("POST");
    expect(request.headers.get("authorization")).toBe(`Bearer ${AGENT_TOKEN}`);
    expect(rateLimitCalls).toEqual([[USER.id, "warm_gpu"]]);
  });

  it("does nothing, without an error, once the caller is rate limited", async () => {
    allowed = false;

    await expect(caller.match.warm()).resolves.toBeUndefined();
    expect(agent).not.toHaveBeenCalled();
  });

  it("succeeds when the agent cannot be reached", async () => {
    agent.mockRejectedValue(new TypeError("fetch failed"));

    await expect(caller.match.warm()).resolves.toBeUndefined();
  });

  it("rejects a signed-out caller without waking the GPU", async () => {
    const signedOut = createCaller({ ...context, user: null });
    await expect(signedOut.match.warm()).rejects.toMatchObject({
      code: "UNAUTHORIZED",
    });
    expect(rateLimitCalls).toEqual([]);
    expect(agent).not.toHaveBeenCalled();
  });
});
