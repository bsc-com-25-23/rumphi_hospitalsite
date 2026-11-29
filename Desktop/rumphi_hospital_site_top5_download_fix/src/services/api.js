import axios from 'axios';
export const API_BASE = 'http://localhost:8000/api/v1';
export const client = axios.create({ baseURL: API_BASE, timeout: 15000 });
export const request = async (method, url, { params, data } = {}) => (await client.request({ method, url, params, data })).data;
