// Shaders for the ground and for water.
//
// Ground: five textures (grass, mud, rock, sand, pebbly shore) chosen by
// slope, height above the nearest water and closeness to the sea, blended by
// their own relief so stones poke through grass rather than fading into it.
// Ground under water is darkened and tinted by the depth of water above it
// (light travels down to the bed and back up to your eye).
//
// Water: a clear surface that reflects the sky by the Fresnel law, carries
// ripples (drifting on lakes and the sea, running downstream in streams) and
// fades to nothing at the shoreline, which falls exactly where the water
// plane meets the drawn ground.
import * as THREE from 'three';
import {SKY_GLSL, shared} from './sky.js';
import {range, MORPH_START, TOP, QUADS, chunkSize} from './world.js';

const MORPH_GLSL = /* glsl */`
uniform vec2 uMorph;
uniform float uSpacing;
uniform float uLift;
// Distance for detail: across the ground, combined with your height above it
// (the same measure chunks.js uses to choose chunks).
float morphFactor(vec3 wp) {
  float d = length(vec2(distance(wp.xz, cameraPosition.xz), uLift));
  return clamp((d - uMorph.x) / (uMorph.y - uMorph.x), 0.0, 1.0);
}
// Slide odd grid vertices onto their even neighbour as k goes to 1.
vec2 morphXZ(vec2 xz, float k) {
  vec2 odd = mod(floor(xz / uSpacing + 0.5), 2.0);
  return xz - odd * uSpacing * k;
}`;

const GROUND_VERT = /* glsl */`
${MORPH_GLSL}
attribute float aMorph;
attribute vec4 aNrm;
attribute float aWater;
attribute float aWaterC;
attribute vec4 aShade;
attribute float aCoast;
centroid varying vec3 vWorld;
centroid varying vec3 vNormal;
centroid varying float vWater;
centroid varying vec4 vShade;
centroid varying float vCoast;
void main() {
  vec4 wp = vec4(position, 1.0);
  float k = morphFactor(wp.xyz);
  wp.xz = morphXZ(wp.xz, k);
  wp.y = mix(position.y, aMorph, k);
  // Water level blended between levels exactly like the ground, so the two
  // never disagree about what is under water.
  float water = mix(aWater, aWaterC, k);
  if (aWater < -10000.0) {
    // Skirt: tucked just under the surface, so it only fills cracks.
    water += 20000.0;
    float d = distance(wp.xz, cameraPosition.xz);
    wp.y -= 0.03 + d * d * 6e-7;
  }
  vec2 n2 = mix(aNrm.xy, aNrm.zw, k);
  vNormal = normalize(vec3(n2.x, sqrt(max(0.0, 1.0 - dot(n2, n2))), n2.y));
  vWorld = wp.xyz;
  vWater = water;
  vShade = aShade;
  vCoast = aCoast;
  gl_Position = projectionMatrix * viewMatrix * wp;
}`;

