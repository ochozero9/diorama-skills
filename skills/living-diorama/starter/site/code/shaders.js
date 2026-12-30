export const FULL = `
out vec2 uv;
void main() {
  vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
  uv = p;
  gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}`;

const NOISE = `
float hash(vec2 p) {
  uvec2 q = uvec2(ivec2(floor(p)) + 32768);
  uint n = q.x * 73856093u + q.y * 19349663u + 83492791u;
  n ^= n << 13;
  n ^= n >> 17;
  n ^= n << 5;
  n = n * 40503u + (n >> 7);
  return float(n & 65535u) / 65535.0;
}
float soft(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float cloud(vec2 p) {
  return soft(p) * 0.5 + soft(p * 2.1 + 7.3) * 0.3 + soft(p * 4.3 + 1.7) * 0.2;
}`;

const SHADOW = `
uniform vec4 under[8];
uniform vec2 height[8];
uniform vec4 castFrom;
uniform int unders;
uniform float bodyOn, wide;
vec2 shades(vec3 world) {
  vec2 found = vec2(0.0);
  vec3 toward = normalize(castFrom.xyz - world * castFrom.w);
  for (int i = 0; i < unders; i++) {
    vec3 a = vec3(under[i].xy, height[i].x + height[i].y * 0.5), body = vec3(under[i].zw - under[i].xy, 0.0), from = world - a;
    float t = clamp(dot(from, body) / max(dot(body, body), 1e-4), 0.0, 1.0);
    float beside = length(from.xy - body.xy * t);
    float low = 1.0 - smoothstep(0.1, 0.6, abs(world.z - height[i].x));
    found.x = max(found.x, low * (1.0 - smoothstep(wide * 0.6, wide * 1.8, beside)));
    float along = dot(toward, body), lean = dot(toward, from);
    float s = clamp((dot(from, body) - along * lean) / max(dot(body, body) - along * along, 1e-3), 0.0, 1.0);
    float away = s * along - lean;
    float near = length(from + toward * away - body * s);
    float radius = max(wide, height[i].y * 0.42);
    float blur = 0.08 + away * 0.06;
    found.y = max(found.y, step(0.05, away) * (1.0 - smoothstep(radius - blur, radius + blur, near)));
  }
  return found * bodyOn;
}`;

