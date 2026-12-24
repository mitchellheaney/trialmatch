import { describe, expect, it } from "vitest";

import { pageCount, pageHref, parsePageParams } from "~/lib/pagination";

describe("parsePageParams", () => {
  it.each([
    [{}, 1, 25],
    [{ page: "2" }, 2, 25],
    [{ page: "3", size: "50" }, 3, 50],
    [{ size: "10" }, 1, 10],
    [{ page: ["4", "5"], size: ["10", "50"] }, 4, 10],
  ])("reads %j", (params, page, pageSize) => {
    expect(parsePageParams(params)).toEqual({ page, pageSize });
  });

  it.each(["abc", "0", "-2", "1.5", "2e3", " 2", "", "99999999999999999999"])(
    "falls back to page 1 for %j",
    (page) => {
      expect(parsePageParams({ page }).page).toBe(1);
    },
  );

  it.each(["7", "20", "100", "0", "-25", "25.0", "abc", ""])(
    "falls back to 25 per page for %j",
    (size) => {
      expect(parsePageParams({ size }).pageSize).toBe(25);
    },
  );
});

describe("pageCount", () => {
  it.each([
    [0, 25, 1],
    [1, 25, 1],
    [25, 25, 1],
    [26, 25, 2],
    [30, 10, 3],
    [63, 50, 2],
  ])("fits %i items %i per page on %i pages", (total, size, pages) => {
    expect(pageCount(total, size)).toBe(pages);
  });
});

describe("pageHref", () => {
  it.each([
    [1, 25, "/history"],
    [2, 25, "/history?page=2"],
    [1, 50, "/history?size=50"],
    [3, 10, "/history?page=3&size=10"],
  ] as const)("links page %i of %i per page as %s", (page, pageSize, href) => {
    expect(pageHref("/history", { page, pageSize })).toBe(href);
  });
});
