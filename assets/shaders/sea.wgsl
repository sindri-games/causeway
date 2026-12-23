// The sea round Causeway's islands: shallow and clear at the shore, deep
// further out, a slow swell rolling across it, light glinting off the crests
// and foam breaking along the island's edge.
//
// Drawn on flat tiles laid over the world, so everything comes from the
// pixel's world position. The tile's tint is the deep water's color, which is
// how a mood recolors the sea. The params are strengths:
//   x  swell, how much the rolling bands lighten and darken (0..1)
//   y  foam along the shore (0..1)
//   z  glints off the crests (0..1)
//   w  rain on the water, rings spreading where drops land (0..1)

// The island's footprint, an 8 x 8 board from (24, 24), and the causeway
// running east from its middle.
const ISLAND_MIN: vec2<f32> = vec2<f32>(24.0, 24.0);
const ISLAND_MAX: vec2<f32> = vec2<f32>(32.0, 32.0);
// How round its corners are: no island fills the corners of its board.
const SHORE_ROUND: f32 = 2.6;
// How far the island's shallows reach, in world units.
const REACH: f32 = 3.4;

fn sea_hash(p: vec2<f32>) -> f32 {
    let q = fract(p * vec2<f32>(127.1, 311.7));
    return fract((q.x + q.y) * 43758.5453 + dot(q, q + 19.19));
}

fn sea_noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let f = fract(p);
    let u = f * f * (3.0 - 2.0 * f);
    let a = sea_hash(i);
    let b = sea_hash(i + vec2<f32>(1.0, 0.0));
    let c = sea_hash(i + vec2<f32>(0.0, 1.0));
    let d = sea_hash(i + vec2<f32>(1.0, 1.0));
    return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

// How far a point is outside the island's square, rounded at the corners.
fn shore_distance(p: vec2<f32>) -> f32 {
    let centre = (ISLAND_MIN + ISLAND_MAX) * 0.5;
    let half = (ISLAND_MAX - ISLAND_MIN) * 0.5 - vec2<f32>(SHORE_ROUND);
    let q = abs(p - centre) - half;
    return length(max(q, vec2<f32>(0.0))) + min(max(q.x, q.y), 0.0) - SHORE_ROUND;
}

