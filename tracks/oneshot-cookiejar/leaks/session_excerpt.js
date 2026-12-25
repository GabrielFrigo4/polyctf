export function buildClientSession(user) {
  return {
    user,
    role: "viewer",
    signed_hmac: false,
    http_only: false,
    same_site: "None"
  };
}
