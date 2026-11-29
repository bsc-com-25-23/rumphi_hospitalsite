export const SUIT = { S1: '#14532d', S2: '#84cc16', S3: '#facc15', N: '#dc2626' };
export const SUIT_LABEL = { S1: 'Highly Suitable (S1)', S2: 'Moderately Suitable (S2)', S3: 'Marginally Suitable (S3)', N: 'Not Suitable (N)' };
const ramp = (v, min, max, a, b) => {
  const t = Math.max(0, Math.min(1, (v - min) / (max - min)));
  return `rgb(${a.map((c, i) => Math.round(c + (b[i] - c) * t)).join(',')})`;
};
const META = {
  road: { p: 'dist_road_km', min: 0, max: 10, a: [254, 243, 199], b: [180, 83, 9], unit: ' km' },
  facility: { p: 'dist_facility_km', min: 0, max: 25, a: [219, 234, 254], b: [30, 64, 175], unit: ' km' },
  water: { p: 'dist_water_km', min: 0, max: 10, a: [207, 250, 254], b: [14, 116, 144], unit: ' km' },
};
export const colorFor = (layer, p) => {
  if (layer === 'suitability') return SUIT[p.suitability] || '#999';
  const m = META[layer];
  return m ? ramp(p[m.p], m.min, m.max, m.a, m.b) : '#cbd5e1';
};
export const legendFor = (layer) => {
  if (layer === 'suitability') return Object.keys(SUIT).map((k) => [SUIT_LABEL[k], SUIT[k]]);
  const m = META[layer];
  return [m.min, (m.min + m.max) / 2, m.max].map((v) => [`${v}${m.unit}`, ramp(v, m.min, m.max, m.a, m.b)]);
};