const GROUND_FRAG = /* glsl */`
precision highp sampler2DArray;
${SKY_GLSL}
uniform sampler2DArray uColor;
uniform sampler2DArray uNormal;
centroid varying vec3 vWorld;
centroid varying vec3 vNormal;
centroid varying float vWater;
centroid varying vec4 vShade;
centroid varying float vCoast;               // 1 at the sea, 0 from 120 m inland

// Layers: 0 grass, 1 mud, 2 rock, 3 sand, 4 shore.
vec4 colorAt(vec2 uv, float layer) { return texture(uColor, vec3(uv, layer)); }
vec4 normalAt(vec2 uv, float layer) { return texture(uNormal, vec3(uv, layer)); }

void main() {
  vec3 N = normalize(vNormal);
  vec3 toCam = cameraPosition - vWorld;
  float dist = length(toCam);
  vec3 V = toCam / dist;
  float slope = 1.0 - N.y;
  float above = vWorld.y - vWater;
  float kind = vShade.w;                       // 0 sea, 0.47 lake, 0.94 stream
  float lakeK = smoothstep(0.2, 0.4, kind) * (1.0 - smoothstep(0.7, 0.85, kind));
  float streamK = smoothstep(0.7, 0.85, kind);
  float n1 = vnoise(vWorld.xz / 31.0), n2 = vnoise(vWorld.xz / 7.3), n3 = vnoise(vWorld.xz / 190.0);

  // Material weights.
  float wRock = smoothstep(0.13, 0.27, slope + (n1 - 0.5) * 0.14 + (n3 - 0.5) * 0.12);
  float seaSide = 1.0 - smoothstep(0.2, 0.6, kind);
  // Beaches: a band of sand 30-80 m deep along the sea, low and not too steep.
  float beach = smoothstep(0.38 + n1 * 0.3, 0.6 + n1 * 0.3, vCoast + (n2 - 0.5) * 0.08);
  float wSand = beach * (1.0 - smoothstep(1.6 + n1 * 1.6, 3.6 + n1 * 2.0, vWorld.y)) * (1.0 - wRock * 0.8);
  float bank = smoothstep(0.35 + n2 * 0.35, 0.85, vShade.z) * (1.0 - smoothstep(0.3, 0.9 + n1 * 0.8, above));
  // Lake shores: a pebbly line at the water's edge, soft mud further out.
  float waterline = bank * (1.0 - smoothstep(0.25, 0.7, -above));
  float lakeBed = lakeK * smoothstep(0.15, 0.6, -above);
  // The shore band is only a metre or so of height: drawn close up, faded
  // where the ground's cells are too coarse to follow it cleanly.
  float rim = 1.0 - smoothstep(160.0, 520.0, dist);
  // Stream beds are stony up to the waterline; the banks above are damp earth.
  float streamBed = bank * streamK * (1.0 - smoothstep(0.05, 0.3 + n2 * 0.2, above));
  float wShore = (streamBed + waterline * lakeK * smoothstep(0.4, 0.7, n2)) * (1.0 - seaSide) * rim;
  float wMud = max(max(waterline * lakeK * (1.0 - smoothstep(0.4, 0.7, n2)) * rim, lakeBed), (bank * streamK - streamBed) * 0.3);
  float marsh = smoothstep(0.6, 0.78, n3 * 0.7 + n1 * 0.3) * (1.0 - smoothstep(6.0, 22.0, vWorld.y)) * (1.0 - wSand);
  wMud = max(wMud, marsh * 0.85 * (1.0 - wRock));
  // Worn, bare patches here and there.
  float bare = smoothstep(0.78, 0.9, vnoise(vWorld.xz / 11.0) * 0.5 + n1 * 0.5) * (1.0 - wRock) * (1.0 - wSand) * 0.55;
  wMud = max(wMud, bare);
  float wGrass = max(0.0, 1.0 - wRock - wSand - wShore - wMud);

  // Texture coordinates: planar from above; rock is also projected from the
  // side on steep faces so cliffs are not smeared.
  vec2 uvTop = vWorld.xz;
  float side = smoothstep(0.35, 0.6, slope);
  vec2 uvSide = abs(N.x) > abs(N.z) ? vWorld.zy : vWorld.xy;

  // Sample each layer that matters; relief (blue of the normal map) decides
  // which material wins where two meet.
  vec3 albedo = vec3(0.0); vec2 bump = vec2(0.0); float best = -1.0, total = 0.0;
  vec4 c, nm; float w;
  #define LAYER(W, UV, L) w = W; if (w > 0.01) { c = colorAt(UV, L); nm = normalAt(UV, L); float hw = w + nm.b * 0.55; \
    float e = max(hw - (best - 0.28), 0.0); if (hw > best) best = hw; \
    albedo += c.rgb * e; bump += (nm.rg * 2.0 - 1.0) * e; total += e; }
  // Grass at two scales so its pattern never repeats visibly.
  if (wGrass > 0.01) {
    vec4 g1 = colorAt(uvTop / 2.6, 0.0), g2 = colorAt(uvTop / 9.7 + 0.37, 0.0);
    vec4 gn = normalAt(uvTop / 2.6, 0.0);
    vec3 gcol = mix(g1.rgb, g2.rgb, 0.45);
    // Real turf is darker and less saturated than a lawn photo.
    gcol = mix(vec3(dot(gcol, vec3(0.3, 0.55, 0.15))), gcol, 0.6) * 0.78;
    // Drier and yellower on high, exposed ground; lusher low down.
    float dry = smoothstep(0.3, 0.85, n3 * 0.8 + vnoise(vWorld.xz / 61.0) * 0.4 + (vWorld.y - 60.0) / 300.0 - 0.1);
    float lush = smoothstep(0.55, 0.9, vnoise(vWorld.xz / 43.0 + 11.0)) * (1.0 - dry);
    float hue = vnoise(vWorld.xz / 23.0 - 5.0);
    gcol *= mix(vec3(0.9, 1.0, 0.82), vec3(1.25, 1.05, 0.62), dry) * mix(vec3(1.0), vec3(0.78, 0.86, 0.8), lush)
          * mix(vec3(1.02, 1.0, 0.92), vec3(0.92, 1.0, 1.04), hue) * (0.78 + 0.4 * n1);
    float hw = wGrass + gn.b * 0.55, e = max(hw - (best - 0.28), 0.0);
    if (hw > best) best = hw;
    albedo += gcol * e; bump += (gn.rg * 2.0 - 1.0) * e; total += e;
  }
  LAYER(wMud, uvTop / 3.2, 1.0)
  LAYER(wSand, uvTop / 3.6, 3.0)
  LAYER(wShore, uvTop / 2.2, 4.0)
  if (wRock > 0.01) {
    vec4 rt = colorAt(uvTop / 7.0, 2.0), rs = colorAt(uvSide / 7.0, 2.0);
    vec4 nt = normalAt(uvTop / 7.0, 2.0);
    vec4 rc = mix(rt, rs, side);
    float hw = wRock + mix(nt.b, rs.a * 0.0 + nt.b, side) * 0.55, e = max(hw - (best - 0.28), 0.0);
    if (hw > best) best = hw;
    albedo += rc.rgb * vec3(0.95, 0.93, 0.9) * e; bump += (nt.rg * 2.0 - 1.0) * e * (1.0 - side * 0.6); total += e;
  }
  albedo /= max(total, 1e-4); bump /= max(total, 1e-4);

  // Detail normals fade with distance to avoid shimmering.
  float detail = 1.0 - smoothstep(30.0, 220.0, dist);
  vec3 n = normalize(N + vec3(bump.x, 0.0, -bump.y) * 0.9 * detail);

  // Wet ground just above the waterline.
  float damp = max(smoothstep(0.55, 0.95, vShade.z) * (1.0 - smoothstep(0.1, 0.5, above)) * mix(0.35, 1.0, rim), (1.0 - smoothstep(0.0, 0.25, above)) * seaSide * 0.6);
  albedo *= 1.0 - 0.38 * damp;
  // Anything under water is wet through: darker and a little richer.
  float soaked = smoothstep(0.0, 0.04, -above);
  albedo = mix(albedo, albedo * albedo * 1.6, soaked * 0.5) * (1.0 - 0.25 * soaked);
  // Stream beds: wet stones under a film of algae, darker than dry gravel.
  albedo *= mix(vec3(1.0), vec3(0.5, 0.52, 0.42), soaked * streamK);

  float sun = vShade.x, ao = vShade.y;
  float ndl = max(dot(n, uSun), 0.0);
  vec3 skyLight = mix(vec3(0.17, 0.18, 0.16), vec3(0.42, 0.55, 0.78), n.y * 0.5 + 0.5);
  vec3 light = uSunColor * ndl * sun + skyLight * ao;
  vec3 col = albedo * light;
  // A little sheen on wet ground.
  vec3 hlf = normalize(uSun + V);
  col += uSunColor * pow(max(dot(n, hlf), 0.0), 60.0) * 0.25 * damp * sun;

  // Under water: absorbed on the way down to the bed and back up.
  if (above < 0.0) {
    float depth = -above;
    float path = depth / max(V.y, 0.12) + depth / max(uSun.y, 0.2);
    vec3 sigma = mix(mix(vec3(0.42, 0.13, 0.085), vec3(0.34, 0.12, 0.13), lakeK), vec3(0.62, 0.5, 0.78), streamK);
    vec3 trans = exp(-sigma * path);
    vec3 scatter = mix(mix(vec3(0.020, 0.060, 0.075), vec3(0.030, 0.055, 0.040), lakeK), vec3(0.032, 0.036, 0.026), streamK) * (uSunColor.g * 0.35 + 0.25);
    // Caustics: bright, slowly crawling light on shallow beds.
    vec2 cp = vWorld.xz * 0.9;
    float ca = vnoise(cp + uTime * 0.35) + vnoise(cp * 1.7 - uTime * 0.27);
    float caustic = pow(1.0 - abs(ca - 1.0), 8.0) * smoothstep(0.02, 0.25, depth) * exp(-depth * 1.2) * sun * detail;
    col = col * trans * (1.0 + caustic * 0.45) + scatter * (1.0 - trans.g);
  }

  col = applyFog(col, vWorld);
  gl_FragColor = vec4(col, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

const WATER_VERT = /* glsl */`
${MORPH_GLSL}
attribute vec3 aTerrain;
attribute vec4 aFlow;
centroid varying vec3 vWorld;
varying float vDepth;
varying vec4 vFlow;
varying float vRibbon;
void main() {
  vec4 wp = vec4(position, 1.0);
  vRibbon = 0.0;
  if (aTerrain.x < -50000.0) {
    // A stream drawn as a ribbon over farther, coarser ground. Depth runs
    // from 0 at the banks to the middle.
    vRibbon = 1.0;
    vDepth = position.y - (aTerrain.x + 100000.0);
    float dist = distance(wp.xyz, cameraPosition);
    // At least a couple of pixels across, so streams stay visible from afar.
    float hw = length(aTerrain.yz);
    if (hw > 0.0) wp.xz += aTerrain.yz / hw * max(0.0, dist * 0.0012 - hw);
    // Pulled toward you (which changes nothing on screen) so the coarse
    // ground around the channel can't hide it.
    wp.xyz += (cameraPosition - wp.xyz) / dist * min(uSpacing * 1.2, dist * 0.3);
  } else {
    float k = morphFactor(wp.xyz);
    wp.xz = morphXZ(wp.xz, k);
    wp.y = mix(position.y, aTerrain.z, k);
    vDepth = wp.y - mix(aTerrain.x, aTerrain.y, k);
  }
  vWorld = wp.xyz;
  vFlow = aFlow;
  gl_Position = projectionMatrix * viewMatrix * wp;
}`;

const WATER_FRAG = /* glsl */`
${SKY_GLSL}
uniform sampler2D uRipples;
centroid varying vec3 vWorld;
varying float vDepth;
varying vec4 vFlow;
varying float vRibbon;

