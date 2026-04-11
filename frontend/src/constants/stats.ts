export const STAT_ORDER = [
  "sex_age",
  "gender",
  "body_type",
  "profession",
  "health",
  "hobby",
  "phobia",
  "large_inventory",
  "backpack",
  "extra_info",
] as const;

export type StatKey = (typeof STAT_ORDER)[number];
