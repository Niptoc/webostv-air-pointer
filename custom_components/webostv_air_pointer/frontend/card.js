// Air Pointer card for LG webOS TV.
// Aim: hold the pad and move the phone (gyroscope). Touchpad: slide a finger. Short tap: click.
const TYPE = 'webostv-air-pointer-card';
const COMMAND = 'webostv_air_pointer/connect';
const PX_PER_DEGREE = 45;
const TOUCH_GAIN = 2.5;
const TAP_MS = 200;
const TAP_PX = 10;
const DEAD_ZONE = [0.3, 1.2]; // °/s: still below, full speed above
const STORAGE = 'webostv-air-pointer';

const ERRORS = { tv_unavailable: 'off', not_paired: 'unpaired', unknown_command: 'missing', unauthorized: 'unauthorized' };

const TEXTS = {
  en: {
    aim: 'Aim', touch: 'Touchpad', speed: 'Speed', pad: 'TV pointer',
    aimIdle: 'Hold here and move your phone, tap to click', aimActive: 'Move your phone',
    touchIdle: 'Slide to move the cursor, tap to click',
    noGyro: 'No gyroscope detected: use the touchpad', off: 'TV is off', failed: 'The TV did not accept the command',
    missing: 'Add the “Air Pointer” integration first', unpaired: 'Pair this TV in the “Air Pointer” integration', unauthorized: 'You are not allowed to control this TV',
    BACK: 'Back', HOME: 'Home', MENU: 'Menu', REWIND: 'Rewind', PLAY: 'Play', PAUSE: 'Pause', FASTFORWARD: 'Fast forward',
    entity: 'TV', name: 'Title', mode: 'Initial mode', initialSpeed: 'Initial speed', navigation: 'Back, Home and Menu buttons', playback: 'Playback buttons',
  },
  fr: {
    aim: 'Viser', touch: 'Pavé tactile', speed: 'Vitesse', pad: 'Pointeur de la TV',
    aimIdle: 'Gardez le doigt ici et bougez le téléphone, touchez pour cliquer', aimActive: 'Bougez le téléphone',
    touchIdle: 'Glissez pour déplacer la flèche, touchez pour cliquer',
    noGyro: 'Gyroscope non détecté : utilisez le pavé tactile', off: 'TV éteinte', failed: 'La TV a refusé la commande',
    missing: 'Ajoutez d’abord l’intégration « Air Pointer »', unpaired: 'Associez cette TV dans l’intégration « Air Pointer »', unauthorized: 'Vous n’avez pas le droit de commander cette TV',
    BACK: 'Retour', HOME: 'Accueil', MENU: 'Menu', REWIND: 'Retour rapide', PLAY: 'Lecture', PAUSE: 'Pause', FASTFORWARD: 'Avance rapide',
    entity: 'TV', name: 'Titre', mode: 'Mode initial', initialSpeed: 'Vitesse initiale', navigation: 'Boutons Retour, Accueil et Menu', playback: 'Boutons de lecture',
  },
};
const textsFor = language => TEXTS[(language ?? 'en').split('-')[0]] ?? TEXTS.en;
const BUTTONS = {
  navigation: [['BACK', 'mdi:arrow-u-left-top'], ['HOME', 'mdi:home'], ['MENU', 'mdi:menu']],
  playback: [['REWIND', 'mdi:rewind'], ['PLAY', 'mdi:play'], ['PAUSE', 'mdi:pause'], ['FASTFORWARD', 'mdi:fast-forward']],
};

const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

// Fades small rates out instead of cutting them, so slow gestures start without a jump.
export function soften(rate) {
  const [low, high] = DEAD_ZONE;
  return rate * Math.min(1, Math.max(0, (Math.abs(rate) - low) / (high - low)));
}

