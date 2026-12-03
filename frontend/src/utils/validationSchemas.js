import { z } from "zod";
export const shipmentWeightSchema = z.object({
  weight_kg: z.number().positive("Weight must be greater than 0 kg").max(25000),
  priority: z.enum(["Standard", "Express", "Same-Day", "Economy"]),
});
