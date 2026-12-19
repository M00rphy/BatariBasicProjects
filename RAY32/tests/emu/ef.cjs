// Headless Atari 2600 for the 64K EF ROMs that tools/ray32.py builds (Javatari core, see get_javatari.py).
// Env: ROM (required) path to the .bin   SYM (required) path to the .sym   STD=NTSC|PAL   JAVATARI_DIR (optional)
const fs = require('fs'), path = require('path'), vm = require('vm');
const root = process.env.JAVATARI_DIR || path.resolve(__dirname, '../../.toolchain/javatari');
const find = name => { const walk = d => { for (const f of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, f.name); if (f.isDirectory()) { const r = walk(p); if (r) return r; } else if (f.name === name + '.js') return p; } }; return walk(path.join(root, 'src/main')); };
global.jt = {}; global.window = global;
global.Javatari = { AUDIO_MONITOR_BUFFER_BASE: 5, AUDIO_MONITOR_BUFFER_SIZE: 512, AUDIO_SIGNAL_BUFFER_RATIO: 2, AUDIO_SIGNAL_ADD_FRAMES: 2 };
for (const f of ['Util', 'ConsoleControls', 'M6502', 'Pia', 'Ram', 'TiaPalettes', 'TiaAudioChannel', 'AudioSignal', 'TiaAudio', 'VideoSignal', 'VideoStandard', 'Tia', 'Bus', 'Cartridge']) {
  const p = find(f); if (!p) throw new Error('Javatari not found: run: python3 tests/emu/get_javatari.py'); vm.runInThisContext(fs.readFileSync(p, 'utf8'), { filename: f });
}
const bytes = fs.readFileSync(process.env.ROM); if (bytes.length !== 65536) throw new Error('expected a 64K ROM');
let bank = 15; const cart = Object.create(jt.Cartridge.base); cart.powerOn = () => { bank = 15; };
const sc = bytes.slice(0xfff8, 0xfffc).toString() === 'EFSC' ? new Uint8Array(128) : null;   // Superchip: write $f000, read $f080
cart.read = a => { const n = a & 4095; if (n >= 0xfe0 && n <= 0xfef) bank = n - 0xfe0; if (sc && n >= 128 && n < 256) return sc[n - 128]; return bytes[bank * 4096 + n]; };
cart.write = (a, v) => { const n = a & 4095; if (n >= 0xfe0 && n <= 0xfef) bank = n - 0xfe0; if (sc && n < 128) sc[n] = v; };
const cpu = new jt.M6502(), pia = new jt.Pia(), ram = new jt.Ram();
const audio = { connectAudioSignal(a) { this.signal = a; a.setFps(60); }, disconnectAudioSignal() {}, audioClockPulse() { this.signal?.audioClockPulse(); } };
const tia = new jt.Tia(cpu, pia, audio), bus = new jt.Bus(cpu, tia, pia, ram); tia.getAudioOutput().connectAudioSocket(audio); bus.setCartridge(cart);
let lines = [], sync = false, last = [], lengths = [];
const monitor = { setVideoStandard() {}, nextLine(pixels, vs) { lines.push(Uint32Array.from(pixels)); const rising = vs && !sync; sync = vs; if (rising || lines.length >= 600) { last = lines; lengths.push(lines.length); lines = []; return true; } return false; }, refresh() {}, currentLine() { return lines.length; }, showOSD() {}, videoSignalOff() {} };
tia.getVideoOutput().connectMonitor(monitor); tia.setVideoStandard(jt.VideoStandard[process.env.STD || 'NTSC']); bus.powerOn();
const sym = {}; for (const l of fs.readFileSync(process.env.SYM, 'utf8').split('\n')) { const m = l.match(/^(\S+)\s+([0-9a-f]{4,5})\b/i); if (m) sym[m[1]] = parseInt(m[2], 16); }
// TIA sound registers as the CPU writes them
const aud = { C0: 0, C1: 0, F0: 0, F1: 0, V0: 0, V1: 0 }; const AUDMAP = { 0x15: 'C0', 0x16: 'C1', 0x17: 'F0', 0x18: 'F1', 0x19: 'V0', 0x1a: 'V1' };
const w = bus.write.bind(bus); bus.write = function (a, v) { const r = AUDMAP[a & 0x3f]; if (r && (a & 0x1080) === 0) aud[r] = v & 31; return w(a, v); };
module.exports = {
  sym, aud, ram, cpu, tia,
  bank: () => bank,
  sc: i => sc[i],   // Superchip byte
  mem: a => ram.read(typeof a === 'string' ? sym[a] : a),
  poke: (a, v) => ram.write(typeof a === 'string' ? sym[a] : a, v),
  press: (key, on) => { pia.controlStateChanged(jt.ConsoleControls[key], on); tia.controlStateChanged(jt.ConsoleControls[key], on); },
  frames: n => { for (let i = 0; i < n; i++) tia.frame(); },
  // frame lengths (lines) seen so far, without the first boot frames
  hist: () => lengths.slice(3).reduce((a, n) => (a[n] = (a[n] || 0) + 1, a), {}),
  resetHist: () => { lengths = []; },
  image: (file) => { const px = Buffer.alloc(160 * last.length * 3); for (let y = 0; y < last.length; y++) for (let x = 0; x < 160; x++) { const c = last[y][x + 68], i = (y * 160 + x) * 3; px[i] = c & 255; px[i + 1] = c >>> 8 & 255; px[i + 2] = c >>> 16 & 255; } fs.writeFileSync(file, Buffer.concat([Buffer.from('P6\n160 ' + last.length + '\n255\n'), px])); },
};
