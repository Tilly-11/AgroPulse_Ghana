# AgroPulse Ghana

Hyper-local precision agronomy, smart irrigation, and multi-season crop rotation platform tailored to Ghana's agro-ecological zones, soil profiles, and micro-climates.

## Overview
**AgroPulse Ghana** translates live meteorological feeds, satellite solar/soil datasets, and FAO-56 agronomic models into actionable farming guidance. Designed for Ghanaian farmers, agricultural extension officers, and home gardeners, the platform replaces static planting calendars with real-time weather-responsive advisories across Ghana's Bimodal (Southern/Middle) and Unimodal (Northern) rainfall regimes.

## Core Features
* **Interactive Farm Plot Mapper:** Draw exact field or garden polygons anywhere in Ghana to calculate plot acreage/hectares via PostGIS, classify Agro-Ecological Zones, and retrieve baseline soil water-holding capacity.
* **Daily Agro-Weather & Field Alerts:** Live weather and 7-day forecasts with Ghana-specific operational alerts, including optimal spraying/fertilizer wind windows, Harmattan desiccation warnings (Nov–Feb), and heavy-rain runoff alerts.
* **Dynamic Planting Advisor:** Evaluates 5-day cumulative rainfall (≥ 20mm onset validation) and 14-day seasonal outlooks to classify 12+ Ghanaian crops (*Maize Obatanpa, Cowpea, Groundnut, Cassava, Yam, Tomato, Pepper Legon 18, Okra, Garden Eggs, Rice, Sorghum, Soybean*) into **Safe to Sow**, **Wait (False Start Risk)**, or **Irrigation Required**.
* **Smart Irrigation Rotation Engine:** Computes daily crop evapotranspiration (\(ET_c = ET_0 \times K_c\)) and soil water balance, automatically adjusting watering schedules for forecasted rain and converting deficits into **mm**, **Liters**, and **15-liter watering cans**.
* **Multi-Season Crop Rotation Planner:** Tracks plot history to recommend next-season crops that replenish soil nitrogen, interrupt pest/disease cycles, and fit Major vs. Minor season durations.
* **Offline-First Progressive Web App (PWA):** Caches forecasts, active schedules, and crop advisories in IndexedDB/Service Workers for uninterrupted use in rural areas with intermittent connectivity.

## Tech Stack
* **Frontend:** Next.js 14+ (App Router), TypeScript, Tailwind CSS, Leaflet, IndexedDB (`idb`), `@ducanh2912/next-pwa`
* **Backend:** Python 3.11+, FastAPI, SQLAlchemy (Async), GeoAlchemy2, Pydantic v2
* **Database:** PostgreSQL + PostGIS + TimescaleDB
* **External Data Sources:**
  * [Open-Meteo API](https://open-meteo.com) — Primary meteorological forecasts, historical rainfall, and ET₀
  * [NASA POWER API](https://nasa.gov) — Backup solar radiation and West African climate normals
  * [ISRIC SoilGrids](https://soilgrids.org) — Baseline soil texture (sand/silt/clay) and organic carbon profiles

## Project Structure
```text
agropulse-ghana/
├── backend/       # FastAPI REST API, PostGIS models, weather/soil ingestion, & agronomy engine
└── frontend/      # Next.js App Router UI, Leaflet polygon mapper, & offline PWA client
