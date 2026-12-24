/** Page sizes a reader can pick for a paged list. */
export const PAGE_SIZES = [10, 25, 50] as const;
export type PageSize = (typeof PAGE_SIZES)[number];
export const DEFAULT_PAGE_SIZE: PageSize = 25;

export type PageParams = { page: number; pageSize: PageSize };

type SearchParam = string | string[] | undefined;

const first = (value: SearchParam) => (Array.isArray(value) ? value[0] : value);

const positiveInt = (value: SearchParam) => {
  const text = first(value);
  if (!text || !/^\d+$/.test(text)) return null;
  const n = Number(text);
  return Number.isSafeInteger(n) && n >= 1 ? n : null;
};

const isPageSize = (n: number): n is PageSize =>
  (PAGE_SIZES as readonly number[]).includes(n);

/**
 * Reads `?page=` and `?size=` from a URL. URLs are user-editable, so anything
 * unusable falls back to page 1 and the default size instead of throwing.
 */
export function parsePageParams(searchParams: {
  page?: SearchParam;
  size?: SearchParam;
}): PageParams {
  const size = positiveInt(searchParams.size);
  return {
    page: positiveInt(searchParams.page) ?? 1,
    pageSize: size !== null && isPageSize(size) ? size : DEFAULT_PAGE_SIZE,
  };
}

/** How many pages `total` items fill, never fewer than one. */
export function pageCount(total: number, pageSize: number) {
  return Math.max(1, Math.ceil(total / pageSize));
}

/** The URL of one page of `path`, leaving out default values. */
export function pageHref(path: string, { page, pageSize }: PageParams) {
  const params = new URLSearchParams();
  if (page !== 1) params.set("page", String(page));
  if (pageSize !== DEFAULT_PAGE_SIZE) params.set("size", String(pageSize));
  const query = params.toString();
  return query ? `${path}?${query}` : path;
}
