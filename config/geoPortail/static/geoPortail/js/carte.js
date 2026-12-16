'use strict';

// ── Configuration des couches ────────────────────────────────────────────────
const COUCHES = [
  { id: 'ecoles',          label: 'Éducation',      emoji: '🏫', color: '#2196F3', endpoint: '/api/ecoles/'          },
  { id: 'santes',          label: 'Santé',           emoji: '🏥', color: '#F44336', endpoint: '/api/santes/'          },
  { id: 'marches',         label: 'Commerce',        emoji: '🛒', color: '#FFC107', endpoint: '/api/marches/'         },
  { id: 'transports',      label: 'Transport',       emoji: '🚌', color: '#4CAF50', endpoint: '/api/transports/'      },
  { id: 'sports',          label: 'Sport',           emoji: '⚽', color: '#FF9800', endpoint: '/api/sports/'          },
  { id: 'administrations', label: 'Administration',  emoji: '🏛️', color: '#9C27B0', endpoint: '/api/administrations/' },
  { id: 'securites',       label: 'Sécurité',        emoji: '🚔', color: '#607D8B', endpoint: '/api/securites/'       },
];

// ── Carte Leaflet ─────────────────────────────────────────────────────────────
const map = L.map('map', { zoomControl: true }).setView([5.432, -4.013], 13);

L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
  maxZoom: 19,
  referrerPolicy: 'strict-origin-when-cross-origin',
  attribution: '&copy; OpenStreetMap contributors',
}).addTo(map);

// Échelle graphique (m / km) — position bas gauche
L.control.scale({ imperial: false, maxWidth: 150, position: 'bottomleft' }).addTo(map);

// ── Nord cartographique ───────────────────────────────────────────────────────
const NordControl = L.Control.extend({
  options: { position: 'bottomright' },
  onAdd: function() {
    const div = L.DomUtil.create('div', 'nord-rose');
    div.innerHTML = `
      <svg width="44" height="44" viewBox="0 0 44 44" xmlns="http://www.w3.org/2000/svg">
        <circle cx="22" cy="22" r="21" fill="rgba(13,32,22,0.88)" stroke="#009A44" stroke-width="1.5"/>
        <polygon points="22,4 26,20 22,18 18,20" fill="#F77F00"/>
        <polygon points="22,40 18,24 22,26 26,24" fill="#fff" opacity=".7"/>
        <line x1="22" y1="4" x2="22" y2="40" stroke="#444" stroke-width=".5"/>
        <line x1="4"  y1="22" x2="40" y2="22" stroke="#444" stroke-width=".5"/>
        <text x="22" y="13" text-anchor="middle" fill="#F77F00" font-size="7" font-weight="bold" font-family="Arial">N</text>
      </svg>`;
    div.title = 'Nord';
    return div;
  }
});
new NordControl().addTo(map);

// ── Coordonnées du curseur ────────────────────────────────────────────────────
const CoordsControl = L.Control.extend({
  options: { position: 'bottomleft' },
  onAdd: function() {
    this._div = L.DomUtil.create('div', 'coords-box');
    this._div.innerHTML = 'Lat: — | Lng: —';
    return this._div;
  },
  update: function(lat, lng) {
    this._div.innerHTML = `Lat: ${lat.toFixed(5)} | Lng: ${lng.toFixed(5)}`;
  }
});
const coordsCtrl = new CoordsControl();
coordsCtrl.addTo(map);
map.on('mousemove', function(e) {
  coordsCtrl.update(e.latlng.lat, e.latlng.lng);
});

// ── État ──────────────────────────────────────────────────────────────────────
const layers   = {};   // id → L.GeoJSON
const active   = {};   // id → bool
const counts   = {};   // id → int

// ── Helpers ───────────────────────────────────────────────────────────────────
function makeIcon(color) {
  return L.divIcon({
    className: '',
    html: `<div class="infra-marker" style="background:${color}"></div>`,
    iconSize: [14, 14],
    iconAnchor: [7, 7],
  });
}

function etatClass(val) {
  if (!val) return '';
  const v = val.toLowerCase();
  if (v.includes('bon') || v.includes('amén')) return 'etat-bon';
  if (v.includes('dégradé') || v.includes('mauvais') || v.includes('endomm') || v.includes('médiocre')) return 'etat-degrade';
  return '';
}

