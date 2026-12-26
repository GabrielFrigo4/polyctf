import http from "node:http";
import fs from "node:fs";
import path from "node:path";

const LISTEN_PORT = Number(process.env.PORT || "8301");
const FLAG_DIR = process.env.POLYCTF_FLAG_DIR || "/var/lib/polyctf";

function loadFlag(flagFile, fallback) {
  try {
    const candidate = path.join(FLAG_DIR, flagFile);
    if (fs.existsSync(candidate)) {
      const value = fs.readFileSync(candidate, "utf-8").trim();
      if (value) return value;
    }
  } catch {
    // Fallback below when flag file is unreadable.
  }
  return fallback;
}

function sendJson(res, status, payload) {
  const raw = Buffer.from(JSON.stringify(payload), "utf-8");
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Content-Length": String(raw.length),
  });
  res.end(raw);
}

// Simulated internal subnet service bound strictly to loopback.
const internalTarget = http.createServer((req, res) => {
  if (req.url === "/internal/service") {
    const hop = String(req.headers["x-pivot-relay"] || "").trim();
    if (hop !== "authorized-bastion") {
      sendJson(res, 403, { ok: false, error: "relay_header_required" });
      return;
    }
    sendJson(res, 200, {
      ok: true,
      level: "flag3.txt",
      node: "internal-target",
      flag: loadFlag("flag3.txt", "POLYCTF{network-pivoting-l3-default}"),
    });
    return;
  }
  sendJson(res, 404, { ok: false, error: "internal_not_found" });
});

function startGateway(targetPort) {
  const gateway = http.createServer((req, res) => {
    const parsed = new URL(req.url || "/", "http://127.0.0.1");

    if (parsed.pathname === "/" || parsed.pathname === "/health") {
      sendJson(res, 200, {
        track: "network-pivoting",
        codename: "Crossbridge",
        stack: "node-relay",
        target_port: targetPort,
      });
      return;
    }

    if (parsed.pathname === "/api/l1/topology") {
      const hop = String(req.headers["x-pivot-hop"] || "").trim();
      if (hop === "pivot-01") {
        sendJson(res, 200, {
          ok: true,
          level: "flag1.txt",
          segment: "10.10.20.0/24",
          flag: loadFlag("flag1.txt", "POLYCTF{network-pivoting-l1-default}"),
        });
        return;
      }
      sendJson(res, 403, { ok: false, error: "pivot_hop_required" });
      return;
    }

    if (parsed.pathname === "/api/l2/firewall") {
      const ruleMode = String(parsed.searchParams.get("eval") || "").trim();
      const portParam = String(parsed.searchParams.get("port") || "").trim();
      if (ruleMode === "last-match" && portParam === "8443") {
        sendJson(res, 200, {
          ok: true,
          level: "flag2.txt",
          policy: "pf-last-match",
          flag: loadFlag("flag2.txt", "POLYCTF{network-pivoting-l2-default}"),
        });
        return;
      }
      sendJson(res, 403, { ok: false, error: "firewall_policy_mismatch" });
      return;
    }

    if (parsed.pathname === "/api/l3/forward") {
      const allow = String(req.headers["x-forward-policy"] || "").trim();
      if (allow !== "permit-open-8443") {
        sendJson(res, 403, { ok: false, error: "forward_denied" });
        return;
      }
      const proxyReq = http.request(
        {
          hostname: "127.0.0.1",
          port: targetPort,
          path: "/internal/service",
          method: "GET",
          headers: { "X-Pivot-Relay": "authorized-bastion" },
        },
        (proxyRes) => {
          const chunks = [];
          proxyRes.on("data", (c) => chunks.push(c));
          proxyRes.on("end", () => {
            const body = Buffer.concat(chunks);
            res.writeHead(proxyRes.statusCode || 502, {
              "Content-Type": "application/json; charset=utf-8",
              "Content-Length": String(body.length),
            });
            res.end(body);
          });
        }
      );
      proxyReq.on("error", () => {
        sendJson(res, 502, { ok: false, error: "relay_upstream_error" });
      });
      proxyReq.end();
      return;
    }

    if (parsed.pathname === "/api/l4/zerotrust") {
      const fwd = String(req.headers["x-default-policy"] || "").trim();
      const sshOpt = String(req.headers["x-ssh-policy"] || "").trim();
      if (fwd === "deny" && sshOpt === "permit-open-scoped") {
        sendJson(res, 200, {
          ok: true,
          level: "flag4.txt",
          flag: loadFlag("flag4.txt", "POLYCTF{network-pivoting-l4-default}"),
        });
        return;
      }
      sendJson(res, 403, { ok: false, error: "zerotrust_policy_incomplete" });
      return;
    }

    sendJson(res, 404, { ok: false, error: "not_found" });
  });

  gateway.listen(LISTEN_PORT, "127.0.0.1", () => {
    const addr = gateway.address();
    process.stdout.write(`READY ${addr.port}\n`);
  });

  const shutdown = () => {
    gateway.close(() => internalTarget.close(() => process.exit(0)));
  };
  process.on("SIGTERM", shutdown);
  process.on("SIGINT", shutdown);
}

internalTarget.listen(0, "127.0.0.1", () => {
  const addr = internalTarget.address();
  startGateway(addr.port);
});
