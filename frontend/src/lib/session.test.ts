import { clearSession, readSession, saveSession } from "./session";

describe("session storage", () => {
  beforeEach(() => window.localStorage.clear());

  it("round-trips a token with its expiry", () => {
    const now = 1_000_000;
    saveSession("jwt", 3600, now);
    expect(readSession(now)).toEqual({ token: "jwt", expiresAt: now + 3_600_000 });
  });

  it("drops an expired session (with clock-skew margin) and clears storage", () => {
    const now = 1_000_000;
    saveSession("jwt", 30, now); // 30 sn — 60 sn güvenlik payının altında
    expect(readSession(now)).toBeNull();
    expect(window.localStorage.getItem("fishcast_session")).toBeNull();
  });

  it("ignores and clears corrupted data", () => {
    window.localStorage.setItem("fishcast_session", "{not json");
    expect(readSession()).toBeNull();
    window.localStorage.setItem("fishcast_session", JSON.stringify({ token: 42 }));
    expect(readSession()).toBeNull();
    expect(window.localStorage.getItem("fishcast_session")).toBeNull();
  });

  it("clears on logout", () => {
    saveSession("jwt", 3600);
    clearSession();
    expect(readSession()).toBeNull();
  });
});
