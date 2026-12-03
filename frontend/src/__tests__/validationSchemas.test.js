import assert from "node:assert/strict";
import { shipmentWeightSchema } from "../utils/validationSchemas.js";
assert.equal(shipmentWeightSchema.safeParse({ weight_kg: 10, priority: "Express" }).success, true);
assert.equal(shipmentWeightSchema.safeParse({ weight_kg: -1, priority: "Express" }).success, false);
