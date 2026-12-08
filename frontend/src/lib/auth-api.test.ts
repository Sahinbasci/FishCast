import { ApiError, deleteReport, getMyReports, isUnauthorized, login, updateReport } from "./api";

function response(payload: unknown, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    statusText: status === 204 ? "No Content" : "OK",
    json: jest.fn().mockResolvedValue(payload),
  } as unknown as Response;
}

describe("API 2.0 client", () => {
  let fetchMock: jest.Mock;

  beforeEach(() => {
    fetchMock = jest.fn();
    Object.defineProperty(globalThis, "fetch", { configurable: true, value: fetchMock });
  });

  it("logs in with an OAuth2 form body (username = email)", async () => {
    fetchMock.mockResolvedValue(response({ access_token: "jwt", token_type: "bearer", expires_in: 600 }));
    const token = await login("  ali@example.com ", "p@ss&word");

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toMatch(/\/auth\/token$/);
    expect(init.method).toBe("POST");
    expect(init.headers["Content-Type"]).toBe("application/x-www-form-urlencoded");
    expect(new URLSearchParams(init.body).get("username")).toBe("ali@example.com");
    expect(new URLSearchParams(init.body).get("password")).toBe("p@ss&word");
    expect(token.access_token).toBe("jwt");
  });

  it("surfaces the backend's Turkish detail message on 401", async () => {
    fetchMock.mockResolvedValue(response({ detail: "E-posta ya da parola hatalı." }, 401));
    const error = await login("a@b.co", "x").catch((err: unknown) => err);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).message).toBe("E-posta ya da parola hatalı.");
    expect(isUnauthorized(error)).toBe(true);
  });

  it("treats 204 No Content as success without parsing a body", async () => {
    const noContent = response(undefined, 204);
    fetchMock.mockResolvedValue(noContent);
    await expect(deleteReport("abc", { token: "jwt" })).resolves.toBeUndefined();
    expect(fetchMock.mock.calls[0][1].headers.Authorization).toBe("Bearer jwt");
    expect(noContent.json).not.toHaveBeenCalled();
  });

  it("sends guest identity headers and pagination params", async () => {
    fetchMock.mockResolvedValue(
      response({ userId: "g1", identityType: "guest", displayName: "Misafir", reports: [], totalCount: 0, limit: 5, offset: 10 }),
    );
    await getMyReports({ guestId: "g1", guestName: "Kıyı Avcısı" }, { limit: 5, offset: 10 });

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toMatch(/\/reports\/user\?limit=5&offset=10$/);
    expect(init.headers["X-Guest-Id"]).toBe("g1");
    expect(init.headers["X-Guest-Name"]).toBe(encodeURIComponent("Kıyı Avcısı"));
  });

  it("validates PATCH payloads client-side before sending", async () => {
    await expect(updateReport("abc", { avgSize: "20 cm" }, { token: "jwt" })).rejects.toThrow();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("does not flag non-401 errors as unauthorized", () => {
    expect(isUnauthorized(new ApiError("x", "http", 403))).toBe(false);
    expect(isUnauthorized(new Error("x"))).toBe(false);
  });
});
