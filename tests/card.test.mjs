import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const source = readFileSync(new URL('../custom_components/webostv_air_pointer/frontend/card.js', import.meta.url), 'utf8');
const { aim, soften, smooth, encode, isWebosTv } = await import('data:text/javascript,' + encodeURIComponent(source));
const r = (alpha, beta, gamma) => ({ alpha, beta, gamma });
const G = 9.8, c = Math.SQRT1_2, flat = { x: 0, y: 0, z: G }, upright = { x: 0, y: G, z: 0 };
const near = (v, x, y) => assert(Math.abs(v.x - x) < 0.01 && Math.abs(v.y - y) < 0.01, JSON.stringify(v));

test('flat phone: turning right moves right, raising it moves up', () => {
  near(aim(r(0, 0, -20), flat), 20, 0);
  near(aim(r(20, 0, 0), flat), 0, -20);
});
test('tilted phone: turning right stays horizontal', () => near(aim(r(0, -20 * c, -20 * c), { x: 0, y: G * c, z: G * c }), 20, 0));
test('rolled phone: raising it stays vertical', () => near(aim(r(20 * c, 0, 20 * c), { x: -G * c, y: 0, z: G * c }), 0, -20));
test('upright phone', () => { near(aim(r(0, -20, 0), upright), 20, 0); near(aim(r(20, 0, 0), upright), 0, -20); });
test('landscape', () => near(aim(r(0, -20, 0), flat, 90), 0, -20));
test('no accelerometer: device axes', () => near(aim(r(0, 0, -20), null), 20, 0));
test('dead zone is continuous', () => {
  assert.equal(soften(0.2), 0);
  assert.equal(soften(-5), -5);
  assert(soften(0.31) < 0.01 && soften(0.7) > 0 && soften(0.7) < 0.7);
});
test('smoothing steadies slow motion and follows fast motion', () => {
  assert(smooth(0, 2) < 1);
  assert.equal(smooth(0, 60), 60);
});
test('frames match the server format', () => {
  const view = new DataView(encode(7, -12, 300, true).buffer);
  assert.deepEqual([view.getUint8(0), view.getInt16(1, true), view.getInt16(3, true), view.getUint8(5)], [7, -12, 300, 1]);
  assert.equal(new DataView(encode(1, 99999, 0).buffer).getInt16(1, true), 32767);
});
test('only webOS media players are suggested', () => {
  const hass = { entities: { 'media_player.tv': { platform: 'webostv' }, 'switch.tv': { platform: 'webostv' }, 'media_player.hifi': { platform: 'cast' } } };
  assert.deepEqual(['media_player.tv', 'switch.tv', 'media_player.hifi', 'media_player.x'].map(id => isWebosTv(hass, id)), [true, false, false, false]);
});