function formatVal(v) {
  if (v === null || v === undefined || v === '') return '—';
  return v;
}

// ── Fiche latérale ────────────────────────────────────────────────────────────
function showFiche(props, couche) {
  const panel  = document.getElementById('fiche-panel');
  const content = document.getElementById('fiche-content');
  panel.style.display = 'block';

  const rows = Object.entries(props)
    .filter(([k]) => !['id', 'uuid'].includes(k))
    .map(([k, v]) => {
      const isEtat = k === 'etat_infra' || k === 'etat_voirie';
      const cls    = isEtat ? etatClass(String(v || '')) : '';
      const label  = k.replace(/_/g, ' ');
      if (k === 'observations') return '';  // traité séparément
      return `<div class="fiche-row">
        <span class="fiche-key">${label}</span>
        <span class="fiche-val ${cls}">${formatVal(v)}</span>
      </div>`;
    }).join('');

  const obs = props.observations
    ? `<div class="fiche-obs">💬 ${props.observations}</div>` : '';

  content.innerHTML = `
    <div class="fiche-title">${props.nom || '—'}</div>
    <div class="fiche-badge">${couche.emoji} ${couche.label}</div>
    ${rows}
    ${obs}
    <button class="btn-fermer" onclick="document.getElementById('fiche-panel').style.display='none'">✕ Fermer</button>
  `;
}

// ── Chargement d'une couche ───────────────────────────────────────────────────
async function loadCouche(couche) {
  try {
    const res  = await fetch(couche.endpoint + '?format=json');
    const data = await res.json();
    counts[couche.id] = data.features ? data.features.length : 0;

    const layer = L.geoJSON(data, {
      pointToLayer(feature, latlng) {
        return L.marker(latlng, { icon: makeIcon(couche.color) });
      },
      onEachFeature(feature, layer) {
        const p = feature.properties;
        const etatCls = etatClass(String(p.etat_infra || p.etat_voirie || ''));
        const etatTxt = p.etat_infra || p.etat_voirie || '—';
        const etatColor = etatCls === 'etat-bon' ? '#5de89a' : etatCls === 'etat-degrade' ? '#ff8fa8' : '#ccc';
        const popupContent = `
          <div style="font-family:'Segoe UI',sans-serif;min-width:180px;">
            <div style="font-weight:700;font-size:14px;margin-bottom:4px;color:#1a3822;">${p.nom || '—'}</div>
            <div style="font-size:12px;color:#555;margin-bottom:6px;">${couche.emoji} ${couche.label}</div>
            <div style="font-size:12px;margin-bottom:3px;">
              <span style="color:#888;">État : </span>
              <span style="color:${etatColor};font-weight:600;">${etatTxt}</span>
            </div>
            ${p.quartier ? `<div style="font-size:12px;"><span style="color:#888;">Quartier : </span>${p.quartier}</div>` : ''}
            ${p.observations ? `<div style="font-size:11px;color:#666;margin-top:5px;font-style:italic;">${p.observations}</div>` : ''}
          </div>`;
        layer.bindPopup(popupContent, { maxWidth: 260 });
        layer.on('mouseover', function() { this.openPopup(); });
        layer.on('mouseout',  function() { this.closePopup(); });
      },
    });

    layers[couche.id] = layer;
    active[couche.id] = true;
    layer.addTo(map);
    updateLayerBtn(couche.id);
    updateStats();
  } catch (e) {
    console.error('Erreur chargement', couche.id, e);
  }
}

// ── Toggle couche ─────────────────────────────────────────────────────────────
function toggleCouche(id) {
  if (!layers[id]) return;
  if (active[id]) {
    map.removeLayer(layers[id]);
    active[id] = false;
  } else {
    layers[id].addTo(map);
    active[id] = true;
  }
  updateLayerBtn(id);
}

function updateLayerBtn(id) {
  const btn = document.getElementById('btn-' + id);
  if (!btn) return;
  if (active[id]) btn.classList.add('active');
  else btn.classList.remove('active');
  const countEl = btn.querySelector('.layer-count');
  if (countEl) countEl.textContent = counts[id] ?? '';
}

