import { GeoJSON } from 'react-leaflet';
// Reusable: data = GeoJSON FeatureCollection, styleFn(feature) => path style
export default function GeoJSONLayer({ data, styleFn, label = (p) => p.name || 'Feature' }) {
  if (!data) return null;
  const onEach = (feature, layer) => {
    const p = feature.properties || {};
    const rows = Object.entries(p).map(([k, v]) => `<tr><td style="padding-right:8px"><b>${k}</b></td><td>${v}</td></tr>`).join('');
    layer.bindPopup(`<div style="font-size:12px"><b>${label(p)}</b><table>${rows}</table></div>`);
    layer.on({ mouseover: (e) => e.target.setStyle({ weight: 3 }), mouseout: (e) => e.target.setStyle({ weight: 1 }) });
  };
  return <GeoJSON key={JSON.stringify(data).length + (styleFn?.key || '')} data={data} style={styleFn} onEachFeature={onEach} />;
}
