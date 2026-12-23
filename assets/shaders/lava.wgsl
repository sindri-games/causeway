// Lava: a dark crust broken into plates, with fire showing in the cracks
// between them, the plates creeping and the cracks breathing brighter and
// dimmer. Drawn on the lake round a burning island and on every lava pool, so
// everything comes from the pixel's world position and the pools line up with
// the lake.
//
// The tint is the crust's color, which is how a mood darkens or warms it. The
// params are strengths:
//   x  heat: how bright the cracks burn (0..2)
//   y  how fast the crust creeps (0..1)
//   z  how much of the surface is open fire rather than crust (0..1)
//   w  alpha: 1 for the lake, which is the whole floor, less to let it fade

fn lava_hash(p: vec2<f32>) -> f32 {
    let q = fract(p * vec2<f32>(127.1, 311.7));
    return fract((q.x + q.y) * 43758.5453 + dot(q, q + 19.19));
}

fn lava_noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let f = fract(p);
    let u = f * f * (3.0 - 2.0 * f);
    let a = lava_hash(i);
    let b = lava_hash(i + vec2<f32>(1.0, 0.0));
    let c = lava_hash(i + vec2<f32>(0.0, 1.0));
    let d = lava_hash(i + vec2<f32>(1.0, 1.0));
    return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

// How far a point is from the crack at the edge of its crust plate: 0 on the
// crack, rising into the plate. Plates are cells of a jittered grid, and the
// distance is the gap between the nearest and second-nearest centre.
fn lava_cracks(p: vec2<f32>) -> f32 {
    let cell = floor(p);
    var nearest = 9.0;
    var second = 9.0;
    for (var j = -1; j <= 1; j++) {
        for (var i = -1; i <= 1; i++) {
            let c = cell + vec2<f32>(f32(i), f32(j));
            let jitter = vec2<f32>(lava_hash(c), lava_hash(c + vec2<f32>(7.0, 3.0)));
            let d = length(p - c - jitter);
            if d < nearest {
                second = nearest;
                nearest = d;
            } else if d < second {
                second = d;
            }
        }
    }
    return second - nearest;
}

// How far a point is outside the board, an 8 x 8 square from (24, 24).
fn lava_shore(p: vec2<f32>) -> f32 {
    let q = abs(p - vec2<f32>(28.0)) - vec2<f32>(3.4);
    return length(max(q, vec2<f32>(0.0))) + min(max(q.x, q.y), 0.0) - 0.6;
}

fn sprite_shader(input: SpriteShaderInput) -> vec4<f32> {
    let t = input.time;
    let creep = input.params.y;
    let at = input.world_position.xz;
    // The crust drifts and is warped slowly, so the plates seem to float.
    let drift = vec2<f32>(t * 0.05, t * 0.03) * creep;
    let warp = vec2<f32>(lava_noise(at * 0.55 + drift), lava_noise(at.yx * 0.55 - drift)) - 0.5;
    let p = at * 0.46 + warp * 0.8 + drift;

    // The lake is a ground for the board to stand on, so it is quiet: broad
    // dark plates with an ember-red seam round each, and only near the island,
    // where the lava is working at the rock, does it burn bright.
    let shore = lava_shore(at);
    let near = 1.0 - smoothstep(-0.2, 3.2, shore + (lava_noise(at * 0.7 + drift) - 0.5) * 2.2);
    let gap = lava_cracks(p);
    let vein = 1.0 - smoothstep(0.0, 0.03 + near * 0.05, gap);
    let warmth = (1.0 - smoothstep(0.0, 0.32, gap)) * (0.06 + near * 0.34);
    // Some stretches of seam have all but gone out, others still run.
    let running = smoothstep(0.25, 0.75, lava_noise(p * 0.8 + vec2<f32>(t * 0.04, 3.0)));
    // Here and there the crust has broken open into a pool of fire.
    let open = smoothstep(1.06 - input.params.z * 0.42, 1.08, lava_noise(p * 0.7 + vec2<f32>(t * 0.05, 0.0)) + near * 0.16);
    let breath = 0.82 + 0.18 * sin(t * 1.1 + lava_noise(p * 0.5) * 6.28);
    let lit = max(vein * (0.12 + 0.24 * running + 0.7 * near), open) + warmth;
    let heat = clamp(lit * breath, 0.0, 1.0) * input.params.x;

    // The plates: cooler and paler in their middles, grained, each a shade
    // apart, so they read as rock rather than as a hole.
    let grain = lava_noise(at * 3.1) * 0.6 + lava_noise(at * 7.3) * 0.4;
    let dome = smoothstep(0.05, 0.6, gap);
    let crust = input.color.rgb * (0.55 + 0.55 * dome) * (0.72 + 0.56 * grain);
    let fire = mix(vec3<f32>(0.62, 0.085, 0.015), vec3<f32>(1.0, 0.5, 0.12), smoothstep(0.45, 1.15, heat));
    let color = mix(crust, fire, clamp(heat * 1.15, 0.0, 1.0));
    return vec4<f32>(color, clamp(input.params.w, 0.0, 1.0));
}