// ── UI : boutons de couches ────────────────────────────────────────────────────
function buildLayerControls() {
  const container = document.getElementById('layer-controls');
  COUCHES.forEach(c => {
    const btn = document.createElement('button');
    btn.id = 'btn-' + c.id;
    btn.className = 'layer-btn';
    btn.style.setProperty('--color', c.color);
    btn.innerHTML = `
      <span class="layer-dot"></span>
      <span class="layer-name">${c.emoji} ${c.label}</span>
      <span class="layer-count">…</span>
    `;
    btn.addEventListener('click', () => toggleCouche(c.id));
    container.appendChild(btn);
  });
}

// ── Stats ─────────────────────────────────────────────────────────────────────
function updateStats() {
  fetch('/api/stats/?format=json')
    .then(r => r.json())
    .then(data => {
      const row = document.getElementById('stats-row');
      const labels = {
        ecoles: '🏫 Écoles', centres_sante: '🏥 Santé', marches: '🛒 Commerce',
        transports: '🚌 Transport', sports: '⚽ Sport',
        administrations: '🏛️ Admin', securites: '🚔 Sécurité', total: '📍 Total',
      };
      row.innerHTML = Object.entries(labels).map(([k, l]) =>
        `<div class="stat-chip ${k === 'total' ? 'total' : ''}">
          <div class="stat-num">${data[k] ?? 0}</div>
          <div class="stat-label">${l}</div>
        </div>`
      ).join('');
    })
    .catch(() => {});
}

// ── Filtre bbox (étendue visible) ─────────────────────────────────────────────
let bboxTimer = null;
map.on('moveend', () => {
  clearTimeout(bboxTimer);
  bboxTimer = setTimeout(() => {
    const b = map.getBounds();
    const bbox = `${b.getWest()},${b.getSouth()},${b.getEast()},${b.getNorth()}`;
    COUCHES.forEach(async c => {
      if (!active[c.id]) return;
      try {
        const res  = await fetch(`${c.endpoint}?format=json&bbox=${bbox}`);
        const data = await res.json();
        layers[c.id].clearLayers();
        layers[c.id].addData(data);
      } catch (e) { /* silencieux */ }
    });
  }, 600);
});

// ── Mesure de distance ────────────────────────────────────────────────────────
let mesureActif    = false;
let mesurePoints   = [];
let mesureMarkers  = [];
let mesureLine     = null;
let mesureTotalM   = 0;

function startMesure() {
  mesureActif = true;
  mesurePoints = []; mesureMarkers = []; mesureTotalM = 0;
  if (mesureLine) { map.removeLayer(mesureLine); mesureLine = null; }

  document.getElementById('mesure-panel').style.display = 'block';
  document.getElementById('mesure-info').textContent = 'Cliquez sur la carte pour ajouter des points…';
  document.getElementById('btn-mesure').classList.add('active');
  map.getContainer().style.cursor = 'crosshair';
}

function stopMesure() {
  mesureActif = false;
  mesureMarkers.forEach(m => map.removeLayer(m));
  if (mesureLine) { map.removeLayer(mesureLine); mesureLine = null; }
  mesurePoints = []; mesureMarkers = []; mesureTotalM = 0;

  document.getElementById('mesure-panel').style.display = 'none';
  document.getElementById('btn-mesure').classList.remove('active');
  map.getContainer().style.cursor = '';
}

map.on('click', e => {
  if (!mesureActif) return;

  const pt = e.latlng;
  if (mesurePoints.length > 0) {
    const prev = mesurePoints[mesurePoints.length - 1];
    mesureTotalM += prev.distanceTo(pt);
  }
  mesurePoints.push(pt);

  const dot = L.marker(pt, {
    icon: L.divIcon({ className: '', html: '<div class="mesure-point"></div>', iconSize: [10, 10], iconAnchor: [5, 5] }),
    interactive: false,
  }).addTo(map);
  mesureMarkers.push(dot);

  if (mesurePoints.length >= 2) {
    if (mesureLine) map.removeLayer(mesureLine);
    mesureLine = L.polyline(mesurePoints, { color: '#4f8ef7', weight: 2, dashArray: '6,4' }).addTo(map);
  }

  const dist = mesureTotalM >= 1000
    ? `${(mesureTotalM / 1000).toFixed(2)} km`
    : `${Math.round(mesureTotalM)} m`;
  document.getElementById('mesure-info').innerHTML =
    `📍 ${mesurePoints.length} point(s)<br>📏 Distance totale : <strong>${dist}</strong><br><small>Double-clic pour terminer</small>`;
});

