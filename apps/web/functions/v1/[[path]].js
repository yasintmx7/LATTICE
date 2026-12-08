export async function onRequest({ request, env }) {
  const configuredOrigin = env.API_ORIGIN?.trim();
  if (!configuredOrigin) {
    return new Response("API_ORIGIN is not configured", { status: 503 });
  }

  let origin;
  try {
    origin = new URL(configuredOrigin);
  } catch {
    return new Response("API_ORIGIN must be a valid HTTPS origin", {
      status: 500,
    });
  }
  if (
    origin.protocol !== "https:" ||
    origin.username ||
    origin.password ||
    origin.pathname !== "/" ||
    origin.search ||
    origin.hash
  ) {
    return new Response("API_ORIGIN must be an HTTPS origin", {
      status: 500,
    });
  }

  const incoming = new URL(request.url);
  const target = new URL(`${incoming.pathname}${incoming.search}`, origin);
  return fetch(new Request(target, request));
}
