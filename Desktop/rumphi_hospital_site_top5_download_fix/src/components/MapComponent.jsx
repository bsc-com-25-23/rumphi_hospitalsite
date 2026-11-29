import { MapContainer, TileLayer, ZoomControl, CircleMarker, Popup } from 'react-leaflet';
import GeoJSONLayer from './GeoJSONLayer.jsx';
import MapLegend from './MapLegend.jsx';
import { colorFor } from '../utils/colors.js';
export default function MapComponent({ data, layer, context }) {
  const style = (f) => ({ color: '#334155', weight: 1, fillOpacity: 0.65, fillColor: colorFor(layer, f.properties) });
  style.key = layer;
  const outline = () => ({ color: '#1e3a5f', weight: 3, fill: false });
  return (
    <div className="absolute inset-0">
      <MapContainer center={[-10.9, 33.85]} zoom={9} zoomControl={false} scrollWheelZoom>
        <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" attribution="© OpenStreetMap" />
        <ZoomControl position="topright" />
        <GeoJSONLayer data={data} styleFn={style} label={(p) => p.name} />
        {context?.boundary && <GeoJSONLayer data={context.boundary} styleFn={outline} label={() => 'Rumphi District'} />}
        {context?.facilities?.features.map((f, i) => (
          <CircleMarker key={i} center={[f.geometry.coordinates[1], f.geometry.coordinates[0]]} radius={5} pathOptions={{ color: '#fff', weight: 1.5, fillColor: '#1d4ed8', fillOpacity: 1 }}>
            <Popup>Existing health facility</Popup>
          </CircleMarker>))}
      </MapContainer>
      <div className="absolute right-3 top-28 z-[1000] flex h-9 w-9 flex-col items-center justify-center rounded-full bg-white text-[10px] font-bold shadow">▲<span>N</span></div>
      <MapLegend layer={layer} facilities={!!context?.facilities} />
    </div>
  );
}
