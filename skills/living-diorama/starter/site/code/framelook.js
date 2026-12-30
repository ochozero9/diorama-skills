import { MOVER_COLOR } from "./shaders.js";

const GRADE = `
uniform float exposure;
uniform vec3 deep, warmth;
vec3 graded(vec3 c) {
  c = 1.0 - exp(-c * exposure);
  c = deep + c * (warmth - deep);
  return pow(max(c, 0.0), vec3(1.0 / 2.2));
}`;
const PROJECT = `
uniform mat3 basis;
uniform vec3 eye;
uniform vec4 crop;
uniform vec2 sway;
uniform float aspect, tanX, nearest, home;
vec4 seen(vec3 p) {
  vec3 v = transpose(basis) * (p - eye);
  float z = -v.z, disp = 1.0 / (z * nearest);
  vec2 q = vec2(v.x / (z * tanX) * 0.5 + 0.5, 0.5 - v.y / (z * tanX) * aspect * 0.5) + sway * (disp - home);
  vec2 clip = (q - crop.xy) / crop.zw * 2.0 - 1.0;
  return vec4(clip.x * z, -clip.y * z, (1.0 - 2.0 * disp) * z, z);
}`;

export const MODEL = `
layout(location = 0) in vec3 place;
layout(location = 1) in vec3 light;
uniform float span, gain, gammaIn;
out vec3 lit;
${PROJECT}
void main() {
  lit = pow(light, vec3(gammaIn)) * gain;
  gl_Position = seen(place * span);
}`;

export const MODEL_COLOR = `
in vec3 lit;
out vec4 color;
${GRADE}
void main() { color = vec4(graded(lit), 1.0); }`;

export const DOTS = `
layout(location = 0) in vec3 place;
layout(location = 1) in vec3 tint;
uniform float dot_;
out vec3 hue;
${PROJECT}
void main() {
  hue = tint;
  gl_Position = seen(place);
  gl_PointSize = max(3.0, dot_ / gl_Position.w);
}`;

export const DOTS_COLOR = `
in vec3 hue;
out vec4 color;
void main() {
  float r = length(gl_PointCoord * 2.0 - 1.0);
  color = vec4(hue * exp(-r * r * 3.5) * (1.0 - smoothstep(0.8, 1.0, r)), 0.0);
}`;

export const FRAME_MOVER = MOVER_COLOR.replace("out vec4 color;", `out vec4 color;${GRADE}`).replace(/color = vec4\((.*), disp\);/, "color = vec4(graded($1), 1.0);");
