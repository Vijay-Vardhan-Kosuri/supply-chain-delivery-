import assert from "node:assert/strict";
import { isValidDateRange } from "../utils/dateRangeHelpers.js";
assert.equal(isValidDateRange("2026-01-01", "2026-01-10"), true);
assert.equal(isValidDateRange("2026-01-15", "2026-01-10"), false);