map.on('dblclick', e => {
  if (!mesureActif) return;
  e.originalEvent.preventDefault();
  stopMesure();
});

// ── Export PNG ────────────────────────────────────────────────────────────────
function exportPNG() {
  // Collect all tile canvas elements from Leaflet
  const mapEl = document.getElementById('map');
  const canvases = mapEl.querySelectorAll('canvas');
  const pane = mapEl.querySelector('.leaflet-map-pane');

  // Use a hidden canvas to merge tiles + markers
  const out = document.createElement('canvas');
  out.width  = mapEl.clientWidth;
  out.height = mapEl.clientHeight;
  const ctx  = out.getContext('2d');

  // Fill background
  ctx.fillStyle = '#262626';
  ctx.fillRect(0, 0, out.width, out.height);

  try {
    canvases.forEach(c => {
      const rect = c.getBoundingClientRect();
      const mapRect = mapEl.getBoundingClientRect();
      ctx.drawImage(c, rect.left - mapRect.left, rect.top - mapRect.top);
    });
  } catch (e) {
    // Cross-origin tiles block canvas export → fallback to print
    window.print();
    return;
  }

  // Add markers (SVG layer) via foreignObject trick fallback to print on fail
  const svg = mapEl.querySelector('svg.leaflet-zoom-animated');
  if (svg) {
    const xml  = new XMLSerializer().serializeToString(svg);
    const blob = new Blob([xml], { type: 'image/svg+xml' });
    const url  = URL.createObjectURL(blob);
    const img  = new Image();
    img.onload = () => {
      const rect = svg.getBoundingClientRect();
      const mapRect = mapEl.getBoundingClientRect();
      ctx.drawImage(img, rect.left - mapRect.left, rect.top - mapRect.top);
      URL.revokeObjectURL(url);
      _downloadCanvas(out);
    };
    img.onerror = () => _downloadCanvas(out);
    img.src = url;
  } else {
    _downloadCanvas(out);
  }
}

function _downloadCanvas(canvas) {
  const a = document.createElement('a');
  a.download = `geoportail_abobo_${new Date().toISOString().slice(0,10)}.png`;
  a.href = canvas.toDataURL('image/png');
  a.click();
}

// ── Recherche par nom ─────────────────────────────────────────────────────────
let searchTimeout = null;

function buildSearchIndex() {
  const index = [];
  COUCHES.forEach(c => {
    if (!layers[c.id]) return;
    layers[c.id].eachLayer(layer => {
      const p = layer.feature && layer.feature.properties;
      if (p && p.nom) index.push({ nom: p.nom, couche: c, layer, props: p });
    });
  });
  return index;
}

document.getElementById('search-input').addEventListener('input', function () {
  clearTimeout(searchTimeout);
  const q = this.value.trim().toLowerCase();
  const resultsEl = document.getElementById('search-results');
  if (!q) { resultsEl.innerHTML = ''; return; }

  searchTimeout = setTimeout(() => {
    const idx = buildSearchIndex();
    const hits = idx.filter(e => e.nom.toLowerCase().includes(q)).slice(0, 10);
    if (!hits.length) {
      resultsEl.innerHTML = '<div style="color:#555c78;font-size:12px;padding:4px">Aucun résultat</div>';
      return;
    }
    resultsEl.innerHTML = hits.map((h, i) =>
      `<div class="search-result-item" data-idx="${i}">
         <div class="res-nom">${h.nom}</div>
         <div class="res-cat">${h.couche.emoji} ${h.couche.label}</div>
       </div>`
    ).join('');

    resultsEl.querySelectorAll('.search-result-item').forEach((el, i) => {
      el.addEventListener('click', () => {
        const h = hits[i];
        const latlng = h.layer.getLatLng();
        map.setView(latlng, 17);
        showFiche(h.props, h.couche);
        h.layer.fire('click');
        resultsEl.innerHTML = '';
        document.getElementById('search-input').value = h.nom;
      });
    });
  }, 300);
});

