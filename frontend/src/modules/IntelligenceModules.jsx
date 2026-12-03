import React, { useEffect, useState } from "react";
import { AlertTriangle, Clock, MapPin, Radar, Sparkles, TrendingUp } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import LogisticsMap from "../components/LogisticsMap";
import { Card, ErrorBanner, KpiCard, LoadingState, PageHeader, RiskBadge, StatusBadge } from "../components/UI";
import { useToast } from "../contexts/ToastContext";
import api, { extractApiError } from "../services/api";

const HUB_COORDS = {
  "Delhi NCR": { region: "North", lat: 28.6139, lon: 77.209 },
  Mumbai: { region: "West", lat: 19.076, lon: 72.8777 },
  Bengaluru: { region: "South", lat: 12.9716, lon: 77.5946 },
  Chennai: { region: "South", lat: 13.0827, lon: 80.2707 },
  Hyderabad: { region: "South", lat: 17.385, lon: 78.4867 },
  Kolkata: { region: "East", lat: 22.5726, lon: 88.3639 },
  Pune: { region: "West", lat: 18.5204, lon: 73.8567 },
  Patna: { region: "East", lat: 25.5941, lon: 85.1376 },
  Guwahati: { region: "East", lat: 26.1445, lon: 91.7362 },
};

function PredictionInputForm({ onSubmit, loading, buttonLabel }) {
  const [originCity, setOriginCity] = useState("Delhi NCR");
  const [destCity, setDestCity] = useState("Kolkata");
  const [weightKg, setWeightKg] = useState(42);
  const [priority, setPriority] = useState("Express");
  const [vehicleType, setVehicleType] = useState("Light Truck");
  const [weather, setWeather] = useState("Heavy Rain");
  const [traffic, setTraffic] = useState("High");
  const [whProc, setWhProc] = useState(2.4);
  const [prevAttempts, setPrevAttempts] = useState(0);

  const handle = (e) => {
    e.preventDefault();
    const o = HUB_COORDS[originCity];
    const d = HUB_COORDS[destCity];
    onSubmit({
      origin_city: originCity,
      destination_city: destCity,
      origin_region: o.region,
      destination_region: d.region,
      origin_lat: o.lat,
      origin_lon: o.lon,
      destination_lat: d.lat,
      destination_lon: d.lon,
      weight_kg: parseFloat(weightKg),
      priority,
      vehicle_type: vehicleType,
      weather_condition: weather,
      traffic_level: traffic,
      warehouse_processing_hrs: parseFloat(whProc),
      previous_attempts: parseInt(prevAttempts, 10),
    });
  };

  return (
    <form onSubmit={handle} className="space-y-4">
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Origin Hub</label>
          <select value={originCity} onChange={(e) => setOriginCity(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg">
            {Object.keys(HUB_COORDS).map((c) => <option key={c}>{c}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Destination Hub</label>
          <select value={destCity} onChange={(e) => setDestCity(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg">
            {Object.keys(HUB_COORDS).map((c) => <option key={c}>{c}</option>)}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-3">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Weight (kg)</label>
          <input type="number" step="0.5" min="0.5" value={weightKg} onChange={(e) => setWeightKg(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Priority</label>
          <select value={priority} onChange={(e) => setPriority(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg">
            {["Standard", "Express", "Same-Day", "Economy"].map((p) => <option key={p}>{p}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Vehicle Type</label>
          <select value={vehicleType} onChange={(e) => setVehicleType(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg">
            {["Two-Wheeler", "Cargo Van", "Light Truck", "Heavy Linehaul"].map((v) => <option key={v}>{v}</option>)}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Weather</label>
          <select value={weather} onChange={(e) => setWeather(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg">
            {["Clear", "Cloudy", "Light Rain", "Heavy Rain", "Dense Fog"].map((w) => <option key={w}>{w}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Traffic</label>
          <select value={traffic} onChange={(e) => setTraffic(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg">
            {["Low", "Moderate", "High", "Severe"].map((t) => <option key={t}>{t}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">WH Proc (hrs)</label>
          <input type="number" step="0.1" min="0.2" value={whProc} onChange={(e) => setWhProc(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Prior Attempts</label>
          <input type="number" min="0" max="5" value={prevAttempts} onChange={(e) => setPrevAttempts(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
        </div>
      </div>

      <button
        disabled={loading}
        type="submit"
        className="w-full py-2.5 bg-red-600 hover:bg-red-700 disabled:opacity-50 text-white text-sm font-semibold rounded-lg flex items-center justify-center gap-2"
      >
        <Sparkles className="w-4 h-4" />
        {loading ? "Running Inference..." : buttonLabel}
      </button>
    </form>
  );
}

export function DeliveryTimePredictionPage() {
  const toast = useToast();
  const [result, setResult] = useState(null);
  const [modelInfo, setModelInfo] = useState(null);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    api.get("/predictions/models/?task_type=REGRESSION&is_active=true").then((res) => {
      const m = (res.data?.results || res.data || [])[0];
      setModelInfo(m || null);
    }).catch(() => {});
  }, []);

  const runPredict = async (payload) => {
    setRunning(true);
    try {
      const res = await api.post("/predictions/predict-time/", payload);
      setResult(res.data);
      toast.success("Delivery duration prediction completed.");
    } catch (err) {
      toast.error(extractApiError(err));
    } finally {
      setRunning(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Delivery Time Prediction (ML Regression)"
        subtitle="Calibrated transit duration & ETA estimation using active scikit-learn / XGBoost regression model"
        badge={modelInfo ? `${modelInfo.algorithm} v${modelInfo.version}` : "Active Regressor"}
      />

      <div className="grid lg:grid-cols-2 gap-6 mb-6">
        <Card title="Shipment Parameters" subtitle="Pre-dispatch attributes only (leakage-free inference)">
          <PredictionInputForm onSubmit={runPredict} loading={running} buttonLabel="Predict Delivery Duration" />
        </Card>

        <Card title="Prediction Output & Calibrated Interval" subtitle="Empirical 80% validation residual bounds">
          {result ? (
            <div className="space-y-4">
              <div className="p-5 rounded-xl bg-slate-900 text-white">
                <div className="text-xs uppercase tracking-wider text-slate-400">Predicted Transit Duration</div>
                <div className="text-4xl font-extrabold font-mono mt-1">{result.predicted_duration_hrs} hrs</div>
                <div className="text-xs text-slate-300 mt-2">
                  Calibrated 80% Range: <span className="font-mono font-semibold text-emerald-400">{result.uncertainty_lower_hrs}h &ndash; {result.uncertainty_upper_hrs}h</span>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="p-3 bg-slate-50 border rounded-lg">
                  <div className="text-slate-500">Estimated Delivery Timestamp</div>
                  <div className="font-mono font-bold text-slate-900 mt-1">{new Date(result.estimated_delivery_at).toLocaleString()}</div>
                </div>
                <div className="p-3 bg-slate-50 border rounded-lg">
                  <div className="text-slate-500">Estimated Road Distance</div>
                  <div className="font-mono font-bold text-slate-900 mt-1">{result.computed_features?.route_distance_km} km</div>
                </div>
              </div>
              <p className="text-[11px] text-slate-500 bg-amber-50 border border-amber-200 rounded-lg p-3">
                Note: {result.uncertainty_note}
              </p>
            </div>
          ) : (
            <div className="py-16 text-center text-sm text-slate-400">Submit corridor &amp; shipment parameters to generate an ML ETA forecast.</div>
          )}
        </Card>
      </div>

      {modelInfo?.comparison_results?.length > 0 && (
        <Card title="Regression Model Benchmark (Chronological 80/20 Validation)" subtitle="Actual test-set MAE, RMSE (hours), and R²">
          <div className="grid lg:grid-cols-2 gap-6 items-center">
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={modelInfo.comparison_results}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="model_name" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="mae_hrs" name="MAE (hrs)" fill="#2563eb" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="rmse_hrs" name="RMSE (hrs)" fill="#dc2626" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 uppercase">
                    <th className="py-2">Model</th>
                    <th className="py-2">MAE (h)</th>
                    <th className="py-2">RMSE (h)</th>
                    <th className="py-2">R&sup2;</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-mono">
                  {modelInfo.comparison_results.map((m) => (
                    <tr key={m.model_name}>
                      <td className="py-2 font-sans font-semibold text-slate-800">{m.model_name}</td>
                      <td className="py-2">{m.mae_hrs}</td>
                      <td className="py-2">{m.rmse_hrs}</td>
                      <td className="py-2 text-emerald-700 font-bold">{m.r2_score}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}

export function DelayPredictionPage() {
  const toast = useToast();
  const [result, setResult] = useState(null);
  const [modelInfo, setModelInfo] = useState(null);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    api.get("/predictions/models/?task_type=CLASSIFICATION&is_active=true").then((res) => {
      setModelInfo((res.data?.results || res.data || [])[0] || null);
    }).catch(() => {});
  }, []);

  const runClassify = async (payload) => {
    setRunning(true);
    try {
      const res = await api.post("/predictions/predict-delay/", payload);
      setResult(res.data);
      toast.success("Delay risk classification completed.");
    } catch (err) {
      toast.error(extractApiError(err));
    } finally {
      setRunning(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Delivery Delay Risk Prediction (ML Classification)"
        subtitle="Calibrated probability of SLA breach with explainable risk factors and operational mitigation"
        badge={modelInfo ? `${modelInfo.algorithm} v${modelInfo.version}` : "Active Classifier"}
      />

      <div className="grid lg:grid-cols-2 gap-6 mb-6">
        <Card title="Scenario / Shipment Risk Inputs">
          <PredictionInputForm onSubmit={runClassify} loading={running} buttonLabel="Predict Delay Risk" />
        </Card>

        <Card title="Risk Assessment & Mitigation">
          {result ? (
            <div className="space-y-4">
              <div className="flex items-center justify-between p-5 rounded-xl bg-slate-50 border border-slate-200">
                <div>
                  <div className="text-xs text-slate-500 uppercase font-semibold">Delay Probability</div>
                  <div className="text-4xl font-extrabold font-mono text-slate-900 mt-1">{result.delay_probability_pct}%</div>
                  <div className="text-xs text-slate-500 mt-1">
                    Predicted Status: <span className="font-bold text-slate-800">{result.predicted_status}</span> (threshold {Math.round(result.calibrated_threshold * 100)}%)
                  </div>
                </div>
                <RiskBadge risk={result.risk_category} />
              </div>

              <div>
                <h4 className="text-xs font-bold uppercase text-slate-500 mb-2">Key Contributing Factors</h4>
                <ul className="space-y-1.5 text-xs text-slate-700">
                  {result.contributing_factors.map((f, i) => (
                    <li key={i} className="flex items-center gap-2 bg-white border border-slate-200 rounded-lg px-3 py-2">
                      <AlertTriangle className="w-3.5 h-3.5 text-amber-600 shrink-0" /> {f}
                    </li>
                  ))}
                </ul>
              </div>

              <div className="p-3.5 rounded-xl bg-blue-50 border border-blue-200 text-xs text-blue-900">
                <span className="font-bold">Recommended Action:</span> {result.recommended_action}
              </div>
            </div>
          ) : (
            <div className="py-16 text-center text-sm text-slate-400">Run a prediction to evaluate delay probability and risk tier.</div>
          )}
        </Card>
      </div>

      {modelInfo?.comparison_results?.length > 0 && (
        <Card title="Classifier Benchmark (Accuracy, Precision, Recall, F1, ROC-AUC)">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 uppercase">
                  <th className="py-2">Model</th>
                  <th className="py-2">Accuracy</th>
                  <th className="py-2">Precision</th>
                  <th className="py-2">Recall</th>
                  <th className="py-2">F1-Score</th>
                  <th className="py-2">ROC-AUC</th>
                  <th className="py-2">Confusion Matrix (TN / FP / FN / TP)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono">
                {modelInfo.comparison_results.map((m) => (
                  <tr key={m.model_name}>
                    <td className="py-2.5 font-sans font-semibold text-slate-900">{m.model_name}</td>
                    <td className="py-2.5">{m.accuracy}</td>
                    <td className="py-2.5">{m.precision}</td>
                    <td className="py-2.5">{m.recall}</td>
                    <td className="py-2.5 font-bold text-blue-700">{m.f1_score}</td>
                    <td className="py-2.5 font-bold text-emerald-700">{m.roc_auc}</td>
                    <td className="py-2.5">{m.confusion_matrix?.tn} / {m.confusion_matrix?.fp} / {m.confusion_matrix?.fn} / {m.confusion_matrix?.tp}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}

export function RouteIntelligencePage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [routeCalc, setRouteCalc] = useState(null);
  const [originCity, setOriginCity] = useState("Delhi NCR");
  const [destCity, setDestCity] = useState("Mumbai");

  useEffect(() => {
    api.get("/routes/intelligence/").then((res) => setData(res.data)).finally(() => setLoading(false));
  }, []);

  const compareRoute = async () => {
    const o = HUB_COORDS[originCity];
    const d = HUB_COORDS[destCity];
    const res = await api.post("/routes/intelligence/", {
      origin_lat: o.lat,
      origin_lon: o.lon,
      destination_lat: d.lat,
      destination_lon: d.lon,
    });
    setRouteCalc(res.data);
  };

  if (loading) return <LoadingState />;

  const corridors = data?.corridors || [];
  const inefficient = corridors.filter((c) => c.is_inefficient);

  const mapLines = [];
  if (routeCalc) {
    mapLines.push({ positions: routeCalc.primary_route.geometry, color: "#dc2626", weight: 4, label: "Primary Route" });
    mapLines.push({ positions: routeCalc.alternative_corridor.geometry, color: "#2563eb", weight: 3, dashed: true, label: "Alternative Corridor" });
  } else {
    inefficient.slice(0, 8).forEach((c) => {
      mapLines.push({
        positions: [[c.origin_lat, c.origin_lon], [c.destination_lat, c.destination_lon]],
        color: "#dc2626",
        weight: 2.5,
        label: `${c.corridor} (Efficiency ${c.efficiency_score})`,
      });
    });
  }

  return (
    <div>
      <PageHeader title="Route Intelligence & Corridor Optimization" subtitle="Planned vs actual detour analysis, OSRM routing lookup, and corridor efficiency scoring" />
      <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mb-6">
        <KpiCard title="Corridors Analyzed" value={data?.total_corridors_analyzed || 0} icon={Radar} />
        <KpiCard title="Inefficient Corridors" value={data?.inefficient_corridors_count || 0} tone="red" />
        <KpiCard title="Active DB Routes" value={data?.active_routes?.length || 0} tone="blue" />
      </div>

      <div className="grid lg:grid-cols-3 gap-6 mb-6">
        <Card title="Interactive Route Comparison" subtitle="Primary vs alternative waypoint corridor">
          <div className="space-y-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Origin City</label>
              <select value={originCity} onChange={(e) => setOriginCity(e.target.value)} className="w-full px-3 py-2 text-sm border rounded-lg">
                {Object.keys(HUB_COORDS).map((c) => <option key={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Destination City</label>
              <select value={destCity} onChange={(e) => setDestCity(e.target.value)} className="w-full px-3 py-2 text-sm border rounded-lg">
                {Object.keys(HUB_COORDS).map((c) => <option key={c}>{c}</option>)}
              </select>
            </div>
            <button onClick={compareRoute} className="w-full py-2 bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold rounded-lg">
              Compute Route &amp; Alternative
            </button>
            {routeCalc && (
              <div className="space-y-2 text-xs pt-2 border-t">
                <div className="p-2.5 bg-red-50 border border-red-200 rounded-lg">
                  <div className="font-bold text-red-900">Primary ({routeCalc.primary_route.source})</div>
                  <div className="font-mono mt-0.5">{routeCalc.primary_route.distance_km} km &bull; ~{routeCalc.primary_route.estimated_freeflow_hrs}h free-flow</div>
                </div>
                <div className="p-2.5 bg-blue-50 border border-blue-200 rounded-lg">
                  <div className="font-bold text-blue-900">Alternative Waypoint Corridor</div>
                  <div className="font-mono mt-0.5">{routeCalc.alternative_corridor.distance_km} km &bull; ~{routeCalc.alternative_corridor.estimated_freeflow_hrs}h</div>
                </div>
                <p className="text-[11px] text-slate-500">{routeCalc.primary_route.traffic_note}</p>
              </div>
            )}
          </div>
        </Card>

        <Card title="Geospatial Corridor Map" className="lg:col-span-2">
          <LogisticsMap height="340px" polylines={mapLines} />
        </Card>
      </div>

      <Card title="Corridor Efficiency Rankings" subtitle={`Formula: ${data?.efficiency_formula || ""}`}>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 uppercase">
                <th className="py-2.5 px-3">Corridor</th>
                <th className="py-2.5 px-3">Volume</th>
                <th className="py-2.5 px-3">Planned / Actual (km)</th>
                <th className="py-2.5 px-3">Detour %</th>
                <th className="py-2.5 px-3">Delay Rate</th>
                <th className="py-2.5 px-3">Success Rate</th>
                <th className="py-2.5 px-3">Efficiency Score</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {corridors.slice(0, 20).map((c) => (
                <tr key={c.corridor} className="hover:bg-slate-50">
                  <td className="py-2.5 px-3 font-semibold text-slate-900">{c.corridor}</td>
                  <td className="py-2.5 px-3 font-mono">{c.shipment_volume}</td>
                  <td className="py-2.5 px-3 font-mono">{c.avg_planned_km} / {c.avg_actual_km}</td>
                  <td className="py-2.5 px-3 font-mono text-amber-700">+{c.detour_overhead_pct}%</td>
                  <td className="py-2.5 px-3 font-mono">{c.delay_rate_pct}%</td>
                  <td className="py-2.5 px-3 font-mono text-emerald-700">{c.success_rate_pct}%</td>
                  <td className="py-2.5 px-3">
                    <span className={`font-mono font-bold px-2 py-0.5 rounded ${c.is_inefficient ? "bg-red-50 text-red-700" : "bg-emerald-50 text-emerald-700"}`}>
                      {c.efficiency_score}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

export function HighRiskZonesPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/analytics/high-risk-zones/").then((res) => setData(res.data)).finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState />;

  const zones = data?.zones || [];
  const hotspots = data?.dbscan_hotspots || [];

  return (
    <div>
      <PageHeader title="High-Risk Delivery Zone Detection" subtitle="K-Means regional clustering and DBSCAN spatial hotspot detection" />
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <KpiCard title="K-Means Zones" value={data?.kmeans_clusters || 0} icon={MapPin} />
        <KpiCard title="Silhouette Score" value={data?.kmeans_silhouette_score || 0} tone="blue" />
        <KpiCard title="DBSCAN Hotspots" value={data?.dbscan_hotspots_count || 0} tone="red" />
        <KpiCard title="High-Risk Zones" value={zones.filter((z) => z.risk_level === "High Risk").length} tone="amber" />
      </div>

      <Card title="Spatial Risk Clusters & Incident Hotspots" subtitle={`Risk Formula: ${data?.risk_formula || ""}`} className="mb-6">
        <LogisticsMap height="400px" zones={zones} hotspots={hotspots} />
      </Card>

      <Card title="Zone Risk Assessment Table">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 uppercase">
                <th className="py-2.5 px-3">Zone</th>
                <th className="py-2.5 px-3">Primary City / Region</th>
                <th className="py-2.5 px-3">Shipments</th>
                <th className="py-2.5 px-3">Delay Rate</th>
                <th className="py-2.5 px-3">Failure Rate</th>
                <th className="py-2.5 px-3">Risk Score</th>
                <th className="py-2.5 px-3">Category</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {zones.map((z) => (
                <tr key={z.zone_id} className="hover:bg-slate-50">
                  <td className="py-2.5 px-3 font-mono font-bold">{z.zone_id}</td>
                  <td className="py-2.5 px-3 font-semibold">{z.primary_city} ({z.region})</td>
                  <td className="py-2.5 px-3 font-mono">{z.total_shipments}</td>
                  <td className="py-2.5 px-3 font-mono">{z.delay_rate_pct}%</td>
                  <td className="py-2.5 px-3 font-mono text-red-700">{z.failure_rate_pct}%</td>
                  <td className="py-2.5 px-3 font-mono font-bold">{z.risk_score}/100</td>
                  <td className="py-2.5 px-3"><RiskBadge risk={z.risk_level} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

export function PerformanceAnalyticsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/analytics/performance/").then((res) => setData(res.data)).finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader title="Delivery Performance Analytics" subtitle="Documented operational metrics across agents, vehicles, and warehouse hubs" />

      <div className="bg-slate-900 text-slate-200 rounded-xl p-4 text-xs grid md:grid-cols-3 gap-4">
        <div><span className="font-bold text-white">On-Time %:</span> {data?.methodology?.on_time_pct}</div>
        <div><span className="font-bold text-white">Failure Rate %:</span> {data?.methodology?.failure_rate_pct}</div>
        <div><span className="font-bold text-white">Transport Cost:</span> {data?.methodology?.estimated_transport_cost}</div>
      </div>

      <Card title="Delivery Agent Performance">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 uppercase">
                <th className="py-2.5 px-3">Agent</th>
                <th className="py-2.5 px-3">Region</th>
                <th className="py-2.5 px-3">Total / Delivered</th>
                <th className="py-2.5 px-3">On-Time %</th>
                <th className="py-2.5 px-3">Failure %</th>
                <th className="py-2.5 px-3">Avg Duration</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(data?.agents || []).map((a) => (
                <tr key={a.agent_code}>
                  <td className="py-2.5 px-3 font-semibold">{a.name} ({a.agent_code})</td>
                  <td className="py-2.5 px-3">{a.region}</td>
                  <td className="py-2.5 px-3 font-mono">{a.total_shipments} / {a.delivered}</td>
                  <td className="py-2.5 px-3 font-mono text-emerald-700 font-bold">{a.on_time_pct}%</td>
                  <td className="py-2.5 px-3 font-mono text-red-700">{a.failure_rate_pct}%</td>
                  <td className="py-2.5 px-3 font-mono">{a.avg_duration_hrs}h</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card title="Vehicle Fleet Cost & Delay Performance">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 uppercase">
                <th className="py-2.5 px-3">Vehicle</th>
                <th className="py-2.5 px-3">Type / Region</th>
                <th className="py-2.5 px-3">Shipments</th>
                <th className="py-2.5 px-3">Distance (km)</th>
                <th className="py-2.5 px-3">Est. Fuel (L)</th>
                <th className="py-2.5 px-3">Est. Cost (&#8377;)</th>
                <th className="py-2.5 px-3">Delay Freq</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-mono">
              {(data?.vehicles || []).map((v) => (
                <tr key={v.registration_number}>
                  <td className="py-2.5 px-3 font-bold text-slate-900">{v.registration_number}</td>
                  <td className="py-2.5 px-3 font-sans">{v.vehicle_type} ({v.region})</td>
                  <td className="py-2.5 px-3">{v.shipment_count}</td>
                  <td className="py-2.5 px-3">{v.distance_covered_km}</td>
                  <td className="py-2.5 px-3">{v.estimated_fuel_liters}</td>
                  <td className="py-2.5 px-3 font-bold">&#8377;{v.estimated_transport_cost}</td>
                  <td className="py-2.5 px-3">{v.delay_frequency_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