// Phone rotation rate (°/s, device axes) -> cursor rate (°/s, x to the right, y down).
// Gravity tells which way is up, so the gesture stays right when the phone is tilted.
export function aim(rotation, gravity, screenAngle = 0) {
  const w = [rotation.alpha, rotation.beta, rotation.gamma]; // X, Y, Z
  const g = gravity ? [gravity.x ?? 0, gravity.y ?? 0, gravity.z ?? 0] : [0, 0, 0];
  const size = Math.hypot(...g);
  const up = size > 1 ? g.map(v => v / size) : [0, 0, 1];
  const t = (screenAngle * Math.PI) / 180;
  const ahead = [Math.sin(t), Math.cos(t), 0];
  let right = [ahead[1] * up[2] - ahead[2] * up[1], ahead[2] * up[0] - ahead[0] * up[2], ahead[0] * up[1] - ahead[1] * up[0]];
  const length = Math.hypot(...right);
  right = length > 0.3 ? right.map(v => v / length) : [Math.cos(t), -Math.sin(t), 0]; // phone held upright
  return { x: -dot(w, up), y: -dot(w, right) };
}

// Low-pass filter that steadies a slow hand and stays out of the way of fast gestures.
export function smooth(previous, value) {
  const k = Math.min(1, 0.35 + Math.abs(value) / 60);
  return previous + (value - previous) * k;
}

export function encode(handlerId, dx, dy, click = false) {
  const clamp = v => Math.max(-32768, Math.min(32767, v));
  const view = new DataView(new ArrayBuffer(6));
  view.setUint8(0, handlerId);
  view.setInt16(1, clamp(dx), true);
  view.setInt16(3, clamp(dy), true);
  view.setUint8(5, click ? 1 : 0);
  return new Uint8Array(view.buffer);
}

export const isWebosTv = (hass, id) => id.startsWith('media_player.') && hass.entities?.[id]?.platform === 'webostv';

const STYLE = `
  ha-card{display:block;padding:12px}
  h2{margin:0 0 10px;font-size:16px;font-weight:500;color:var(--primary-text-color)}
  button{font:inherit;color:var(--primary-text-color);background:none;border:1px solid var(--divider-color);border-radius:10px;min-height:44px;cursor:pointer;-webkit-tap-highlight-color:transparent}
  button:focus-visible{outline:2px solid var(--primary-color);outline-offset:2px}
  .row{display:flex;gap:8px;margin-top:8px}
  .row button{flex:1}
  .modes{margin:0 0 10px}
  .modes button[aria-pressed=true]{background:var(--primary-color);border-color:var(--primary-color);color:var(--text-primary-color)}
  .pad{display:flex;align-items:center;justify-content:center;text-align:center;height:190px;padding:0 20px;box-sizing:border-box;border-radius:14px;background:var(--secondary-background-color);color:var(--secondary-text-color);touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}
  .pad.held{outline:2px solid var(--primary-color)}
  .off .pad,.off .keys{opacity:.5}
  label{display:flex;align-items:center;gap:10px;min-height:44px;margin-top:6px;color:var(--secondary-text-color)}
  input{flex:1;min-width:0;accent-color:var(--primary-color)}
`;

class AirPointerCard extends (globalThis.HTMLElement ?? class {}) {
  static getStubConfig(hass) {
    return { entity: Object.keys(hass.states).find(id => isWebosTv(hass, id)) ?? '' };
  }

  static getConfigForm() {
    const texts = textsFor(document.querySelector('home-assistant')?.hass?.language);
    return {
      schema: [
        { name: 'entity', required: true, selector: { entity: { filter: { integration: 'webostv', domain: 'media_player' } } } },
        { name: 'name', selector: { text: {} } },
        { name: 'mode', default: 'aim', selector: { select: { mode: 'dropdown', options: [{ value: 'aim', label: texts.aim }, { value: 'touch', label: texts.touch }] } } },
        { name: 'speed', default: 1, selector: { number: { min: 0.3, max: 3, step: 0.1, mode: 'slider' } } },
        { name: 'navigation', default: true, selector: { boolean: {} } },
        { name: 'playback', default: true, selector: { boolean: {} } },
      ],
      computeLabel: field => texts[field.name === 'speed' ? 'initialSpeed' : field.name],
    };
  }