export const compose = (names, cast) => `
in vec2 uv;
uniform vec4 crop;
uniform vec2 sway;
uniform float nearest, home, gammaOut, aspect, tanX;
uniform sampler2D depth, depth2, paint;
uniform mediump sampler2DArray behind;
uniform mat3 basis;
uniform vec3 eye, lampAt, lampDir, lampColor, glowAt, glowColor;
uniform float lampOn;
${SHADOW}
${names.map((n) => `uniform sampler2D p_${n};\nuniform vec3 k_${n};`).join("\n")}
out vec4 color;
float disparity(sampler2D map, vec2 p) {
  ivec2 size = textureSize(map, 0);
  vec3 c = texelFetch(map, clamp(ivec2(p * vec2(size)), ivec2(0), size - 1), 0).rgb;
  return (floor(c.r * 255.0 + 0.5) * 4.0 + floor(c.g * 3.0 + 0.5)) / 1023.0;
}
vec2 above(vec2 q, float s) {
  vec2 p = q - sway * (s - home);
  return vec2(disparity(depth, p), disparity(depth2, p)) - s;
}
vec3 settle(vec2 q, float near, float far, int layer) {
  for (int i = 0; i < 6; i++) {
    float mid = (near + far) * 0.5;
    if (above(q, mid)[layer] >= 0.0) far = mid;
    else near = mid;
  }
  return vec3(far, above(q, far)[layer], near);
}
vec4 placed(vec2 q, vec2 hit, float layer) { return vec4(hit.x + hit.y, layer, q - sway * (hit.x - home)); }
vec4 edge(vec2 q, float s) {
  vec2 p = q - sway * (s - home);
  return vec4(disparity(depth, p), 0.0, p);
}
bool empty(vec2 q, float d) {
  float up = (basis * vec3((q.x * 2.0 - 1.0) * tanX, (1.0 - q.y * 2.0) * tanX / aspect, -1.0)).z;
  return d < 0.004 && up < 0.0;
}
bool skipped(float front, float back) { return 1.0 / max(back, 1e-4) - 1.0 / max(front, 1e-4) < 1.8 * nearest; }
vec2 farther(vec2 q, vec2 old, vec2 now) {
  return old.x < 0.0 || edge(q, now.x).x <= edge(q, old.x).x ? now : old;
}
bool unknown(vec2 q, vec3 hit, vec2 beside) {
  return beside.x >= 0.0 && (empty(q, hit.x + hit.y) || skipped(beside.y, edge(q, beside.x).x));
}
vec4 missed(vec2 q, float s) {
  return s < 0.0 ? placed(q, vec2(disparity(depth, q + sway * home), 0.0), 0.0) : edge(q, s);
}
vec4 surface(vec2 q) {
  float reach = length(sway);
  if (reach < 1e-5) return vec4(disparity(depth, q), 0.0, q);
  float steps = clamp(ceil(reach * 420.0), 6.0, 56.0);
  float s = 1.0, clear = 3.0 / (reach * float(textureSize(depth, 0).x));
  vec2 was = vec2(-1.0), beside = vec2(-1.0, 0.0);
  for (float i = 1.0; i <= steps; i++) {
    float next = 1.0 - i / steps;
    vec2 now = above(q, next);
    for (int layer = 0; layer < 2; layer++) {
      if (was[layer] >= 0.0 || now[layer] < 0.0) continue;
      vec3 hit = settle(q, s, next, layer);
      if (layer == 1 && unknown(q, hit, beside)) return edge(q, beside.x);
      if (hit.y < 0.006) return placed(q, hit.xy, float(layer));
      if (layer == 0) beside = farther(q, beside, vec2(hit.z + clear, hit.x + hit.y));
    }
    was = now;
    s = next;
  }
  return missed(q, beside.x);
}
vec3 plain(vec3 c) { return pow(c, vec3(gammaOut)); }
void main() {
  vec2 q = crop.xy + vec2(uv.x, 1.0 - uv.y) * crop.zw;
  vec4 found = surface(q);
  float d = found.x;
  vec2 p = found.zw;
  vec3 sum = vec3(0.0), stuff;
  vec3 ${names.map((n) => `v_${n}`).join(", ")};
  if (found.y > 0.5) {
    vec2 cells = vec2(textureSize(behind, 0).xy);
    p = (floor(p * cells) + 0.5) / cells;
    ${names.map((n, i) => `v_${n} = textureLod(behind, vec3(p, ${i}.0), 0.0).rgb;`).join("\n    ")}
    stuff = textureLod(behind, vec3(p, ${names.length}.0), 0.0).rgb;
  } else {
    ${names.map((n) => `v_${n} = textureLod(p_${n}, p, 0.0).rgb;`).join("\n    ")}
    stuff = textureLod(paint, p, 0.0).rgb;
  }
  ${names.map((n) => `v_${n} = plain(v_${n});\n  sum += v_${n} * k_${n};`).join("\n  ")}
  if (d > 0.0 && bodyOn > 0.0) {
    vec2 ndc = vec2(p.x * 2.0 - 1.0, 1.0 - p.y * 2.0);
    vec3 world = eye + basis * vec3(ndc.x * tanX, ndc.y * tanX / aspect, -1.0) / (d * nearest);
    vec2 shade = shades(world);
    sum -= ${cast ? `v_${cast} * k_${cast} * shade.y * 0.92` : "vec3(0.0)"};
    sum *= 1.0 - 0.7 * shade.x;
    vec3 body = stuff * stuff * lampOn * (1.0 - 0.7 * shade.x);
    vec3 away = world - lampAt;
    float r2 = dot(away, away);
    float cone = dot(lampDir, lampDir) > 0.0 ? smoothstep(0.2, 0.95, dot(away / sqrt(r2 + 1e-4), lampDir)) : 0.12;
    vec3 side = world - glowAt;
    sum += body * (lampColor * (cone * 9.0 + 0.7) / (1.0 + r2 * 0.6) + glowColor / (1.0 + dot(side, side) * 0.8));
  }
  color = vec4(sum, d);
  gl_FragDepth = 1.0 - d;
}`;

