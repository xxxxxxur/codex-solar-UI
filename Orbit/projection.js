// The glass and cabin never move. Only the 624 x 594 actor crop changes.
// Decode once per shot. Every packed bit corresponds to a 1080p camera pixel.
async function unpackDepth(encoded) {
  const bytes = Uint8Array.fromBase64
    ? Uint8Array.fromBase64(encoded)
    : Uint8Array.from(atob(encoded), (c) => c.charCodeAt(0));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"));
  const masks = new Uint8Array(await new Response(stream).arrayBuffer());
  const fixed = 240 * 1080;
  const stride = 78 * 594;
  if (masks.length !== fixed + stride * 450) throw Error("深度通道不完整");
  for (let i = fixed + stride; i < masks.length; i++) masks[i] ^= masks[i - stride];
  return {
    window: masks.subarray(0, fixed),
    actor: (frame) => masks.subarray(fixed + stride * frame, fixed + stride * (frame + 1)),
  };
}

// The columns are projected tangent vectors on the actual Blender pane.
// Preserve their perspective divide. The centre follows the film's glint.
function glassMatrix(shot, frame) {
  const phase = (2 * Math.PI * frame) / 450;
  const x = shot.beacon[0] + 0.0019 * Math.sin(2 * phase);
  const y = shot.beacon[1] + 0.005 * Math.sin(3 * phase);
  const [origin, right, up] = shot.basis.map(([u, v, z]) => [u * z, v * z, z]);
  function tangent(point, scale) {
    const dx = point[0] - origin[0];
    const dy = point[1] - origin[1];
    const dz = point[2] - origin[2];
    const gain = scale / Math.hypot((dx - x * dz) * 1920, (dy - y * dz) * 1080);
    return [dx * gain, dy * gain, dz * gain];
  }
  return [...tangent(right, 0.94), ...tangent(up, -1), x, y, 1];
}

function createProjector(canvas) {
  const gl = canvas.getContext("webgl2", { alpha: true, premultipliedAlpha: true, antialias: false });
  if (!gl) throw Error("全息投影需要 WebGL 2");
  const program = gl.createProgram();
  function shader(type, source) {
    const part = gl.createShader(type);
    gl.shaderSource(part, source);
    gl.compileShader(part);
    if (!gl.getShaderParameter(part, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(part));
    gl.attachShader(program, part);
    gl.deleteShader(part);
  }
  shader(
    gl.VERTEX_SHADER,
    `#version 300 es
    uniform mat3 glass;
    out vec2 uv;
    void main(){
      uv = vec2(gl_VertexID & 1, gl_VertexID >> 1);
      vec3 p = glass * vec3((uv - .5) * vec2(1200.,840.), 1.);
      gl_Position = vec4(2.*p.x - p.z, p.z - 2.*p.y, 0., p.z);
    }`,
  );
  shader(
    gl.FRAGMENT_SHADER,
    `#version 300 es
    precision highp float;
    precision highp usampler2D;
    uniform sampler2D engraving;
    uniform usampler2D pane;
    uniform usampler2D actor;
    uniform int cropLeft;
    in vec2 uv;
    out vec4 light;

    bool bitAt(usampler2D maskTex, ivec2 p) {
      uint word = texelFetch(maskTex, ivec2(p.x >> 3, p.y), 0).r;
      return (word & (128u >> uint(p.x & 7))) != 0u;
    }
    void main(){
      ivec2 pixel = ivec2(gl_FragCoord.x, 1080. - gl_FragCoord.y);
      if(!bitAt(pane,pixel)) discard;
      ivec2 local = pixel - ivec2(cropLeft,378);
      if(all(greaterThanEqual(local,ivec2(0))) && all(lessThan(local,ivec2(624,594))) && bitAt(actor,local)) discard;
      // Optical bloom belongs to the light on the glass, not the camera.
      // Test the depth AFTER spreading the light so it cannot leak on hair.
      vec4 line = texture(engraving,uv);
      vec4 bloom = textureLod(engraving,uv,2.4)*.62 + textureLod(engraving,uv,4.4)*.85;
      light = min(vec4(1.),line + bloom);
    }`,
  );
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  const location = (key) => gl.getUniformLocation(program, key);
  const transform = location("glass");
  const crop = location("cropLeft");
  const textures = ["engraving", "pane", "actor"].map((key, i) => {
    const texture = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + i);
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, i ? gl.NEAREST : gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, i ? gl.NEAREST : gl.LINEAR_MIPMAP_LINEAR);
    gl.uniform1i(location(key), i);
    return texture;
  });
  let lastDepth, lastFrame;
  function upload(unit, w, h, bytes) {
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8UI, w, h, 0, gl.RED_INTEGER, gl.UNSIGNED_BYTE, bytes);
  }
  return {
    draw(shot, depth, frame, art) {
      if (lastDepth !== depth) {
        upload(1, 240, 1080, depth.window);
        gl.uniform1i(crop, Math.round(shot.crop * 1920));
        lastDepth = depth;
        lastFrame = -1;
      }
      if (lastFrame !== frame) {
        upload(2, 78, 594, depth.actor(frame));
        gl.uniformMatrix3fv(transform, false, glassMatrix(shot, frame));
        lastFrame = frame;
      }
      if (art) {
        gl.activeTexture(gl.TEXTURE0);
        gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, art);
        gl.generateMipmap(gl.TEXTURE_2D);
      }
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    },
    dispose() {
      textures.forEach((texture) => gl.deleteTexture(texture));
      gl.deleteProgram(program);
    },
  };
}