  setConfig(config) {
    if (!config.entity) throw new Error('Select an LG webOS TV (entity).');
    const moved = this.config && this.config.entity !== config.entity;
    this.config = { mode: 'aim', speed: 1, navigation: true, playback: true, ...config };
    let saved = {};
    try { saved = JSON.parse(localStorage.getItem(STORAGE)) ?? {}; } catch { /* storage blocked */ }
    this.mode = ['aim', 'touch'].includes(saved.mode) ? saved.mode : this.config.mode;
    this.speed = Math.min(3, Math.max(0.3, Number(saved.speed) || Number(this.config.speed) || 1));
    this.rest = { x: 0, y: 0 };
    this.rate = { x: 0, y: 0 };
    this.onMotion ??= event => this.motion(event);
    if (moved) { this.disconnect(); this.connect(); }
    if (this._hass) this.draw();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    const on = !['off', 'unavailable', 'unknown', undefined].includes(hass.states[this.config.entity]?.state);
    const changed = on !== this.on;
    this.on = on;
    if (changed && on) this.error = null;
    if (first) { this.draw(); this.connect(); } else if (changed) this.refresh();
  }

  getCardSize() { return 5 + !!this.config?.navigation + !!this.config?.playback; }
  getGridOptions() { return { columns: 12, rows: 'auto', min_columns: 6 }; }

  connectedCallback() {
    addEventListener('devicemotion', this.onMotion);
    this.probe = setTimeout(() => { this.probed = true; this.refresh(); }, 1500);
    this.connect();
  }

  disconnectedCallback() {
    removeEventListener('devicemotion', this.onMotion);
    clearTimeout(this.probe);
    this.release();
    this.disconnect();
  }

  async connect() {
    if (!this._hass || !this.isConnected || this.session) return;
    // Home Assistant opens the session again by itself after a reconnection, with a new handler.
    const session = this._hass.connection.subscribeMessage(event => {
      if (session !== this.session) return;
      if (event.handler_id) this.handler = event.handler_id;
      if ('error' in event) this.error = event.error && (ERRORS[event.error] ?? 'failed');
      this.refresh();
    }, { type: COMMAND, entity_id: this.config.entity });
    this.session = session;
    try { await session; } catch (err) {
      if (session !== this.session) return;
      this.session = null;
      this.error = ERRORS[err?.code] ?? 'failed';
      this.refresh();
    }
  }

  disconnect() {
    this.session?.then(close => close(), () => {});
    this.session = this.handler = null;
  }

  draw() {
    const texts = this.texts = textsFor(this._hass.language);
    const root = this.shadowRoot ?? this.attachShadow({ mode: 'open' });
    root.innerHTML = `<style>${STYLE}</style><ha-card>${this.config.name ? '<h2></h2>' : ''}
      <div class="row modes"><button data-mode="aim">${texts.aim}</button><button data-mode="touch">${texts.touch}</button></div>
      <div class="pad" role="application" aria-label="${texts.pad}"><span></span></div>
      <div class="keys">${Object.keys(BUTTONS).filter(group => this.config[group]).map(group => `<div class="row">${BUTTONS[group].map(([key, icon]) =>
        `<button data-key="${key}" aria-label="${texts[key]}" title="${texts[key]}"><ha-icon icon="${icon}"></ha-icon></button>`).join('')}</div>`).join('')}</div>
      <label>${texts.speed} <input type="range" min="0.3" max="3" step="0.1" value="${this.speed}"></label></ha-card>`;
    if (this.config.name) root.querySelector('h2').textContent = this.config.name;
    for (const button of root.querySelectorAll('[data-mode]')) button.onclick = () => { this.mode = button.dataset.mode; this.save(); this.refresh(); };
    for (const button of root.querySelectorAll('[data-key]')) button.onclick = () => this.press(button.dataset.key);
    root.querySelector('input').oninput = event => { this.speed = Number(event.target.value); this.save(); };
    const pad = this.pad = root.querySelector('.pad');
    pad.oncontextmenu = event => event.preventDefault();
    pad.onpointerdown = event => {
      if (!this.on || this.touch) return;
      event.preventDefault();
      pad.setPointerCapture(event.pointerId);
      this.touch = { id: event.pointerId, time: performance.now(), x: event.clientX, y: event.clientY, path: 0 };
      this.rest = { x: 0, y: 0 };
      this.rate = { x: 0, y: 0 };
      this.refresh();
    };
    pad.onpointermove = event => {
      const touch = this.touch;
      if (event.pointerId !== touch?.id) return;
      const dx = event.clientX - touch.x, dy = event.clientY - touch.y;
      touch.x = event.clientX; touch.y = event.clientY; touch.path += Math.hypot(dx, dy);
      if (this.mode === 'touch') this.move(dx * TOUCH_GAIN, dy * TOUCH_GAIN);
    };
    pad.onpointerup = event => {
      const touch = this.touch;
      if (event.pointerId !== touch?.id) return;
      if (performance.now() - touch.time < TAP_MS && touch.path < TAP_PX) { this.send(0, 0, true); this.haptic(); }
      this.release();
    };
    pad.onpointercancel = pad.onlostpointercapture = () => this.release();
    this.refresh();
  }

