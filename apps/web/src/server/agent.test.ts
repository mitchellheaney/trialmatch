import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("~/env", () => ({
  env: { AGENT_URL: "https://agent.test/", AGENT_TOKEN: "test-token" },
}));
// `cacheLife` only works inside Next's "use cache" runtime.
vi.mock("next/cache", () => ({ cacheLife: vi.fn() }));

const { indexRefreshedAt } = await import("~/server/agent");

function answer(response: Response | Error) {
  const fetchMock = vi.fn(() =>
    response instanceof Error
      ? Promise.reject(response)
      : Promise.resolve(response),
  );
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

describe("indexRefreshedAt", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it("returns the agent's timestamp, asked for with the agent token", async () => {
    const fetchMock = answer(
      Response.json({ refreshed_at: "2026-12-23T06:00:29.421082Z" }),
    );

    await expect(indexRefreshedAt()).resolves.toBe(
      "2026-12-23T06:00:29.421082Z",
    );
    expect(fetchMock).toHaveBeenCalledWith(
      "https://agent.test/index-status",
      expect.objectContaining({
        headers: { authorization: "Bearer test-token" },
      }),
    );
  });

  it("is null when the index is empty", async () => {
    answer(Response.json({ refreshed_at: null }));
    await expect(indexRefreshedAt()).resolves.toBeNull();
  });

  it.each([
    ["an error status", new Response("", { status: 503 })],
    ["a network error", new Error("offline")],
    ["an unexpected body", Response.json({ refreshed_at: "yesterday" })],
  ])("is null, not an error, on %s", async (_, response) => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    answer(response);
    await expect(indexRefreshedAt()).resolves.toBeNull();
  });
});
