import assert from "node:assert/strict";
import { getStatusBadgeClass } from "../utils/statusStyles.js";
assert.ok(getStatusBadgeClass("Delivered").includes("emerald"));
