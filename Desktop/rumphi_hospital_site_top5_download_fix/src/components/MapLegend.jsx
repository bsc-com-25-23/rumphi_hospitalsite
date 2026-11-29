import { legendFor } from '../utils/colors.js';
export default function MapLegend({ layer, facilities }) {
  return (
    <div className="absolute bottom-4 right-4 z-[1000] rounded-md bg-white/95 p-3 text-xs shadow">
      <div className="mb-1 font-semibold">Legend</div>
      {legendFor(layer).map(([label, color]) => <div key={label} className="flex items-center gap-2"><span className="inline-block h-3 w-4 rounded-sm border" style={{ background: color }} />{label}</div>)}
      {facilities && <div className="mt-1 flex items-center gap-2"><span className="inline-block h-3 w-3 rounded-full border-2 border-white bg-blue-700 shadow" />Existing health facility</div>}
    </div>
  );
}
