// Tema seçimi (karar 4d.7): ilk açılışta bilgisayarın ayarı, sonra kullanıcının seçimi.

export const THEMES = ["dark", "light"];

/** Kayıtlı seçim geçerliyse o; yoksa bilgisayar açık tema istiyorsa "light", değilse "dark". */
export function initialTheme(stored, prefersLight) {
  if (THEMES.includes(stored)) return stored;
  return prefersLight ? "light" : "dark";
}

export function otherTheme(theme) {
  return theme === "light" ? "dark" : "light";
}

/** Tema düğmesinin yazısı: düğme, geçilecek temayı söyler. */
export function themeButtonLabel(theme) {
  return theme === "light" ? "☾ Dark" : "☀ Light";
}
