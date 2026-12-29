// The 3D floor behind the page: thousands of pins, like the raised dots on a station platform.
// Equations rise out of it in light, and voices send waves through it.
// JavaScript works out how high every pin stands. The graphics card draws them.
// It is only for the eyes. Without it, every word is still on the page.

const field = (() => {
  const canvas = document.getElementById("field");
  const shine = document.getElementById("shine").getContext("2d"); // a small, blurred copy: the glow around the letters
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  let slow = false; // this device is too slow to move so many pins
  const still = () => slow || calm.matches; // then the floor changes at once, without moving

  const TALL = 2.7; // how high a letter stands. One unit is the distance between two pins
  const REST = 0.12; // how high every other pin stands
  const HILLS = 11; // how high the hills are
  const SHINE = 1.5; // how much brighter the ground is where it leans towards the lamp
  const HAND = { reach: 12, high: 2.6 }; // the pins that rise under the pointer, like dots under a hand
  // A voice sends rings through the floor. late: how many steps old a ring gets. speed: pins in one step
  const VOICE = { late: 58, speed: 2.1, high: 9, bright: 0.62 };
  const SPEAKERS = { left: [0.2, 0.5], centre: [0.5, 0.74], right: [0.8, 0.5] }; // where each voice comes from
  const ZOOM = 2.7; // like a camera lens: bigger sees less
  const NEAR = 1;
  const FAR = 500;
  const GRID = [250, 132]; // pins from left to right, and from far to near
  const GRID_NARROW = [120, 150];
  const SMOOTH = 42; // milliseconds between two pictures. If it takes longer, draw a smaller picture. A phone that saves battery takes 33
  const AWAKE = 5000; // milliseconds. After this long with nothing to do the floor rests, to save the battery
  const FONT = '800 100px "Anek Tamil", system-ui, sans-serif';

  const gl = canvas.getContext("webgl2", { antialias: true, powerPreference: "high-performance" });
  if (!gl) {
    document.getElementById("flat").hidden = false; // the equation of the first screen, in plain letters
    return { show() {}, say() {}, look() {}, listen() {}, splash() {} };
  }

  // ---------------------------------------------------------------- what the graphics card runs

  const PLACE = `#version 300 es
    layout(location = 0) in vec4 point;    // one corner of a pin: x, y, z, and 1 if it goes up with the pin
    layout(location = 1) in vec3 facing;   // which way that corner faces, for the light
    layout(location = 2) in vec4 pin;      // this pin: height, gold, shade, glow
    layout(location = 3) in float tone;    // 1 for a line to check, -1 for a line that matches
    uniform int columns;
    uniform vec2 middle;
    uniform vec3 eye, right, up, ahead;    // the camera
    uniform vec2 zoom, shift;
    out vec3 normal, place;
    out vec4 state;
    out float mood, foot;
    void main() {
      vec2 cell = vec2(gl_InstanceID % columns, gl_InstanceID / columns) - middle;
      place = vec3(cell.x + point.x, point.y + point.w * pin.x, cell.y + point.z);
      vec3 from = place - eye;
      float deep = dot(from, ahead);
      gl_Position = vec4(
        dot(from, right) * zoom.x + shift.x * deep,
        dot(from, up) * zoom.y + shift.y * deep,
        deep * ${((FAR + NEAR) / (FAR - NEAR)).toFixed(6)} - ${((2 * FAR * NEAR) / (FAR - NEAR)).toFixed(6)},
        deep);
      normal = facing;
      state = pin;
      mood = tone;
      foot = point.w;
    }`;

  const COLOUR = `#version 300 es
    precision highp float;
    in vec3 normal, place;
    in vec4 state;
    in float mood, foot;
    uniform vec3 eye;
    uniform vec2 half_;   // how far the floor goes from the middle
    uniform float dim;
    out vec4 result;
    const vec3 LAMP = normalize(vec3(-0.50, 0.80, -0.30));   // cool light from the left
    const vec3 DUSK = normalize(vec3(0.78, 0.34, -0.52));    // the last of the sun, from behind on the right
    void main() {
      vec3 n = normalize(normal), toEye = normalize(eye - place);
      float gold = state.y, shade = state.z, glow = state.w;
      float check = max(mood, 0.0), good = max(-mood, 0.0);
      vec2 spot = place.xz / half_;
      float top = smoothstep(0.30, 0.90, n.y);

      // The floor: dark pins, night blue on one side and lamplight on the other, as in the study
      float cool = max(dot(n, LAMP), 0.0) * shade, warm = max(dot(n, DUSK), 0.0);
      float left = exp(-dot(spot - vec2(-0.45, -0.25), spot - vec2(-0.45, -0.25)) * 3.5);
      float right = exp(-dot(spot - vec2(0.55, -0.35), spot - vec2(0.55, -0.35)) * 4.0);
      vec3 floor_ = vec3(0.010, 0.030, 0.045) * (0.25 + 1.5 * cool);
      floor_ += vec3(0.020, 0.120, 0.165) * cool * left * 1.25;
      floor_ += vec3(0.360, 0.120, 0.035) * (warm + 0.25 * cool) * clamp(1.75 - shade, 0.25, 1.6) * right * 0.85;
      floor_ *= mix(0.12, 1.0, foot);
      floor_ += mix(vec3(1.0, 0.30, 0.035), vec3(0.05, 0.75, 0.40), good) * glow * glow * 1.9 * (0.25 + 0.75 * top) * mix(0.4, 1.0, shade);
      floor_ += vec3(0.55, 0.78, 0.90) * pow(max(dot(n, normalize(LAMP + toEye)), 0.0), 70.0) * shade * (0.18 + 0.75 * left);
      floor_ += vec3(1.0, 0.42, 0.18) * pow(max(dot(n, normalize(DUSK + toEye)), 0.0), 24.0) * (0.05 + 0.60 * right);

      // The letters: bright on top, dark orange down the sides, so they stay easy to read
      vec3 sides = mix(vec3(0.085, 0.006, 0.012), vec3(0.78, 0.13, 0.008), foot);
      sides = mix(sides, mix(vec3(0.09, 0.0, 0.02), vec3(0.62, 0.02, 0.03), foot), check);
      sides = mix(sides, mix(vec3(0.0, 0.03, 0.04), vec3(0.01, 0.30, 0.20), foot), good);
      vec3 face = mix(mix(vec3(1.0, 0.560, 0.130), vec3(1.0, 0.105, 0.045), check), vec3(0.16, 0.95, 0.52), good);
      vec3 letter = mix(sides * (0.45 + 0.9 * cool + 0.9 * warm), face * (0.72 + 0.55 * cool), top);
      letter += vec3(1.0, 0.86, 0.60) * pow(max(dot(n, normalize(LAMP + toEye)), 0.0), 40.0) * 0.55;

      vec3 seen = mix(floor_, letter, gold) * dim;
      seen = pow(1.0 - exp(-seen * 1.7), vec3(1.0 / 2.2));
      float edge = 1.0 - smoothstep(0.52, 0.97, length(spot));   // the floor fades into the night
      result = vec4(seen * edge, edge);
    }`;

  function compile(type, code) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, code);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) console.warn(gl.getShaderInfoLog(shader));
    return shader;
  }

  const program = gl.createProgram();
  gl.attachShader(program, compile(gl.VERTEX_SHADER, PLACE));
  gl.attachShader(program, compile(gl.FRAGMENT_SHADER, COLOUR));
  gl.linkProgram(program);
  gl.useProgram(program);
  const places = {};
  const uniform = (name) => (places[name] ??= gl.getUniformLocation(program, name));

  // ---------------------------------------------------------------- the shape of one pin

  // From the foot to the top: [distance from the middle, height, goes up with the pin?, faces outwards, faces up]
  const OUTLINE = [
    [0.44, 0, 0, 1, 0], [0.44, 0, 1, 1, 0.12], [0.36, 0.14, 1, 0.62, 0.78], [0, 0.24, 1, 0, 1],
  ];
  const SLICES = 8;

  const corners = OUTLINE.flatMap(([out, high, moves, faceOut, faceUp]) =>
    Array.from({ length: SLICES }, (_, slice) => {
      const [x, z] = [Math.cos((slice / SLICES) * 2 * Math.PI), Math.sin((slice / SLICES) * 2 * Math.PI)];
      return [x * out, high, z * out, moves, x * faceOut, faceUp, z * faceOut];
    }).flat());
  const triangles = [];
  for (let ring = 0; ring < OUTLINE.length - 1; ring += 1) {
    for (let slice = 0; slice < SLICES; slice += 1) {
      const next = (slice + 1) % SLICES;
      const [a, b, c, d] = [ring * SLICES + slice, ring * SLICES + next, (ring + 1) * SLICES + slice, (ring + 1) * SLICES + next];
      triangles.push(a, c, b);
      if (ring < OUTLINE.length - 2) triangles.push(b, c, d);
    }
  }

  function attribute(place, count, all, start, eachPin) {
    gl.enableVertexAttribArray(place);
    gl.vertexAttribPointer(place, count, gl.FLOAT, false, all * 4, start * 4);
    if (eachPin) gl.vertexAttribDivisor(place, 1);
  }
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(corners), gl.STATIC_DRAW);
  attribute(0, 4, 7, 0);
  attribute(1, 3, 7, 4);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(triangles), gl.STATIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); // stays bound: this is the one that changes
  attribute(2, 4, 5, 0, true);
  attribute(3, 1, 5, 4, true);
  gl.enable(gl.DEPTH_TEST);
  gl.enable(gl.CULL_FACE);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); // far pins come first, so the faded edge mixes correctly

  // ---------------------------------------------------------------- the floor

  let sharpness = Math.min(devicePixelRatio, 1.5);
  let columns = 0;
  let rows = 0;
  let narrow = false;
  let rings = {}; // for each speaker: how loud the last steps were, and how long the sound takes to each pin
  let hill, ground, lift, speed, goal, side, tone, mood, wave, before, glow, spare, pins; // one number for each pin
  let swell; // one number for each column
  let words = []; // the equations standing on the floor: [{ left, right, sign, tone }]
  let front = Infinity; // new letters appear from left to right, up to this column
  let loud = { left: 1, centre: 1, right: 1 }; // the side being said stands taller
  let loudGoal = loud;

  function arrange() {
    if (!canvas.clientWidth) return; // hidden, in high contrast
    canvas.width = canvas.clientWidth * sharpness;
    canvas.height = canvas.clientHeight * sharpness;
    gl.viewport(0, 0, canvas.width, canvas.height);
    shine.canvas.width = canvas.clientWidth / 8;
    shine.canvas.height = canvas.clientHeight / 8;
    narrow = canvas.clientWidth < canvas.clientHeight;
    const size = narrow ? GRID_NARROW : GRID;
    if (size[0] !== columns) {
      [columns, rows] = size;
      const count = columns * rows;
      [ground, lift, speed, goal, tone, mood, wave, before, glow, spare] = Array.from({ length: 10 }, () => new Float32Array(count));
      side = new Uint8Array(count);
      swell = new Float32Array(columns);
      pins = new Float32Array(count * 5);
      hill = Float32Array.from({ length: count }, (_, index) => hillAt(index % columns, Math.floor(index / columns)));
      rings = Object.fromEntries(Object.entries(SPEAKERS).map(([name, [x, z]]) => [name, {
        loud: 0,
        usual: 0,
        past: new Float32Array(VOICE.late + 2),
        late: Float32Array.from({ length: count }, (_, index) =>
          Math.min(VOICE.late, Math.hypot(index % columns - x * columns, Math.floor(index / columns) - z * rows) / VOICE.speed)),
      }]));
      gl.uniform1i(uniform("columns"), columns);
      gl.uniform2f(uniform("middle"), (columns - 1) / 2, (rows - 1) / 2);
      gl.uniform2f(uniform("half_"), columns / 2, rows / 2);
    }
    stamp();
  }

  // The floor is a valley: flat in the middle, where the letters stand, with hills behind and at the sides.
  function hillAt(column, row) {
    const x = (column / (columns - 1)) * 2 - 1; // -1 left, 1 right
    const z = (row / (rows - 1)) * 2 - 1; // -1 far, 1 near
    const away = Math.hypot(x * 0.95, z < 0 ? z * 1.05 : z * 0.5);
    const climb = Math.min(1, Math.max(0, (away - 0.36) / 0.5));
    return HILLS * climb * climb * (3 - 2 * climb) * (0.55 + 0.45 * Math.sin(x * 6.5 + 0.8) * Math.cos(z * 5 + x * 2.5));
  }

  // Draws the equations on a tiny picture with one dot for each pin. Where there is ink, pins will rise.
  const paper = document.createElement("canvas").getContext("2d", { willReadFrequently: true });

  const LETTERS = { wide: 112, tall: 40, biggest: 25 }; // the most room the equations may take, in pins
  const LETTERS_NARROW = { wide: 74, tall: 64, biggest: 26 };
  const SMALLEST = 10; // smaller letters have too few pins to read. The list of lines still shows the equation
  const room = () => (narrow ? LETTERS_NARROW : LETTERS);

  function wide(text, size = 1) {
    paper.font = FONT;
    return (paper.measureText(text).width / 100) * size;
  }

  function stamp() {
    goal.fill(0);
    if (words.length) {
      const oneLine = plan(false);
      const twoLines = words.length === 1 && plan(true);
      const best = twoLines.size > oneLine.size * (narrow ? 1.2 : 1.5) ? twoLines : oneLine;
      if (best.size > SMALLEST) write(best);
    }
    wake();
  }

  // How big can the letters be? "stacked" puts "= 15" under "2x + 5" and to the right.
  function plan(stacked) {
    const lines = stacked ? 2 : words.length;
    const before = Math.max(...words.map(({ left }) => wide(left)));
    const after = Math.max(...words.map(({ right }) => wide(right)));
    const total = stacked ? Math.max(before, wide("= ") + after) : before + wide(" = ") + after;
    const high = lines * 1.05 - 0.25;
    const { fill, turn, tilt, high: space = Infinity } = { ...VIEWS[view], ...(narrow && VIEWS_NARROW[view]), ...adjust };
    const free = (space * room().wide) / (canvas.clientWidth * fill) - 5; // in pins, without the glow around the letters
    // A turned line climbs. And the camera looks down at an angle, so the floor looks shorter than it is.
    const looks = (high + total * Math.abs(Math.sin(turn))) * Math.sin(tilt);
    const size = Math.min(room().wide / total, room().tall / high, free / looks, room().biggest);
    return { stacked, lines, before, after, total, size };
  }

  function write({ stacked, lines, before, after, total, size }) {
    const start = (columns - total * size) / 2;
    const equals = start + (stacked ? total - wide("= ") - after : before) * size;
    words.forEach(({ left, right, sign: middle, tone: mark }, index) => {
      const row = rows / 2 + TALL / 2 + (index - (lines - 1) / 2) * size * 1.05; // they stand up, so they look higher
      const under = stacked ? size * 1.05 : 0;
      const sign = stacked ? `${middle} ` : ` ${middle} `;
      print(left, stacked ? start : equals - wide(left, size), row, size, 1, mark);
      print(sign, equals, row + under, size, 2, mark);
      print(right, equals + wide(sign, size), row + under, size, 3, mark);
    });
  }

  function print(text, x, y, size, part, mark) {
    paper.canvas.width = columns; // this also wipes the picture
    paper.canvas.height = rows;
    paper.font = `${size < 18 ? 600 : 800} ${size}px "Anek Tamil", system-ui, sans-serif`; // thin strokes stay apart
    const { actualBoundingBoxAscent: above, actualBoundingBoxDescent: below } = paper.measureText("0");
    paper.fillText(text, x, y + (above - below) / 2); // the middle of a digit, not the middle of the font
    const ink = paper.getImageData(0, 0, columns, rows).data;
    for (let index = 0; index < goal.length; index += 1) {
      const amount = ink[index * 4 + 3] / 255;
      if (amount < 0.42) continue;
      goal[index] = 1;
      side[index] = part;
      tone[index] = { check: 1, good: -1 }[mark] ?? 0;
    }
  }

  // ---------------------------------------------------------------- the camera

  // Where to look from. turn and tilt are angles, fill is how much of the screen the letters cover,
  // x and y move the middle of the picture (-1 to 1).
  const VIEWS = {
    hero: { turn: 0, tilt: 0.98, fill: 0.80, x: 0, y: -0.24, dim: 1 },
    lines: { turn: 0.38, tilt: 0.90, fill: 0.54, x: 0.37, y: 0.02, dim: 1 },
    ears: { turn: 0, tilt: 0.80, fill: 0.88, x: 0, y: -0.10, dim: 1 },
    check: { turn: -0.38, tilt: 0.90, fill: 0.51, x: -0.40, y: 0.02, dim: 1 },
    start: { turn: 0, tilt: 0.72, fill: 0.6, x: 0, y: 0.6, dim: 1 },
    notebook: { turn: 0.10, tilt: 0.92, fill: 0.56, x: -0.36, y: 0.12, dim: 1 },
  };
  const VIEWS_NARROW = {
    hero: { fill: 0.86, tilt: 0.86, y: -0.28 },
    lines: { fill: 0.86, tilt: 0.86, x: 0, y: -0.32, turn: 0.2 },
    ears: { fill: 0.86, tilt: 0.8, y: -0.3 },
    check: { fill: 0.86, tilt: 0.86, x: 0, y: -0.32, turn: -0.2 },
    start: { fill: 0.86, tilt: 0.72 },
    notebook: { fill: 0.84, tilt: 1.0, x: 0, y: 0.5, turn: 0 },
  };
  const camera = { ...VIEWS.hero, tilt: 0.3, fill: 0.55 }; // it starts low and far, then flies in
  let view = "hero";
  let adjust = {}; // small changes to the view, to fit the space on this screen
  const pointer = { x: 0, y: 0, moved: -Infinity, pin: [0, 0] };
  const lean = { x: 0, y: 0 };

  // One small step towards the wanted view. Returns true while the camera still moves.
  function fly() {
    const wanted = { ...VIEWS[view], ...(narrow && VIEWS_NARROW[view]), ...adjust };
    let moving = false;
    for (const name of Object.keys(camera)) {
      const change = (wanted[name] - camera[name]) * (still() ? 1 : 0.045);
      camera[name] += change;
      if (Math.abs(change) > 0.0004) moving = true;
    }
    if (still()) return false;
    lean.x += (pointer.x - lean.x) * 0.05;
    lean.y += (pointer.y - lean.y) * 0.05;
    return moving;
  }

  function aim() {
    const shape = canvas.width / canvas.height;
    const zoom = [ZOOM / shape, ZOOM];
    const away = (room().wide / 2) * zoom[0] / camera.fill;
    const turn = camera.turn + lean.x * 0.09;
    const tilt = camera.tilt - lean.y * 0.05;
    const [ct, st, cu, su] = [Math.cos(turn), Math.sin(turn), Math.cos(tilt), Math.sin(tilt)];
    const ahead = [-st * cu, -su, -ct * cu];
    const eye = ahead.map((value) => -value * away);
    gl.uniform3fv(uniform("eye"), eye);
    gl.uniform3f(uniform("right"), ct, 0, -st);
    gl.uniform3f(uniform("up"), -st * su, cu, -ct * su);
    gl.uniform3fv(uniform("ahead"), ahead);
    gl.uniform2fv(uniform("zoom"), zoom);
    gl.uniform2f(uniform("shift"), camera.x, camera.y);
    gl.uniform1f(uniform("dim"), camera.dim);
    aim.now = { eye, ahead, right: [ct, 0, -st], up: [-st * su, cu, -ct * su], zoom };
  }

  // Which pin is under this point of the screen? Follow the line of sight down to the floor.
  function pinAt(clientX, clientY) {
    const { eye, ahead, right, up, zoom } = aim.now;
    const x = ((clientX / canvas.clientWidth) * 2 - 1 - camera.x) / zoom[0];
    const y = (1 - (clientY / canvas.clientHeight) * 2 - camera.y) / zoom[1];
    const sight = ahead.map((value, axis) => value + right[axis] * x + up[axis] * y);
    if (sight[1] > -0.05) return undefined;
    const steps = -eye[1] / sight[1];
    return [Math.round(eye[0] + sight[0] * steps + columns / 2), Math.round(eye[2] + sight[2] * steps + rows / 2)];
  }

  // ---------------------------------------------------------------- moving

  function push(column, row, reach, amount) {
    for (let z = Math.max(1, row - reach); z <= Math.min(rows - 2, row + reach); z += 1) {
      for (let x = Math.max(1, column - reach); x <= Math.min(columns - 2, column + reach); x += 1) {
        const near = 1 - Math.hypot(x - column, z - row) / (reach + 1);
        if (near > 0) wave[z * columns + x] += amount * near;
      }
    }
  }

  // Waves on a floor work like waves on water: each pin follows the four pins around it.
  function spread() {
    for (let z = 1; z < rows - 1; z += 1) {
      for (let index = z * columns + 1; index < (z + 1) * columns - 1; index += 1) {
        const around = wave[index - 1] + wave[index + 1] + wave[index - columns] + wave[index + columns];
        before[index] = (around / 2 - before[index]) * 0.984;
      }
    }
    [wave, before] = [before, wave];
  }

  // Every pin repeats what the speaker said a moment ago, so each sound leaves as a ring of raised, lit pins.
  function hear(level, from) {
    for (const [name, ring] of Object.entries(rings)) {
      const { past, late } = ring;
      ring.loud += ((name === from ? level : 0) - ring.loud) * 0.3; // softened, so nothing flashes
      ring.usual += (ring.loud - ring.usual) * 0.05;
      const louder = ring.loud - ring.usual * 0.7; // only what stands out from the last moment, so rings stay apart
      past.copyWithin(1, 0);
      past[0] = louder < 0.01 ? 0 : louder;
      if (past.every((sound) => sound === 0)) continue;
      for (let index = 0; index < late.length; index += 1) {
        const steps = Math.floor(late[index]);
        const sound = past[steps] + (past[steps + 1] - past[steps]) * (late[index] - steps);
        const heard = sound * (1 - late[index] / VOICE.late);
        ground[index] += heard * VOICE.high;
        glow[index] += heard * VOICE.bright;
      }
    }
  }

  const hand = { column: 0, row: 0, strength: 0 };

  function touch(now) {
    const touching = now - pointer.moved < 1200;
    if (hand.strength < 0.02) [hand.column, hand.row] = pointer.pin;
    hand.strength += ((touching ? 1 : 0) - hand.strength) * 0.07;
    if (hand.strength < 0.02) return;
    hand.column += (pointer.pin[0] - hand.column) * 0.2;
    hand.row += (pointer.pin[1] - hand.row) * 0.2;
    const { reach, high } = HAND;
    for (let z = Math.max(0, Math.ceil(hand.row - reach)); z < Math.min(rows, hand.row + reach); z += 1) {
      for (let x = Math.max(0, Math.ceil(hand.column - reach)); x < Math.min(columns, hand.column + reach); x += 1) {
        const near = Math.max(0, 1 - ((x - hand.column) ** 2 + (z - hand.row) ** 2) / reach ** 2) ** 2 * hand.strength;
        ground[z * columns + x] += near * high;
        glow[z * columns + x] += near * 0.5;
      }
    }
  }

  // A soft copy of the letters: the light they throw on the pins around them.
  function blur() {
    for (const [from, to, step] of [[lift, spare, 1], [spare, glow, columns]]) {
      for (let index = step * 4; index < from.length - step * 4; index += 1) {
        to[index] = (from[index - step * 4] + from[index - step * 3] + from[index - step * 2] + from[index - step]
          + from[index] + from[index + step] + from[index + step * 2] + from[index + step * 3] + from[index + step * 4]) / 9;
      }
    }
  }

  let listenTo = () => ({ level: 0, from: "centre" });
  let restless = 1; // the gentle swell when nothing else happens. It dies down by itself
  let lastWake = 0;

  function move(now) {
    const { level, from, busy } = listenTo(now);
    const jump = still();
    if (busy) lastWake = now;
    if (jump) front = Infinity;
    else for (let step = 0; step < 3; step += 1) spread();
    const awake = now - lastWake < AWAKE && !jump;
    restless += ((awake ? 1 : 0) - restless) * 0.03;
    front += 3.2;

    const taller = [0, "left", "centre", "right"].map((name) => {
      if (!name) return 1;
      loud[name] += (loudGoal[name] - loud[name]) * (jump ? 1 : 0.16);
      return loud[name];
    });
    for (let index = 0; index < lift.length; index += 1) {
      const target = index % columns < front ? goal[index] * taller[side[index]] : lift[index];
      speed[index] = jump ? target - lift[index] : speed[index] * 0.74 + (target - lift[index]) * 0.11;
      lift[index] += speed[index];
    }
    blur();

    for (let x = 0; x < columns; x += 1) swell[x] = Math.sin(x * 0.11 + now * 0.0011) * 0.34 * restless; // once, not for every pin
    for (let index = 0, z = 0; z < rows; z += 1) {
      const across = Math.cos(z * 0.13 - now * 0.0008);
      for (let x = 0; x < columns; x += 1, index += 1) {
        ground[index] = REST + hill[index] + wave[index] + swell[x] * across + 0.3 * restless;
      }
    }
    if (!jump) {
      hear(level, from);
      touch(now);
    }
    for (let index = 0; index < lift.length; index += 1) pins[index * 5] = Math.max(0, ground[index]) + lift[index] * TALL;
    for (let index = 0; index < lift.length; index += 1) {
      const up = pins[index * 5];
      // Ground that leans towards the lamp is brighter, so hills and waves shine.
      const lean = (ground[index + 1] - ground[index - 1]) * 0.5 + (ground[index + columns] - ground[index - columns]) * 0.3;
      let shade = Math.min(1.9, Math.max(0.12, 0.72 + (lean || 0) * SHINE));
      // Shadows: does a taller pin stand between this one and the lamp?
      for (let step = 1; step <= 4; step += 1) {
        const other = index - step * (columns + 1);
        if (other < 0) break;
        const over = pins[other * 5] - up - step * 0.9;
        if (over > 0) shade *= 1 - Math.min(0.8, over * 0.5);
      }
      pins[index * 5 + 1] = Math.min(1, Math.max(0, lift[index] * 5 - 0.25));
      pins[index * 5 + 2] = shade;
      pins[index * 5 + 3] = glow[index];
      mood[index] += (tone[index] - mood[index]) * (jump ? 1 : 0.09); // gold turns to red or green
      pins[index * 5 + 4] = mood[index];
    }
    return awake || (restless > 0.01 && !jump);
  }

  const STEP = 1000 / 60; // the floor moves 60 times a second, on every screen
  let running = false;
  let clock = 0;
  let pace = STEP; // how long one picture takes, on average

  function frame(now) {
    if (!columns || !canvas.clientWidth) { // not measured yet, or hidden in high contrast
      running = false;
      return;
    }
    const steps = Math.min(3, Math.floor((now - clock) / STEP));
    if (steps) {
      pace += (Math.min(now - clock, 80) - pace) * 0.04; // so one long wait, while the page loads, does not count for much
      if (pace > SMOOTH) easeOff();
      clock = steps === 3 ? now : clock + steps * STEP;
      let moving = false;
      for (let step = 0; step < steps; step += 1) moving = [move(now), fly()].includes(true);
      draw();
      running = moving;
    }
    if (running) requestAnimationFrame(frame);
  }

  // On a slow phone, first draw a smaller picture. If that is not enough, stop the movement.
  function easeOff() {
    pace = STEP;
    if (sharpness <= 0.75) slow = true;
    else sharpness = Math.max(0.75, sharpness * 0.7);
    arrange();
  }

  function draw() {
    aim();
    gl.bufferData(gl.ARRAY_BUFFER, pins, gl.DYNAMIC_DRAW);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.drawElementsInstanced(gl.TRIANGLES, triangles.length, gl.UNSIGNED_SHORT, 0, columns * rows);
    shine.clearRect(0, 0, shine.canvas.width, shine.canvas.height);
    shine.drawImage(canvas, 0, 0, shine.canvas.width, shine.canvas.height);
  }

  function wake() {
    lastWake = performance.now();
    if (running) return;
    running = true;
    requestAnimationFrame(frame);
  }

  function feel(event) {
    if (!aim.now || still()) return;
    if (event.pointerType === "mouse") {
      pointer.x = (event.clientX / innerWidth) * 2 - 1;
      pointer.y = (event.clientY / innerHeight) * 2 - 1;
    }
    const pin = pinAt(event.clientX, event.clientY);
    if (!pin) return;
    pointer.pin = pin;
    pointer.moved = performance.now();
    if (event.type === "pointerdown") push(...pin, 5, 3.4); // a tap sends a ring through the floor
    wake();
  }
  addEventListener("pointermove", feel);
  addEventListener("pointerdown", feel);

  new ResizeObserver(arrange).observe(canvas);
  document.fonts.load(FONT, "2x+5=").then(() => { if (columns) stamp(); });

  return {
    // Raise these equations from the floor: [{ left: "2x+5", right: "15", tone: "check" }]
    show(equations) {
      const pretty = (text) => text.replace(/\*/g, "×").replace(/([+\-×])/g, " $1 ").replace(/-/g, "−").replace(/^ − /, "−").replace(/\( − /g, "(−");
      const next = equations.map(({ left, right, sign, tone: mark }) => ({ left: pretty(flatMaths(left)), right: pretty(flatMaths(right)), sign: drawSign(sign), tone: mark }));
      const same = words.length === next.length && words.every((word, index) => ["left", "right", "sign"].every((part) => word[part] === next[index][part]));
      words = next;
      if (!same) front = columns * 0.1; // new letters come in from the left. A new colour comes in everywhere
      if (columns) stamp();
    },
    say(name) {
      loudGoal = { left: 0.45, centre: 0.45, right: 0.45, ...(name ? { [name]: 1.25 } : { left: 1, centre: 1, right: 1 }) };
      wake();
    },
    // Which view of the floor. high: how much free space there is for the equation, in pixels
    look(name, changes = {}) {
      const sameSpace = view === name && adjust.high === changes.high && adjust.fill === changes.fill;
      view = name;
      adjust = changes;
      if (columns && !sameSpace) stamp();
      wake();
    },
    listen(source) {
      listenTo = source;
      wake();
    },
    splash(strength = 4) {
      if (!still()) push(Math.round(columns / 2), Math.round(rows * 0.7), 5, strength);
      wake();
    },
  };
})();
