import assert from "node:assert/strict";
import { formatDistanceKm, formatDurationHrs } from "../utils/formatters.js";
assert.equal(formatDurationHrs(12.34), "12.3h");
assert.equal(formatDistanceKm(50), "50.0 km");