export const MOVER = `
layout(location = 0) in vec4 position;
layout(location = 1) in vec4 normal;
layout(location = 2) in vec4 paint;
uniform mat3 basis;
uniform vec3 eye, at;
uniform vec4 crop;
uniform vec2 sway;
uniform float scale, turn, spin, aspect, tanX, nearest, home, swing;
out vec3 world, facing, albedo;
out vec3 trait;
out float disp;
vec3 rotate(vec3 v) {
  float c = cos(spin), s = sin(spin);
  v = vec3(v.x * c - v.z * s, v.y, v.x * s + v.z * c);
  c = cos(swing); s = sin(swing);
  v = vec3(v.x, v.y * c - v.z * s, v.y * s + v.z * c);
  c = cos(turn); s = sin(turn);
  return vec3(v.x * c - v.y * s, v.x * s + v.y * c, v.z);
}
void main() {
  world = at + rotate(position.xyz * scale);
  facing = rotate(normal.xyz);
  albedo = paint.rgb * paint.rgb;
  trait = vec3(position.w, paint.a, normal.w);
  vec3 v = transpose(basis) * (world - eye);
  float z = -v.z;
  disp = 1.0 / (z * nearest);
  vec2 q = vec2(v.x / (z * tanX) * 0.5 + 0.5, 0.5 - v.y / (z * tanX) * aspect * 0.5) + sway * (disp - home);
  vec2 clip = (q - crop.xy) / crop.zw * 2.0 - 1.0;
  gl_Position = vec4(clip.x * z, -clip.y * z, (1.0 - 2.0 * disp) * z, z);
}`;

export const MOVER_COLOR = `
in vec3 world, facing, albedo, trait;
in float disp;
uniform vec3 eye;
uniform vec4 bulbs[24];
uniform vec3 tints[24];
uniform vec4 lamps[4];
uniform vec3 shine[4];
uniform vec3 above, beside, glowColor, glowAt;
uniform float lampOn;
out vec4 color;
void main() {
  vec3 n = normalize(facing);
  vec3 look = normalize(eye - world);
  float sharp = mix(12.0, 70.0, trait.z);
  vec3 light = mix(beside, above, 0.5 + 0.5 * n.z), gleam = mix(beside, above, 0.5) * pow(1.0 - max(dot(n, look), 0.0), 3.0) * 0.8;
  for (int i = 0; i < 4; i++) {
    vec3 toward = lamps[i].xyz - world * lamps[i].w;
    float r2 = dot(toward, toward);
    toward /= sqrt(r2 + 1e-4);
    vec3 power = shine[i] / mix(1.0, r2 + 1e-4, lamps[i].w);
    light += power * max(dot(n, toward), 0.0);
    gleam += power * pow(max(dot(n, normalize(toward + look)), 0.0), sharp) * 0.8;
  }
  vec3 toGlow = glowAt - world;
  float g2 = dot(toGlow, toGlow);
  light += glowColor * lampOn * max(dot(n, toGlow / sqrt(g2 + 1e-4)), 0.0) * 1.6 / (0.3 + g2 * 2.0);
  for (int i = 0; i < 24; i++) {
    vec3 l = bulbs[i].xyz - world;
    float r2 = dot(l, l) + 0.2;
    if (r2 > 26.0) continue;
    vec3 toward = l / sqrt(r2);
    vec3 tint = tints[i] * bulbs[i].w * 0.16 * (1.0 / r2 - 1.0 / 26.0);
    light += tint * max(dot(n, toward), 0.0);
    gleam += tint * pow(max(dot(n, normalize(toward + look)), 0.0), sharp) * 1.4;
  }
  color = vec4((albedo * light + gleam * trait.z * mix(vec3(0.16), albedo + 0.05, 0.6)) * (0.15 + 0.85 * trait.x) + albedo * trait.y * 4.0, disp);
}`;

