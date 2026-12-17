import { useEffect, useMemo, useState } from 'react'
import './App.css'

type Place = { name: string; region: string; latitude: number; longitude: number }
type ForecastHour = {
  time: string; temperature_2m: number | null; apparent_temperature: number | null
  relative_humidity_2m: number | null; precipitation_probability: number | null
  wind_speed_10m: number | null; visibility: number | null; uv_index: number | null
  weather_code: number | null; european_aqi: number | null; us_aqi: number | null
  pm2_5: number | null; pm10: number | null
}
type Conditions = { timezone: string; hourly: ForecastHour[]; air_quality: { status: 'available' | 'unavailable'; unavailable_reason: string | null } }
type Analysis = { score: number | null; label: string; scale: string; average_factor_scores: Record<string, number | null>; explanations: string[]; hours_analyzed: number }

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')
const places: Place[] = [
  { name: 'Mumbai', region: 'Maharashtra, India', latitude: 19.076, longitude: 72.8777 },
  { name: 'Pune', region: 'Maharashtra, India', latitude: 18.5204, longitude: 73.8567 },
  { name: 'Bengaluru', region: 'Karnataka, India', latitude: 12.9716, longitude: 77.5946 },
]
function localDate(date: Date) { return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}` }
const days = Array.from({ length: 3 }, (_, offset) => {
  const date = new Date(); date.setDate(date.getDate() + offset)
  return { value: localDate(date), label: new Intl.DateTimeFormat('en-IN', { weekday: 'long', day: 'numeric', month: 'short' }).format(date) }
})
function description(code: number | null) { if (code === null) return 'Conditions unavailable'; if (code === 0) return 'Clear sky'; if (code <= 2) return 'Partly cloudy'; if (code === 3) return 'Overcast'; if (code <= 48) return 'Fog'; if (code <= 57) return 'Drizzle'; if (code <= 67) return 'Rain'; if (code <= 77) return 'Snow'; if (code <= 82) return 'Rain showers'; if (code <= 86) return 'Snow showers'; return 'Thunderstorm' }
function icon(code: number | null) { if (code === null) return '—'; if (code === 0) return '☀️'; if (code <= 2) return '🌤️'; if (code === 3) return '☁️'; if (code <= 48) return '🌫️'; if (code <= 67) return '🌧️'; if (code <= 77) return '🌨️'; return '🌦️' }
function hourLabel(value: string) { const h = Number(value.slice(11, 13)); return `${h % 12 || 12} ${h < 12 ? 'AM' : 'PM'}` }
function number(value: number | null | undefined, suffix = '') { return value == null ? 'Unavailable' : `${Math.round(value * 10) / 10}${suffix}` }
function average(values: Array<number | null | undefined>) { const present = values.filter((value): value is number => value != null); return present.length ? present.reduce((sum, value) => sum + value, 0) / present.length : null }
async function errorText(response: Response) { try { const body = await response.json(); return typeof body.detail === 'string' ? body.detail : `Request failed (${response.status})` } catch { return `Request failed (${response.status})` } }

function App() {
  const [place, setPlace] = useState(places[0]); const [day, setDay] = useState(days[0].value)
  const [start, setStart] = useState('09:00'); const [end, setEnd] = useState('15:00')
  const [conditions, setConditions] = useState<Conditions | null>(null); const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [weatherLoading, setWeatherLoading] = useState(true); const [analysisLoading, setAnalysisLoading] = useState(true)
  const [weatherError, setWeatherError] = useState(''); const [analysisError, setAnalysisError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      setWeatherLoading(true); setWeatherError(''); setConditions(null)
      try {
        const params = new URLSearchParams({ lat: String(place.latitude), lon: String(place.longitude) })
        const response = await fetch(`${API_BASE}/conditions?${params}`, { signal: controller.signal })
        if (!response.ok) throw new Error(await errorText(response))
        setConditions(await response.json() as Conditions)
      } catch (error) {
        if (error instanceof DOMException && error.name === 'AbortError') return
        setWeatherError(error instanceof Error ? error.message : 'Could not load the forecast')
      } finally { if (!controller.signal.aborted) setWeatherLoading(false) }
    }
    void load(); return () => controller.abort()
  }, [place])

  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      setAnalysisLoading(true); setAnalysisError(''); setAnalysis(null)
      try {
        const response = await fetch(`${API_BASE}/shifts/analyze`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: controller.signal, body: JSON.stringify({ latitude: place.latitude, longitude: place.longitude, date: day, start_time: start, end_time: end }) })
        if (!response.ok) throw new Error(await errorText(response))
        const result = await response.json() as { analysis: Analysis }
        setAnalysis(result.analysis)
      } catch (error) {
        if (error instanceof DOMException && error.name === 'AbortError') return
        setAnalysisError(error instanceof Error ? error.message : 'Could not analyze this shift')
      } finally { if (!controller.signal.aborted) setAnalysisLoading(false) }
    }
    void load(); return () => controller.abort()
  }, [place, day, start, end])

  const hours = useMemo(() => (conditions?.hourly ?? []).filter(item => item.time.startsWith(day) && Number(item.time.slice(11, 13)) >= Number(start.slice(0, 2)) && Number(item.time.slice(11, 13)) < Number(end.slice(0, 2))), [conditions, day, start, end])
  const current = hours[0]
  const temp = average(hours.map(item => item.apparent_temperature ?? item.temperature_2m))
  const wind = average(hours.map(item => item.wind_speed_10m)); const humidity = average(hours.map(item => item.relative_humidity_2m))
  const uv = average(hours.map(item => item.uv_index)); const aqi = average(hours.map(item => item.european_aqi))
  const pm25 = average(hours.map(item => item.pm2_5)); const rain = average(hours.map(item => item.precipitation_probability))
  const selectedDay = days.find(item => item.value === day)?.label ?? day
  const dateLabel = new Intl.DateTimeFormat('en-IN', { weekday: 'long', day: 'numeric', month: 'long' }).format(new Date(`${day}T12:00:00`))
  const factors = analysis?.average_factor_scores

  return <div className="shell">
    <aside className="sidebar"><a className="brand" href="#top"><span className="mark">w</span>Warm<span>Shift</span></a><small className="nav-label">WORKSPACE</small><a className="nav active" href="#top">▦　 Overview</a><a className="nav" href="#planner">▤　 Shift planner</a><a className="nav" href="#locations">⌖　 Locations <b>3</b></a><div className="side-bottom"><div className="help">ⓘ　<strong>Need a hand?</strong><small>How WarmShift works</small></div><div className="user"><i>NS</i><span><strong>Neha Singh</strong><small>Personal workspace</small></span></div></div></aside>
    <main id="top"><header><span>Workspace　/　<strong>Overview</strong></span><span className="sample">● {weatherLoading ? 'Loading forecast' : weatherError ? 'Forecast unavailable' : 'Live forecast'}　　♧　 NS</span></header>
      <div className="content"><div className="welcome"><div><small>✳　YOUR DAY, AT A GLANCE</small><h1>Plan a better shift.</h1><p>See the weather picture before you head outdoors.</p></div><div className="date">▦　 <b>{dateLabel}</b><small>{place.name}, India{conditions?.timezone ? ` · ${conditions.timezone}` : ''}</small></div></div>
        <section className="panel" id="planner"><div className="sect-head"><div><small>SHIFT PLANNER</small><h2>Set up your shift</h2></div><span>01　 Planning details</span></div><div className="form"><label>LOCATION<select value={place.name} onChange={event => setPlace(places.find(item => item.name === event.target.value) ?? places[0])}>{places.map(item => <option key={item.name}>{item.name}</option>)}</select></label><label>DAY<select value={day} onChange={event => setDay(event.target.value)}>{days.map(item => <option key={item.value} value={item.value}>{item.label}</option>)}</select></label><label>SHIFT HOURS<div className="times"><input aria-label="Shift starts" type="time" step="3600" value={start} onChange={event => setStart(event.target.value)} /> to <input aria-label="Shift ends" type="time" step="3600" value={end} onChange={event => setEnd(event.target.value)} /></div></label><button onClick={() => document.getElementById('forecast')?.scrollIntoView({ behavior: 'smooth' })}>View forecast　→</button></div></section>
        <section id="forecast" className="forecast"><div className="sect-head"><div><small>WEATHER OVERVIEW</small><h2>Conditions in {place.name}</h2></div><button className="link" onClick={() => setPlace(places[(places.indexOf(place) + 1) % places.length])}>Compare locations　→</button></div>
          <article className="weather">{weatherLoading ? <div className="api-state" role="status">Loading live weather and air-quality data…</div> : weatherError ? <div className="api-state error" role="alert">{weatherError}. Check that the WarmShift API is running, then change the location to retry.</div> : !hours.length ? <div className="api-state" role="status">No forecast hours are available for this date and shift window.</div> : <>
            <div className="weather-top"><div><small>{place.name} · {place.region}</small><div className="current"><span>{icon(current?.weather_code ?? null)}</span><strong>{number(temp, '°')}</strong><p>{description(current?.weather_code ?? null)}<small>Feels like {number(current?.apparent_temperature, '°')}</small></p></div></div>
              <div className="stats"><div>≋　Wind <b>{number(wind, ' km/h')}</b></div><div>◌　Humidity <b>{number(humidity, '%')}</b></div><div>☼　UV index <b>{number(uv)}</b></div><div>⌁　European AQI <b>{conditions?.air_quality.status === 'unavailable' ? 'Unavailable' : number(aqi)}</b></div><div>◦　PM2.5 <b>{conditions?.air_quality.status === 'unavailable' ? 'Unavailable' : number(pm25, ' μg/m³')}</b></div></div>
              <div className="score">✳　<strong>{analysisLoading ? '…' : analysis?.score ?? '—'}</strong><small>{analysisLoading ? 'Analyzing shift' : analysis?.label || analysisError || 'No analysis'}<br />Prototype indicator · 0–100</small></div>
            </div><div className="hours-head"><b>Hourly forecast</b><span>{selectedDay} · {start} – {end}</span></div><div className="hours">{hours.map(item => <div key={item.time}><small>{hourLabel(item.time)}</small><span>{icon(item.weather_code)}</span><b>{number(item.temperature_2m, '°')}</b><small>◦ {number(item.precipitation_probability, '%')}</small><small>≋ {number(item.wind_speed_10m, ' km/h')}</small></div>)}</div>
            <div className="air-note">AQI values use the European scale where available. Unreported readings remain unavailable.</div></>}
          </article>{analysisError && !weatherError && <p className="api-note" role="alert">Shift analysis unavailable: {analysisError}</p>}</section>
        <section className="insights" id="locations"><div className="sect-head"><div><small>PLAN WITH CONTEXT</small><h2>What to keep in mind</h2></div><span>ⓘ Informational only</span></div>
          {analysisLoading ? <div className="api-state">Analyzing the selected shift window…</div> : analysisError ? <div className="api-state error" role="alert">{analysisError}</div> : analysis ? <><div className="cards"><article>☼　<b>Temperature</b><p>{factors?.temperature == null ? 'Temperature data is unavailable for this shift.' : `Prototype factor score ${factors.temperature}/100 using apparent temperature where available.`}</p></article><article>◒　<b>Precipitation</b><p>{factors?.precipitation == null ? 'Precipitation data is unavailable for this shift.' : `Average precipitation chance is ${number(rain, '%')}; prototype factor score ${factors.precipitation}/100.`}</p></article><article>⌁　<b>Air quality</b><p>{conditions?.air_quality.status === 'unavailable' || factors?.air_quality == null ? 'Air-quality data is unavailable for some or all selected hours.' : `European AQI averages ${number(aqi)} and PM2.5 averages ${number(pm25, ' μg/m³')} for this shift.`}</p></article></div><p className="api-note">{analysis.explanations[0]} The score is an informational prototype heuristic, not guidance about whether to work.</p></> : <div className="api-state">No analysis is available for this window.</div>}
        </section><footer>WarmShift · Weather-aware shift planning <span>Forecast from Open-Meteo. Follow local guidance and official alerts.</span></footer>
      </div>
    </main>
  </div>
}

export default App
