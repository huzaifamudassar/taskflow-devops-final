// Frontend build step: copies public/ -> dist/ and stamps the build version
// into index.html. Used by `npm run build`, the Dockerfile and the CI pipeline.
const fs = require('fs');
const path = require('path');

const src = path.join(__dirname, 'public');
const dist = path.join(__dirname, 'dist');
const version = process.env.APP_VERSION || 'local';

fs.rmSync(dist, { recursive: true, force: true });
fs.mkdirSync(dist, { recursive: true });

for (const file of fs.readdirSync(src)) {
  let content = fs.readFileSync(path.join(src, file));
  if (file === 'index.html') {
    content = content.toString().replace('__APP_VERSION__', version);
  }
  fs.writeFileSync(path.join(dist, file), content);
  console.log(`built dist/${file}`);
}
console.log(`Frontend build complete (version: ${version})`);