export const SHRINK = `
in vec2 uv;
uniform sampler2D scene;
uniform float focus, power, limit, calm;
out vec4 color;
void main() {
  ivec2 last = textureSize(scene, 0) - 1, corner = ivec2(gl_FragCoord.xy) * 2;
  vec3 sum = vec3(0.0);
  float total = 0.0, near = 0.0;
  for (int i = 0; i < 4; i++) {
    vec4 s = texelFetch(scene, min(corner + ivec2(i & 1, i >> 1), last), 0);
    float weight = 1.0 / (1.0 + 0.25 * max(s.r, max(s.g, s.b)));
    sum += min(s.rgb, vec3(12.0)) * weight;
    total += weight;
    near = max(near, s.a);
  }
  float off = near - focus;
  color = vec4(sum / total, clamp(sign(off) * max(abs(off) - calm, 0.0) * power, -limit, limit));
}`;

export const TILE = `
uniform sampler2D small;
out vec4 color;
void main() {
  ivec2 last = textureSize(small, 0) - 1, corner = ivec2(gl_FragCoord.xy) * 8;
  float widest = 0.0, nearest = -1000.0;
  for (int i = 0; i < 64; i++) {
    float disc = texelFetch(small, min(corner + ivec2(i & 7, i >> 3), last), 0).a;
    widest = max(widest, abs(disc));
    nearest = max(nearest, disc);
  }
  color = vec4(widest, nearest, 0.0, 1.0);
}`;

export const REACH = `
uniform sampler2D tiles;
uniform float limit;
out vec4 color;
void main() {
  ivec2 last = textureSize(tiles, 0) - 1, here = ivec2(gl_FragCoord.xy);
  int far = int(ceil(limit / 8.0));
  vec2 found = vec2(0.0, -1000.0);
  for (int y = -far; y <= far; y++) {
    for (int x = -far; x <= far; x++) {
      vec2 disc = texelFetch(tiles, clamp(here + ivec2(x, y), ivec2(0), last), 0).rg;
      if (disc.x + 8.0 >= 8.0 * (length(vec2(x, y)) - 1.0)) found = max(found, disc);
    }
  }
  color = vec4(found, 0.0, 1.0);
}`;

export const BLUR = `
in vec2 uv;
uniform sampler2D small, reach;
layout(location = 0) out vec4 base;
layout(location = 1) out vec4 front;
const int COUNT = 48;
const float TURN = 2.39996323;
float nearer(float a, float b) { return smoothstep(0.5, 2.0, a - b); }
vec4 pick(int i, float radius, out float away) {
  away = radius * sqrt((float(i) + 0.5) / float(COUNT));
  float angle = float(i) * TURN;
  float apart = radius * 0.256;
  return textureLod(small, uv + vec2(cos(angle), sin(angle)) * away / vec2(textureSize(small, 0)), max(0.0, log2(apart)));
}
float covers(float disc, float away, float radius) {
  float edge = max(1.0, radius * 0.12);
  return clamp((disc - away) / edge + 0.5, 0.0, 1.0);
}
vec3 behind(vec4 here, float own) {
  float cell = own * own / float(COUNT);
  float total = cell / max(own * own, 0.5);
  vec3 sum = here.rgb * total;
  for (int i = 0; i < COUNT; i++) {
    float away;
    vec4 s = pick(i, own, away);
    float disc = mix(abs(s.a), own, nearer(here.a, s.a));
    float share = covers(disc, away, own) * cell / max(disc * disc, 0.5) * (1.0 - nearer(s.a, here.a));
    sum += s.rgb * share;
    total += share;
  }
  return sum / total;
}
vec4 before(vec4 here, float radius) {
  float cell = radius * radius / float(COUNT), total = 0.0;
  vec3 sum = vec3(0.0);
  for (int i = 0; i < COUNT; i++) {
    float away;
    vec4 s = pick(i, radius, away);
    float disc = abs(s.a);
    float share = covers(disc, away, radius) * cell / max(disc * disc, 0.5) * nearer(s.a, here.a);
    sum += s.rgb * share;
    total += share;
  }
  return vec4(sum, total) / max(total, 1.0);
}
void main() {
  vec4 here = textureLod(small, uv, 0.0);
  vec2 around = texture(reach, uv).rg;
  float own = abs(here.a);
  base = vec4(own > 0.5 ? behind(here, own) : here.rgb, own);
  front = around.x > 0.5 && around.y > here.a + 0.5 ? before(here, around.x) : vec4(0.0);
}`;

