import assert from "node:assert/strict";
import { haversineDistanceKm } from "../utils/geoDistance.js";
const d = haversineDistanceKm(28.6139, 77.209, 19.076, 72.8777);
assert.ok(d > 1100 && d < 1200);
