// NEXT_PUBLIC_* инлайнится на этапе next build, а не читается в рантайме,
// поэтому значение приходит из frontend/.env.production.
export const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