export const FILL = `
in vec2 uv;
uniform sampler2D first, second, reach;
layout(location = 0) out vec4 base;
layout(location = 1) out vec4 front;
void main() {
  vec2 px = 1.0 / vec2(textureSize(first, 0));
  vec4 here = textureLod(first, uv, 0.0);
  float own = here.a, around = texture(reach, uv).r;
  vec4 sum = vec4(here.rgb, 1.0), over = textureLod(second, uv, 0.0);
  for (int i = 0; i < 8; i++) {
    float angle = (float(i) + 0.5) * 0.7853982, away = i % 2 == 0 ? 0.11 : 0.22;
    vec2 to = vec2(cos(angle), sin(angle)) * px * away;
    vec4 s = textureLod(first, uv + to * own, 0.0);
    sum += vec4(s.rgb, 1.0) * clamp(s.a / max(own, 0.5), 0.0, 1.0);
    over += textureLod(second, uv + to * around, 0.0);
  }
  base = vec4(sum.rgb / sum.a, own);
  front = over / 9.0;
}`;

export const MERGE = `
in vec2 uv;
uniform sampler2D scene, base, front;
uniform float focus, power, limit, calm;
out vec4 color;
vec4 smoothed(sampler2D map) {
  vec2 px = 0.6 / vec2(textureSize(map, 0));
  return 0.25 * (texture(map, uv + px * vec2(-1, -1)) + texture(map, uv + px * vec2(1, -1)) + texture(map, uv + px * vec2(-1, 1)) + texture(map, uv + px));
}
void main() {
  vec4 sharp = texture(scene, uv);
  float own = min(max(abs(sharp.a - focus) - calm, 0.0) * power, limit);
  vec3 c = mix(sharp.rgb, smoothed(base).rgb, smoothstep(0.25, 1.1, own));
  vec4 over = smoothed(front);
  color = vec4(c * (1.0 - over.a) + over.rgb, sharp.a);
}`;

export const BULB = `
layout(location = 0) in vec4 place;
layout(location = 1) in vec4 tint;
layout(location = 2) in vec4 habit;
uniform sampler2D scene;
uniform mat3 basis;
uniform vec3 eye;
uniform vec4 crop;
uniform vec2 sway, size;
uniform float aspect, tanX, nearest, home, focus, power, limit, time, still, calm;

out vec2 corner;
out vec3 shine;
out float rim, radius;
void main() {
  vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.0 - 1.0;
  vec3 v = transpose(basis) * (place.xyz - eye);
  float z = -v.z;
  float disp = 1.0 / (z * nearest);
  vec2 q = vec2(v.x / (z * tanX) * 0.5 + 0.5, 0.5 - v.y / (z * tanX) * aspect * 0.5) + sway * (disp - home);
  vec2 at = (q - crop.xy) / crop.zw;
  at.y = 1.0 - at.y;
  float blur = min(max(abs(disp - focus) - calm, 0.0) * power, limit) * 2.0;
  float point = size.x * 0.0011 * place.w * (disp * 1.1 + 0.35);
  radius = max(blur, point) + 1.0;
  float seen = 0.0;
  for (int i = 0; i < 9; i++) {
    float a = float(i) * 2.39996;
    float r = i == 0 ? 0.0 : sqrt(float(i) / 9.0) * max(radius * 0.5, 1.5);
    seen += step(texture(scene, at + vec2(cos(a), sin(a)) * r / size).a, disp + 0.012);
  }
  seen /= 9.0;
  float t = time * still;
  float slow = sin(t * habit.x + habit.y * 6.283) * 0.5 + 0.5;
  float drift = sin(t * habit.x * 0.37 + habit.y * 17.0) * 0.5 + 0.5;
  float live = 1.0 - habit.z * (0.75 * slow * slow + 0.25 * drift);
  float level = habit.w;
  float area = max(radius * radius, 3.0);
  float energy = size.x * size.x * 0.0000165 * place.w * place.w;
  float spread = pow(energy / area, 0.62);
  rim = smoothstep(4.0, 14.0, radius);
  shine = tint.rgb * live * level * seen * spread * mix(2.6, 1.0, rim);
  corner = c * (radius + 1.0) / radius;
  gl_Position = seen * live * level < 0.004 ? vec4(2.0) : vec4((at + c * (radius + 1.0) / size) * 2.0 - 1.0, 0.0, 1.0);
}`;

