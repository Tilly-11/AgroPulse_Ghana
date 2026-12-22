import { openDB } from "idb";
const db = () => openDB("agropulse", 1, { upgrade(d) { d.createObjectStore("cache"); } });
export const save = async (k: string, v: unknown) => (await db()).put("cache", v, k);
export const load = async <T,>(k: string): Promise<T | undefined> => (await db()).get("cache", k);