document.getElementById('search-clear').addEventListener('click', () => {
  document.getElementById('search-input').value = '';
  document.getElementById('search-results').innerHTML = '';
});

// ── Filtre par quartier ───────────────────────────────────────────────────────
let quartierActif = '';

fetch('/api/quartiers-list/')
  .then(r => r.json())
  .then(data => {
    const sel = document.getElementById('quartier-select');
    data.forEach(q => {
      const opt = document.createElement('option');
      opt.value = q; opt.textContent = q;
      sel.appendChild(opt);
    });
  })
  .catch(() => {});

document.getElementById('quartier-select').addEventListener('change', function () {
  quartierActif = this.value;
  COUCHES.forEach(async c => {
    if (!active[c.id]) return;
    const url = c.endpoint + '?format=json' + (quartierActif ? '&quartier=' + encodeURIComponent(quartierActif) : '');
    try {
      const res  = await fetch(url);
      const data = await res.json();
      layers[c.id].clearLayers();
      layers[c.id].addData(data);
      counts[c.id] = data.features ? data.features.length : 0;
      updateLayerBtn(c.id);
    } catch (e) {}
  });
  updateStats();
});

// ── Export GeoJSON ────────────────────────────────────────────────────────────
let exportMode = '';

function showExportPanel(mode) {
  exportMode = mode;
  document.getElementById('export-select').style.display = 'flex';
}

document.getElementById('btn-export-geojson').addEventListener('click', () => showExportPanel('geojson'));
document.getElementById('btn-export-csv').addEventListener('click',     () => showExportPanel('csv'));
document.getElementById('btn-export-cancel').addEventListener('click',  () => {
  document.getElementById('export-select').style.display = 'none';
});

document.getElementById('btn-export-confirm').addEventListener('click', async () => {
  const couche = document.getElementById('export-couche-select').value;
  const couche_map = {
    ecole: 'ecoles', centre_sante: 'santes', marche: 'marches',
    transport: 'transports', sport: 'sports',
    administration: 'administrations', securite: 'securites'
  };

  if (exportMode === 'geojson') {
    const url = `/api/${couche_map[couche]}/?format=json&limit=10000`;
    const res  = await fetch(url);
    const data = await res.json();
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/geo+json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `${couche}_abobo_${new Date().toISOString().slice(0,10)}.geojson`;
    a.click();
  } else {
    window.location.href = `/api/export/${couche}/csv/`;
  }
  document.getElementById('export-select').style.display = 'none';
});

// ── Boutons outils ────────────────────────────────────────────────────────────
document.getElementById('btn-mesure').addEventListener('click', () => {
  if (mesureActif) stopMesure();
  else startMesure();
});

document.getElementById('btn-mesure-stop').addEventListener('click', stopMesure);

document.getElementById('btn-print').addEventListener('click', () => window.print());

document.getElementById('btn-export-png').addEventListener('click', exportPNG);

// ── Analyses spatiales ────────────────────────────────────────────────────────
let bufferLayer   = null;
let analyseActif  = false;

function toggleAnalyses() {
  const btn  = document.getElementById('btn-analyses');
  const panel = document.getElementById('analyses-panel');
  analyseActif = !analyseActif;
  panel.style.display = analyseActif ? 'block' : 'none';
  btn.classList.toggle('active', analyseActif);
  if (analyseActif) loadAnalyses();
}

