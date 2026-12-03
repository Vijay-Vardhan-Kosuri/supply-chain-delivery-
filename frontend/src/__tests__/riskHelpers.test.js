import assert from "node:assert/strict";
import { getRiskTierFromProbability } from "../utils/riskHelpers.js";
assert.equal(getRiskTierFromProbability(0.75), "High Risk");
assert.equal(getRiskTierFromProbability(0.15), "Low Risk");
