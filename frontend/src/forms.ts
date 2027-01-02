/** A problem with what the user typed, safe to show on screen. */
export class InputError extends Error {}

export function parseObject(text: string, label: string): Record<string, unknown> {
  let value: unknown;
  try {
    value = JSON.parse(text);
  } catch {
    throw new InputError(`${label} is not valid JSON`);
  }
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new InputError(`${label} must be a JSON object such as {"amount": 100}`);
  }
  if (Object.keys(value).length === 0) throw new InputError(`${label} cannot be empty`);
  return value as Record<string, unknown>;
}

/** Policy values must keep their type: 100, "100" and true are different. */
export function parseValue(text: string, type: string): string | number | boolean {
  const trimmed = text.trim();
  if (type === "number") {
    const number = Number(trimmed);
    if (trimmed === "" || !Number.isFinite(number)) throw new InputError("Value is not a number");
    return number;
  }
  if (type === "boolean") {
    if (trimmed !== "true" && trimmed !== "false") throw new InputError("Value must be true or false");
    return trimmed === "true";
  }
  return trimmed;
}