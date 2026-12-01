import { useEffect, useState } from 'react';
import { Loader2, FileDown, PanelLeftClose, PanelLeftOpen } from 'lucide-react';
import MapComponent from './components/MapComponent.jsx';
import { analyze, getContext, getZones } from './services/analysisService.js';
import { OPTIONS } from './data/options.js';
import { SUIT, SUIT_LABEL } from './utils/colors.js';
import { downloadCSV } from './utils/export.js';

const LAYERS = [['suitability', 'Result'], ['road', 'Road'], ['facility', 'Facility'], ['water', 'Water']];
const FIELDS = [['road', 'Distance to road', 'road_max_km'], ['facility', 'Distance from existing facilities', 'facility_min_km'], ['water', 'Distance from rivers and lakes', 'water_min_km']];

export default function App() {
  const [zones, setZones] = useState(null);
  const [context, setContext] = useState(null);
  const [mapError, setMapError] = useState('');
  const [layer, setLayer] = useState('road');
  const [f, setF] = useState({ road: '', facility: '', water: '' });
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);
  const [apiError, setApiError] = useState('');
  const [result, setResult] = useState(null);
  const [open, setOpen] = useState(true);

  useEffect(() => {
    setMapError(''); setResult(null);
    getZones().then(setZones).catch((e) => { setZones(null); setMapError(`Could not load map data: ${e.response?.data?.detail || e.message}`); });
    getContext().then(setContext).catch(() => setContext(null));
  }, []);

  const run = async () => {
    const e = {};
    Object.keys(f).forEach((k) => { if (!f[k]) e[k] = 'Please choose'; });
    setErrors(e); setApiError('');
    if (Object.keys(e).length) return;
    setLoading(true);
    try {
      const payload = { district: 'Rumphi' };
      FIELDS.forEach(([k, , name]) => { payload[name] = +f[k]; });
      const r = await analyze(payload); setResult(r); setLayer('suitability');
    } catch (err) { setApiError(`Analysis failed: ${err.response?.data?.detail || err.message}. Is the backend running at http://localhost:8000?`); }
    finally { setLoading(false); }
  };

  return (
    <div className="flex h-screen flex-col">
      <header className="flex items-center gap-3 bg-forest px-4 py-3 text-white">
        <div><div className="text-lg font-bold leading-tight">RumphiHospitalSite</div><div className="text-xs text-white/80">Hospital site suitability for Rumphi District, Malawi</div></div>
      </header>
      <div className="relative flex-1">
        <MapComponent data={result ? result.geojson : zones} layer={layer} context={context} />
        <button className="absolute left-3 top-3 z-[1100] rounded bg-white p-2 shadow" onClick={() => setOpen(!open)} aria-label="Toggle panel">{open ? <PanelLeftClose className="h-5 w-5" /> : <PanelLeftOpen className="h-5 w-5" />}</button>
        {open && (
          <aside className="absolute left-3 top-14 z-[1000] max-h-[calc(100%-4.5rem)] w-[calc(100%-1.5rem)] space-y-3 overflow-y-auto rounded-lg bg-white p-4 shadow-lg sm:w-80">
            {mapError && <div className="rounded bg-red-50 px-2 py-1 text-xs text-red-700">{mapError}</div>}
            <h2 className="font-semibold text-forest">Find a hospital site</h2>
            <p className="text-xs text-gray-500">Choose your requirements for a new hospital.</p>
            {FIELDS.map(([k, label]) => (
              <label key={k} className="block text-sm"><span className="mb-1 block font-medium">{label}</span>
                <select className="input" value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })}><option value="">Choose…</option>{OPTIONS[k].map(([t, v]) => <option key={v} value={v}>{t}</option>)}</select>
                {errors[k] && <span className="text-xs text-red-600">{errors[k]}</span>}</label>))}
            {apiError && <div className="rounded bg-red-50 p-2 text-xs text-red-700">{apiError}</div>}
            <button className="btn btn-primary w-full justify-center" onClick={run} disabled={loading}>{loading && <Loader2 className="h-4 w-4 animate-spin" />}{loading ? 'Checking…' : 'Find Suitable Sites'}</button>
            <div><div className="mb-1 text-xs font-medium text-gray-500">Map layer</div>
              <div className="flex flex-wrap gap-1">{LAYERS.map(([id, name]) => <button key={id} disabled={id === 'suitability' && !result} onClick={() => setLayer(id)} className={`btn px-2 py-1 text-xs ${layer === id ? 'btn-primary' : 'btn-ghost'} disabled:opacity-40`}>{name}</button>)}</div></div>
            {result && (
              <div className="space-y-2 border-t pt-3">
                <h3 className="font-semibold text-forest">Suitability in Rumphi</h3>
                {Object.keys(SUIT).map((k) => {
                  const pct = result.total ? (result.areas[k] / result.total) * 100 : 0;
                  return <div key={k} className="text-xs"><div className="flex justify-between"><span>{SUIT_LABEL[k]}</span><span>{result.areas[k].toLocaleString()} ha ({pct.toFixed(0)}%)</span></div><div className="h-2 rounded bg-gray-100"><div className="h-2 rounded" style={{ width: `${pct}%`, background: SUIT[k] }} /></div></div>;
                })}
                <div className="text-xs"><div className="mb-1 font-medium">Best sites (S1)</div>
                  {result.best?.length ? <ol className="list-decimal space-y-1 pl-4">{result.best.map((b) => <li key={b.name + b.lat}>{b.name}{b.ta ? ` (${b.ta})` : ''}: {b.lat.toFixed(3)}, {b.lng.toFixed(3)} · {b.road_km.toFixed(1)} km to road · {b.facility_km.toFixed(1)} km to nearest facility</li>)}</ol> : <div className="text-gray-500">No highly suitable sites. Try relaxing a requirement.</div>}</div>
                <button className="btn btn-ghost w-full justify-center" onClick={() => downloadCSV((result.best || []).slice(0, 5).map((site, index) => ({
                  Rank: index + 1,
                  'Recommended site name': site.site_name || `${site.name || `Land unit ${index + 1}`} — ${site.ta || 'Traditional Authority not specified'}`,
                  'Land unit ID': site.name || 'Not specified',
                  'Traditional Authority / location': site.ta || 'Not specified',
                  District: 'Rumphi',
                  Latitude: Number(site.lat?.toFixed?.(6) ?? site.lat),
                  Longitude: Number(site.lng?.toFixed?.(6) ?? site.lng),
                  'Area (ha)': site.area_ha,
                  'Suitability class': site.suitability || 'S1 (Highly Suitable)',
                  'Distance to road (km)': site.road_km,
                  'Distance to nearest existing health facility (km)': site.facility_km,
                  'Distance to water (km)': site.water_km,
                  'Ranking basis': 'Highly suitable (S1); ranked by distance from existing facility, then road proximity',
                })), 'rumphi_top_5_actual_site_locations.csv')}><FileDown className="h-4 w-4" />Download Top 5 Actual Site Locations CSV</button>
              </div>)}
          </aside>)}
      </div>
    </div>
  );
}
