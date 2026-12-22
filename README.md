# AgroPulse Ghana

Hyper-local precision agronomy and smart irrigation web application tailored to Ghana's agro-ecological zones, climate patterns, and staple crops.

## Overview
**AgroPulse Ghana** translates live meteorological data and soil profiles into actionable farming decisions—helping farmers, extension officers, and home gardeners optimize planting windows, conserve water, and protect soil fertility across Ghana's Bimodal (Southern/Middle) and Unimodal (Northern) rainfall zones.

## Core Features
* **Ghana Farm & Garden Pinning:** Select any of Ghana's 16 Regions or drop a GPS pin to auto-detect your Agro-Ecological Zone and baseline soil texture.
* **Daily Agro-Weather & Field Alerts:** Real-time weather and 7-day forecast featuring spraying/fertilizer wind windows, Harmattan desiccation alerts (Nov–Feb), and heavy-rain runoff warnings.
* **Dynamic Planting Advisor:** Validates 5-day cumulative rainfall (≥ 20mm onset threshold) and 14-day forecasts to classify 10+ Ghanaian crops (*Maize Obatanpa, Cowpea, Groundnut, Cassava, Yam, Tomato, Pepper Legon 18, Okra, Garden Eggs, Rice*) into **Safe to Sow**, **Wait (False Start Risk)**, or **Requires Irrigation**.
* **Smart Irrigation Rotation:** Calculates daily crop water loss ($ET_c = ET_0 \times K_c$), skips watering days when rain is forecasted, and converts water requirements into **Liters** and **15-liter watering cans**.
* **Crop Rotation Planner:** Recommends next-season crops to replenish soil nitrogen (e.g., legumes after cereals) and break pest/disease cycles.

## Tech Stack (MVP)
* **Frontend & API:** Next.js 14+ (App Router), TypeScript, Tailwind CSS
* **Mapping:** Leaflet (`react-leaflet`)
* **Weather & Soil Data:** Open-Meteo Forecast API & ISRIC SoilGrids REST API (free, no API keys required)
* **Storage:** Browser `localStorage` (zero-setup persistence for saved plots)

## Quick Start

1. **Install dependencies:**
   ```bash
   npm install