export const BULB_COLOR = `
in vec2 corner;
in vec3 shine;
in float rim, radius;
out vec4 color;
void main() {
  float r = length(corner);
  float edge = 1.0 - smoothstep(1.0 - 1.6 / radius, 1.0 + 0.4 / radius, r);
  float ring = smoothstep(0.72, 0.97, r) * 0.55;
  float core = exp(-r * r * 3.0) * 2.4;
  float body = mix(core, 0.72 + ring - 0.12 * corner.y, rim);
  color = vec4(shine * edge * body, 0.0);
}`;

export const COPY = `
in vec2 uv;
uniform sampler2D scene;
out vec4 color;
void main() { color = vec4(min(texture(scene, uv).rgb, vec3(12.0)), 1.0); }`;

export const FINISH = `
in vec2 uv;
uniform sampler2D scene, haze;
uniform vec2 size, edge;
uniform float time, reveal, grain, dense, drift, glow, exposure, tint, contrast, window;
uniform vec3 deep, mist, warmth;
out vec4 color;
${NOISE}
vec3 wide(vec2 p, float lod) {
  vec2 e = exp2(lod) / vec2(textureSize(haze, 0)) * 0.6;
  return (textureLod(haze, p, lod).rgb * 2.0 + textureLod(haze, p + e, lod).rgb + textureLod(haze, p - e, lod).rgb + textureLod(haze, p + vec2(e.x, -e.y), lod).rgb + textureLod(haze, p + vec2(-e.x, e.y), lod).rgb) / 6.0;
}
void main() {
  vec4 s = texture(scene, uv);
  vec3 c = s.rgb;
  vec3 near = wide(uv, 2.2), mid = wide(uv, 3.8), broad = wide(uv, 5.4);
  c = mix(c, near * 0.4 + mid * 0.35 + broad * 0.25, 0.14 * glow) + (near + mid + broad) * 0.07 * glow;
  float far = 1.0 - smoothstep(0.1, 0.8, s.a);
  float bank = cloud(vec2(uv.x * 2.4 - time * 0.01, uv.y * 3.6));
  float fog = dense * far + drift * bank * far * smoothstep(0.9, 0.35, uv.y);
  c = mix(c, mist + broad * 0.4, clamp(fog, 0.0, 0.8));
  c = 1.0 - exp(-c * exposure);
  float y = dot(c, vec3(0.25, 0.62, 0.13));
  c = mix(vec3(y), c, tint);
  c = deep + c * (warmth - deep);
  c = mix(c, c * c * (3.0 - 2.0 * c), contrast);
  c = pow(max(c, 0.0), vec3(1.0 / 2.2));
  vec2 px = uv * size;
  float tick = floor(time * 9.0);
  c += (hash(px + tick * 17.0) + hash(px * 0.5 + tick * 5.0 + 40.0) - 1.0) * grain * (1.0 - 0.5 * y);
  vec2 middle = size * 0.5, b = abs(px - middle) - (middle - size.x * (edge.x + edge.y));
  float out_ = length(max(b, 0.0)) + min(max(b.x, b.y), 0.0) - size.x * edge.x;
  float a = 1.0 - smoothstep(-size.x * edge.y - 0.5, size.x * edge.y * 0.5 + 0.5, out_);
  a = mix(1.0, a, window) * reveal;
  color = vec4(clamp(c, 0.0, 1.0) * a, a);
}`;