  save() { try { localStorage.setItem(STORAGE, JSON.stringify({ mode: this.mode, speed: this.speed })); } catch { /* storage blocked */ } }
  haptic() { this.dispatchEvent(new CustomEvent('haptic', { detail: 'light', bubbles: true, composed: true })); }
  release() { this.touch = null; this.refresh(); }

  press(button) {
    this.haptic();
    this._hass.callService('webostv', 'button', { button }, { entity_id: this.config.entity });
  }

  refresh() {
    if (!this.pad) return;
    for (const button of this.shadowRoot.querySelectorAll('[data-mode]')) button.setAttribute('aria-pressed', button.dataset.mode === this.mode);
    this.pad.classList.toggle('held', !!this.touch);
    this.pad.parentElement.classList.toggle('off', !this.on);
    const key = !this.on ? 'off' : this.error ? this.error
      : this.mode === 'touch' ? 'touchIdle'
      : !this.gyro && this.probed ? 'noGyro'
      : this.touch ? 'aimActive' : 'aimIdle';
    this.pad.firstChild.textContent = this.texts[key];
  }

  motion(event) {
    const rotation = event.rotationRate;
    if (rotation?.alpha == null || Number.isNaN(rotation.alpha)) return;
    if (!this.gyro) { this.gyro = true; this.refresh(); }
    const now = performance.now(), dt = Math.min(0.05, (now - (this.last ?? now)) / 1000);
    this.last = now;
    // Ignore the first instants, so that a tap clicks without moving the cursor.
    if (!this.touch || this.mode !== 'aim' || now - this.touch.time < TAP_MS) return;
    const target = aim(rotation, event.accelerationIncludingGravity, screen.orientation?.angle ?? 0);
    this.rate = { x: smooth(this.rate.x, target.x), y: smooth(this.rate.y, target.y) };
    this.move(soften(this.rate.x) * dt * PX_PER_DEGREE, soften(this.rate.y) * dt * PX_PER_DEGREE);
  }

  move(x, y) {
    this.rest.x += x * this.speed;
    this.rest.y += y * this.speed;
    const dx = Math.trunc(this.rest.x), dy = Math.trunc(this.rest.y);
    if (!dx && !dy) return;
    this.rest.x -= dx;
    this.rest.y -= dy;
    this.send(dx, dy);
  }

  // One-way binary frames: no reply to wait for, so every motion event goes out at once.
  send(dx, dy, click = false) {
    const socket = this._hass.connection.socket;
    if (this.handler && socket?.readyState === 1) socket.send(encode(this.handler, dx, dy, click));
    else if (!this.session) this.connect();
  }
}

if (typeof customElements !== 'undefined' && !customElements.get(TYPE)) {
  customElements.define(TYPE, AirPointerCard);
  (window.customCards ??= []).push({
    type: TYPE,
    name: 'Air Pointer for LG webOS TV',
    description: 'Moves the TV cursor with your phone: aim with the gyroscope or use the touchpad.',
    documentationURL: 'https://github.com/Niptoc/webostv-air-pointer',
    preview: true,
    getEntitySuggestion: (hass, id) => isWebosTv(hass, id) ? { config: { type: `custom:${TYPE}`, entity: id } } : null,
  });
}