async function loadAnalyses() {
  // ── 1. Densité + ratio par quartier ─────────────────────────────────────
  try {
    const res  = await fetch('/api/stats/quartier/?format=json');
    const data = await res.json();
    const tbody = document.getElementById('tbl-quartier').querySelector('tbody');
    tbody.innerHTML = '';
    Object.entries(data).forEach(([q, d]) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${q}</td>
        <td>${d.population.toLocaleString('fr-FR')}</td>
        <td>${d.total_equipements}</td>
        <td>${d.ratio_pour_1000}</td>
        <td>${d.detail.ecoles}</td>
        <td>${d.detail.centres_sante}</td>
        <td>${d.detail.marches}</td>
      `;
      tbody.appendChild(tr);
    });
  } catch (e) { console.error('stats quartier', e); }

  // ── 2. Buffers zones d'influence ─────────────────────────────────────────
  if (bufferLayer) { map.removeLayer(bufferLayer); bufferLayer = null; }
  try {
    const res  = await fetch('/api/buffers/?format=json');
    const data = await res.json();
    const meta  = data.meta || {};
    document.getElementById('buffer-info').innerHTML =
      `<b>${meta.ecoles_bufferises}</b> écoles (rayon ${meta.rayon_ecole_m} m) · ` +
      `<b>${meta.centres_sante_bufferises}</b> centres de santé (rayon ${meta.rayon_sante_m} m)`;

    bufferLayer = L.geoJSON(data, {
      style(feature) {
        const isEcole = feature.properties.type === 'ecole';
        return {
          color:       isEcole ? '#2196F3' : '#F44336',
          weight:      1.5,
          dashArray:   '5,4',
          fillOpacity: 0.08,
          fillColor:   isEcole ? '#2196F3' : '#F44336',
        };
      },
      onEachFeature(feature, layer) {
        const p = feature.properties;
        layer.bindTooltip(`${p.type === 'ecole' ? '🏫' : '🏥'} ${p.nom} — ${p.rayon_m} m`, { sticky: true });
      },
    }).addTo(map);
  } catch (e) { console.error('buffers', e); }
}

function clearBuffers() {
  if (bufferLayer) { map.removeLayer(bufferLayer); bufferLayer = null; }
  document.getElementById('buffer-info').textContent = '';
}

// Bouton analyses
document.getElementById('btn-analyses').addEventListener('click', toggleAnalyses);
document.getElementById('btn-clear-buffers').addEventListener('click', clearBuffers);

// ── Couches WMS GeoServer ─────────────────────────────────────────────────────
const GS_URL  = 'http://localhost:8080/geoserver/abobo/wms';
const WMS_COUCHES = [
  { id: 'wms_ecoles',          layer: 'abobo:geoPortail_ecole',          label: '🏫 Écoles (WMS)',          color: '#2196F3' },
  { id: 'wms_santes',          layer: 'abobo:geoPortail_centresante',    label: '🏥 Santé (WMS)',            color: '#F44336' },
  { id: 'wms_marches',         layer: 'abobo:geoPortail_marche',         label: '🛒 Commerce (WMS)',         color: '#FFC107' },
  { id: 'wms_transports',      layer: 'abobo:geoPortail_transport',      label: '🚌 Transport (WMS)',        color: '#4CAF50' },
  { id: 'wms_sports',          layer: 'abobo:geoPortail_sport',          label: '⚽ Sport (WMS)',            color: '#FF9800' },
  { id: 'wms_administrations', layer: 'abobo:geoPortail_administration', label: '🏛️ Administration (WMS)',  color: '#9C27B0' },
  { id: 'wms_securites',       layer: 'abobo:geoPortail_securite',       label: '🚔 Sécurité (WMS)',        color: '#607D8B' },
];

const wmsLayers = {};

function buildWmsControls() {
  const container = document.getElementById('wms-controls');

  // Bouton Toutes WMS
  const btnAll = document.createElement('button');
  btnAll.className = 'layer-btn';
  btnAll.innerHTML = `<span class="layer-dot" style="background:linear-gradient(135deg,#F77F00,#009A44)"></span>
    <span class="layer-name">Toutes les couches</span>`;
  btnAll.addEventListener('click', () => {
    WMS_COUCHES.forEach(c => {
      if (!wmsLayers[c.id]) addWmsLayer(c);
      else removeWmsLayer(c);
    });
  });
  container.appendChild(btnAll);

  WMS_COUCHES.forEach(c => {
    const btn = document.createElement('button');
    btn.id = 'wms-btn-' + c.id;
    btn.className = 'layer-btn';
    btn.style.setProperty('--color', c.color);
    btn.innerHTML = `<span class="layer-dot" style="background:${c.color}"></span>
      <span class="layer-name" style="font-size:11px;">${c.label}</span>`;
    btn.addEventListener('click', () => {
      if (wmsLayers[c.id]) removeWmsLayer(c);
      else addWmsLayer(c);
    });
    container.appendChild(btn);
  });
}

function addWmsLayer(c) {
  const wmsLayer = L.tileLayer.wms(GS_URL, {
    layers:      c.layer,
    format:      'image/png',
    transparent: true,
    version:     '1.1.1',
    opacity:     0.85,
    attribution: 'GeoServer — Abobo ISE',
  });
  wmsLayer.addTo(map);
  wmsLayers[c.id] = wmsLayer;
  const btn = document.getElementById('wms-btn-' + c.id);
  if (btn) btn.classList.add('active');
}

function removeWmsLayer(c) {
  if (wmsLayers[c.id]) {
    map.removeLayer(wmsLayers[c.id]);
    delete wmsLayers[c.id];
  }
  const btn = document.getElementById('wms-btn-' + c.id);
  if (btn) btn.classList.remove('active');
}

// ── Gestion utilisateur / rôles ───────────────────────────────────────────────
const ROLES_LABELS = {
  superadmin:    { label: '👑 Super Admin',    color: '#fff' },
  administrateur:{ label: '🛡️ Administrateur', color: '#fff' },
  agent:         { label: '📋 Agent Mairie',   color: '#fff' },
  public:        { label: '🌍 Public',         color: '#fff' },
};

async function loadProfil() {
  try {
    const res  = await fetch('/api/profil/');
    const data = await res.json();
    const info  = document.getElementById('user-info');
    const btnIn = document.getElementById('btn-login');
    const btnOut= document.getElementById('btn-logout');

    if (data.authenticated) {
      const r = ROLES_LABELS[data.role] || ROLES_LABELS.public;
      info.innerHTML = `<span style="color:rgba(255,255,255,.75);font-size:12px;">${data.username}</span>`;
      btnOut.style.display = 'inline-block';
      btnIn.style.display  = 'none';

      // Afficher le lien Admin Django si staff
      if (data.role === 'superadmin' || data.role === 'administrateur') {
        const adminBtn = document.createElement('a');
        adminBtn.href  = '/admin/';
        adminBtn.target= '_blank';
        adminBtn.className = 'user-btn';
        adminBtn.textContent = '⚙️ Admin';
        document.getElementById('user-buttons').appendChild(adminBtn);
      }
    } else {
      info.innerHTML = `<span style="color:rgba(255,255,255,.8);font-size:11px;">🌍 Accès public</span>`;
      btnIn.style.display  = 'inline-block';
      btnOut.style.display = 'none';
    }
  } catch(e) { console.warn('profil', e); }
}

// ── Init ──────────────────────────────────────────────────────────────────────
buildLayerControls();
buildWmsControls();
updateStats();
COUCHES.forEach(loadCouche);
loadProfil();

// ── Hamburger sidebar (mobile) ────────────────────────────────────────────────
(function () {
  const toggle  = document.getElementById('sidebar-toggle');
  const sidebar = document.getElementById('sidebar');
  if (!toggle || !sidebar) return;

  // Crée l'overlay
  const overlay = document.createElement('div');
  overlay.id = 'sidebar-overlay';
  document.body.appendChild(overlay);

  function openSidebar() {
    sidebar.classList.add('open');
    overlay.classList.add('visible');
    toggle.innerHTML = '&times;';
  }
  function closeSidebar() {
    sidebar.classList.remove('open');
    overlay.classList.remove('visible');
    toggle.innerHTML = '&#9776;';
  }

  toggle.addEventListener('click', () => {
    sidebar.classList.contains('open') ? closeSidebar() : openSidebar();
  });
  overlay.addEventListener('click', closeSidebar);

  // Ferme sidebar après clic sur un bouton (mobile)
  sidebar.querySelectorAll('.layer-btn, .filtre-btn, #btn-analyses').forEach(btn => {
    btn.addEventListener('click', () => {
      if (window.innerWidth <= 768) closeSidebar();
    });
  });
})();
