/** Reads Django CSRF cookie (`csrftoken`) for `X-CSRFToken` on mutating requests. */
export function getCsrfTokenFromCookie(): string | null {
  return (
    document.cookie
      .split('; ')
      .find((row) => row.startsWith('csrftoken='))
      ?.split('=')[1] || null
  );
}