vec2 ripple(vec2 uv) { return texture2D(uRipples, uv).rg * 2.0 - 1.0; }

void main() {
  if (vDepth <= 0.0) discard;
  vec3 toCam = cameraPosition - vWorld;
  float dist = length(toCam);
  vec3 V = toCam / dist;
  float kind = vFlow.z;                         // 0 sea, 0.47 lake, 0.94 stream
  float streamK = smoothstep(0.7, 0.85, kind), seaK = 1.0 - smoothstep(0.2, 0.4, kind);
  vec2 flow = vFlow.xy * 2.5;
  float speed = length(flow);

  vec2 slopeN;
  if (streamK > 0.5) {
    // Flow map: two phases of ripples carried downstream, crossfaded.
    float t = uTime * 0.6;
    float p0 = fract(t), p1 = fract(t + 0.5);
    vec2 uv = vWorld.xz / 2.2;
    vec2 a = ripple(uv - flow * p0 * 0.45), b = ripple(uv - flow * p1 * 0.45 + 0.5);
    float m = abs(p0 * 2.0 - 1.0);
    slopeN = mix(a, b, m) * (0.35 + 0.35 * min(speed, 1.5)) + ripple(uv * 3.1 - flow * t * 0.3) * 0.12;
  } else {
    float s = mix(0.55, 1.0, seaK);
    vec2 uv1 = vWorld.xz / mix(7.0, 16.0, seaK) + vec2(uTime * 0.011, uTime * 0.007);
    vec2 uv2 = vWorld.xz / mix(3.1, 5.5, seaK) - vec2(uTime * 0.016, -uTime * 0.012);
    slopeN = (ripple(uv1) * 0.6 + ripple(uv2) * 0.4) * 0.32 * s;
  }
  // Calm down distant ripples so the surface does not sparkle into noise.
  slopeN *= mix(1.0, 0.35, smoothstep(40.0, 900.0, dist));
  vec3 n = normalize(vec3(slopeN.x, 1.0, slopeN.y));

  float ndv = max(dot(n, V), 0.0);
  float fresnel = 0.02 + 0.98 * pow(1.0 - ndv, 5.0);
  vec3 r = reflect(-V, n);
  r.y = abs(r.y);
  vec3 refl = skyColor(r);
  // Low reflections pick up the dark shore around the water.
  refl = mix(vec3(0.07, 0.085, 0.07), refl, smoothstep(0.0, 0.12, r.y) * 0.75 + 0.25);
  float sunVis = vFlow.w;
  float sr = max(dot(r, uSun), 0.0);
  vec3 spec = uSunColor * (pow(sr, 700.0) * 60.0 + pow(sr, 60.0) * 0.6) * sunVis * 0.25 * (0.3 + 0.7 * fresnel);

  // White water where streams run fast, and a faint foam line on the sea.
  float foam = 0.0;
  if (streamK > 0.5) foam = smoothstep(1.5, 2.4, speed) * smoothstep(0.55, 0.85, vnoise(vWorld.xz * vec2(2.1, 1.7) - flow * uTime * 0.8)) * 0.6;
  foam += seaK * (1.0 - smoothstep(0.0, 0.12, vDepth)) * smoothstep(0.45, 0.75, vnoise(vWorld.xz * 0.9 + uTime * 0.2)) * 0.7;
  foam = min(foam, 1.0) * 0.75;
  vec3 foamCol = vec3(0.85, 0.88, 0.88) * (uSunColor * max(uSun.y, 0.0) * sunVis * 0.6 + vec3(0.35, 0.42, 0.5));
  vec3 surface = mix(refl, foamCol, foam);
  float alpha = mix(fresnel, 1.0, foam);
  if (vRibbon > 0.5) {
    // Ribbon streams have no bed drawn beneath them: show the body of the
    // water itself, dark and a little green, under the reflection.
    vec3 body = vec3(0.03, 0.045, 0.04) * (uSunColor * max(uSun.y, 0.0) * sunVis + vec3(0.35, 0.45, 0.55));
    surface = mix(body, surface, alpha);
    alpha = 0.92;
  }

  // Fade out exactly at the shore.
  float edge = smoothstep(0.0, 0.06 + dist * 0.0006, vDepth);
  alpha *= edge;
  float t = fogTrans(vWorld);
  surface = surface * t + hazeColor(vWorld) * (1.0 - t);
  // Premultiplied: the reflection covers the ground below by alpha, the
  // sun's glint adds on top.
  gl_FragColor = vec4(toScreen(surface) * alpha + toScreen(spec * t * edge), alpha);
}`;

// One material per detail level, differing only in the morph range.
export function makeMaterials(ground, ripples) {
  const terrain = [], water = [];
  for (let level = 0; level <= TOP; level++) {
    // The blend completes 2% inside the range, so rounding can never leave a
    // boundary vertex part-way and open a hairline gap.
    const morph = {value: new THREE.Vector2(MORPH_START * range(level), 0.98 * range(level))};
    const spacing = {value: chunkSize(level) / QUADS};
    terrain.push(new THREE.ShaderMaterial({
      uniforms: {...shared, uMorph: morph, uSpacing: spacing, uColor: {value: ground.color}, uNormal: {value: ground.normal}},
      vertexShader: GROUND_VERT, fragmentShader: GROUND_FRAG,
    }));
    water.push(new THREE.ShaderMaterial({
      uniforms: {...shared, uMorph: morph, uSpacing: spacing, uRipples: {value: ripples}},
      vertexShader: WATER_VERT, fragmentShader: WATER_FRAG,
      transparent: true, depthWrite: false,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      premultipliedAlpha: true,
    }));
  }
  return {terrain, water};
}