fn sprite_shader(input: SpriteShaderInput) -> vec4<f32> {
    let p = input.world_position.xz;
    let t = input.time;
    let deep = input.color.rgb;
    let reach = REACH;

    // Shallows: the deep color lifted towards turquoise near the shore. Sand
    // does not lie in the shape of a board, so the depth wanders: long bars and
    // bays, then a finer ragged edge on them.
    let d = shore_distance(p);
    let bars = (sea_noise(p * 0.33 + vec2<f32>(3.7, 9.1)) - 0.5) * 4.6 + (sea_noise(p * 1.1) - 0.5) * 1.1;
    let depth = max(d + bars * smoothstep(0.0, 1.6, d), 0.0);
    let shallow_mix = 1.0 - smoothstep(0.0, reach, depth);
    // Shallows are the deep water lit through, so they darken with it at night.
    let shallow = deep * 2.1 + vec3<f32>(0.0, 0.03, 0.022) * (deep.g * 10.0);
    // Light through the ripples, a slow net of it over the sand.
    let net = abs(sea_noise(p * 1.9 + vec2<f32>(t * 0.16, t * 0.1)) - sea_noise(p * 1.9 - vec2<f32>(t * 0.12, -t * 0.15)));
    let caustic = (1.0 - smoothstep(0.0, 0.09, net)) * shallow_mix;
    var color = mix(deep, shallow, shallow_mix * shallow_mix) * (1.0 + caustic * 0.3 * (1.0 - input.params.w));

    // The swell: broad bands rolling diagonally, broken up by slow noise.
    let rolling = sin(dot(p, vec2<f32>(0.42, 0.31)) - t * 0.9)
        + 0.6 * sin(dot(p, vec2<f32>(-0.23, 0.57)) - t * 0.65);
    let warp = sea_noise(p * 0.35 + vec2<f32>(t * 0.05, -t * 0.04));
    let swell = (rolling * 0.25 + (warp - 0.5)) * input.params.x;
    color *= 1.0 + swell * 0.35;

    // Glints: small bright flecks where crests catch the light, drifting.
    // Most of the sea is no crest, and the noise is only paid for on one.
    let crest = smoothstep(0.6, 1.4, rolling);
    if crest > 0.0 && input.params.z > 0.0 {
        let fleck = sea_noise(p * 7.0 + vec2<f32>(t * 0.6, t * 0.45))
            * sea_noise(p * 11.0 - vec2<f32>(t * 0.4, -t * 0.7));
        let glint = smoothstep(0.7, 0.85, fleck) * crest * input.params.z * 0.9;
        color += vec3<f32>(1.0, 0.97, 0.9) * max(glint, 0.0);
    }

    // Foam: washing in and out against the rock, with a line or two of it let
    // go on the swell, broken wherever the noise says and never closing into a
    // ring round the board.
    var foam = 0.0;
    if d < 2.6 {
        let wander = (sea_noise(p * 0.8 + vec2<f32>(t * 0.06, 0.0)) - 0.5) * 1.1;
        let wash = 0.16 + 0.1 * sin(t * 1.3 + p.x * 0.7 + p.y * 0.5) + wander * 0.12;
        let lace = smoothstep(0.35, 0.72, sea_noise(p * 3.6 + vec2<f32>(t * 0.3, t * 0.2)));
        let edge = 1.0 - smoothstep(0.0, max(wash, 0.05), abs(d));
        let let_go = fract(t * 0.09 + sea_noise(p * 0.25) * 0.5);
        let line = 1.0 - smoothstep(0.0, 0.07, abs(d + wander * 0.8 - 0.3 - let_go * 1.7));
        let broken = smoothstep(0.5, 0.72, sea_noise(p * 0.95 + vec2<f32>(5.0, t * 0.08)));
        foam = clamp((edge * lace * smoothstep(0.3, 0.6, sea_noise(p * 0.7 + 11.0)) * 0.7 + line * broken * lace * (1.0 - let_go) * 0.8) * input.params.y, 0.0, 1.0);
        color = mix(color, vec3<f32>(0.8, 0.88, 0.9) * (0.45 + deep * 1.5), foam);
    }

    // Rain: in each small cell of water a drop lands now and then and a ring
    // spreads from it and fades, cells out of step with each other.
    let rain = clamp(input.params.w, 0.0, 1.0);
    if rain > 0.0 {
        var rings = 0.0;
        for (var layer = 0; layer < 2; layer++) {
            let shift = f32(layer) * 0.37;
            let q = p * 1.1 + vec2<f32>(shift, shift * 1.7);
            let cell = floor(q);
            let h = sea_hash(cell + vec2<f32>(f32(layer) * 13.0, 7.0));
            let phase = fract(t * (0.9 + h * 0.5) + h * 7.0);
            let centre = cell + vec2<f32>(0.25, 0.25) + vec2<f32>(h, fract(h * 17.0)) * 0.5;
            let radius = phase * 0.45;
            let ring = 1.0 - smoothstep(0.0, 0.035, abs(length(q - centre) - radius));
            // Only some cells have a drop at any moment, more in heavier rain.
            let falling = step(sea_hash(cell + vec2<f32>(floor(t * (0.9 + h * 0.5) + h * 7.0), 3.0)), rain * 0.45);
            rings += ring * (1.0 - phase) * falling;
        }
        color += vec3<f32>(0.55, 0.62, 0.68) * rings * 0.3 * (0.3 + deep * 3.0);
    }

    // Clearer at the shore, so the seabed shows through, and deeper out.
    let alpha = mix(max(input.color.a, 0.985), input.color.a * 0.7, shallow_mix) + foam * 0.3;
    return vec4<f32>(color, clamp(alpha, 0.0, 1.0));
}
