import { withAlpha } from "./color";
import {
  THEME_COLORS,
  THEME_INIT_SCRIPT,
  THEME_STORAGE_KEY,
  applyTheme,
  otherTheme,
  readDocumentTheme,
  resolveTheme,
  setTheme,
} from "./theme";

function mockSystemPrefersLight(prefersLight: boolean) {
  Object.defineProperty(window, "matchMedia", {
    configurable: true,
    value: (query: string) => ({
      matches: query === "(prefers-color-scheme: light)" ? prefersLight : false,
      media: query,
      addEventListener: () => {},
      removeEventListener: () => {},
    }),
  });
}

function resetDocument() {
  window.localStorage.clear();
  delete document.documentElement.dataset.theme;
  document.documentElement.style.colorScheme = "";
  document.documentElement.className = "";
  document.head.innerHTML = '<meta name="theme-color" content="#000000">';
}

beforeEach(resetDocument);

describe("resolveTheme", () => {
  it("prefers the saved choice", () => {
    expect(resolveTheme("light", false)).toBe("light");
    expect(resolveTheme("dark", true)).toBe("dark");
  });

  it("falls back to the system preference when nothing valid is saved", () => {
    expect(resolveTheme(null, true)).toBe("light");
    expect(resolveTheme(undefined, false)).toBe("dark");
    expect(resolveTheme("mavi", true)).toBe("light");
  });

  it("toggles between the two themes", () => {
    expect(otherTheme("dark")).toBe("light");
    expect(otherTheme("light")).toBe("dark");
  });
});

describe("applying a theme", () => {
  it("sets the html attribute, color-scheme and browser bar colour", () => {
    applyTheme("light");
    expect(document.documentElement.dataset.theme).toBe("light");
    expect(document.documentElement.style.colorScheme).toBe("light");
    expect(document.querySelector('meta[name="theme-color"]')?.getAttribute("content")).toBe(THEME_COLORS.light);
    expect(readDocumentTheme()).toBe("light");
  });

  it("reads dark when the attribute is missing or invalid", () => {
    expect(readDocumentTheme()).toBe("dark");
    document.documentElement.dataset.theme = "neon";
    expect(readDocumentTheme()).toBe("dark");
  });

  it("setTheme remembers the choice and animates only briefly", () => {
    jest.useFakeTimers();
    setTheme("light");
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe("light");
    expect(document.documentElement.dataset.theme).toBe("light");
    expect(document.documentElement.classList.contains("theme-transition")).toBe(true);
    jest.runAllTimers();
    expect(document.documentElement.classList.contains("theme-transition")).toBe(false);
    jest.useRealTimers();
  });
});

describe("pre-paint script", () => {
  // Betik React'ten önce çalışır; mantığı resolveTheme ile aynı olmalı
  const run = () => new Function(THEME_INIT_SCRIPT)();

  it.each([
    [null, false, "dark"],
    [null, true, "light"],
    ["dark", true, "dark"],
    ["light", false, "light"],
    ["bozuk", true, "light"],
  ])("saved=%s prefersLight=%s → %s", (saved, prefersLight, expected) => {
    if (saved !== null) {
      window.localStorage.setItem(THEME_STORAGE_KEY, saved);
    }
    mockSystemPrefersLight(prefersLight);
    run();
    expect(document.documentElement.dataset.theme).toBe(expected);
    expect(document.documentElement.dataset.theme).toBe(resolveTheme(saved, prefersLight));
  });

  it("never throws, even without matchMedia", () => {
    Object.defineProperty(window, "matchMedia", { configurable: true, value: undefined });
    expect(run).not.toThrow();
    expect(document.documentElement.dataset.theme).toBe("dark");
  });
});

describe("withAlpha", () => {
  it("mixes any colour, including theme variables, with transparency", () => {
    expect(withAlpha("var(--score-high)", 10)).toBe("color-mix(in srgb, var(--score-high) 10%, transparent)");
    expect(withAlpha("#22c55e", 150)).toBe("color-mix(in srgb, #22c55e 100%, transparent)");
    expect(withAlpha("#22c55e", -5)).toBe("color-mix(in srgb, #22c55e 0%, transparent)");
  });
});
