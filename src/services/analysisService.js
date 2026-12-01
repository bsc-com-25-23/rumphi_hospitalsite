import { request } from './api.js';
export const getZones = () => request('get', '/districts/rumphi');
export const getContext = () => request('get', '/context/rumphi');
export const analyze = (payload) => request('post', '/suitability/analyze', { data: payload });
