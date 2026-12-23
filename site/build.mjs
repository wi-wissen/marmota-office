// SPDX-License-Identifier: AGPL-3.0-only
// Builds the website into site/dist. No dependencies: node site/build.mjs
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const site = dirname(fileURLToPath(import.meta.url));
const dist = join(site, 'dist');
const origin = 'https://marmota-office.wi7.net';
const repository = 'https://github.com/wi-wissen/marmota-office';
const read = file => readFileSync(join(site, file), 'utf8');
const write = (file, text) => { mkdirSync(dirname(join(dist, file)), { recursive: true }); writeFileSync(join(dist, file), text); };

// Set "release" in config.json to a version such as "1.0.0" once its GitHub release (tag v1.0.0) exists.
const { release } = JSON.parse(read('config.json'));
const codes = ['en', 'de', 'fr'];
const texts = Object.fromEntries(codes.map(code => [code, JSON.parse(read(`lang/${code}.json`))]));

// Sends visitors of the English page to their language, unless they came from a page of this site or chose one.
const redirect = `<script>(function(){try{if(document.referrer.indexOf(location.origin+'/')===0)return;var l;try{l=localStorage.getItem('language')}catch(e){}
l=l||(navigator.languages&&navigator.languages[0]||navigator.language||'').slice(0,2).toLowerCase();
if(l==='de'||l==='fr')location.replace('/'+l+'/'+location.search+location.hash)}catch(e){}})()</script>`;
const remember = `<script>document.querySelector('.languages').addEventListener('click',function(e){var a=e.target.closest('a');try{if(a)localStorage.setItem('language',a.lang)}catch(e){}})</script>`;

// Fetches a hidden screenshot as soon as its program is pointed at or focused; without a mouse shortly after the page is ready.
const fetchEarly = `<script>(function(){function get(id){document.querySelectorAll('.pane.'+id+' img[loading]').forEach(function(i){i.loading='eager';new Image().src=i.currentSrc||i.src})}
document.querySelectorAll('.pick span').forEach(function(s){var id=s.querySelector('input').id;['pointerenter','focusin'].forEach(function(n){s.addEventListener(n,function(){get(id)},{once:true})})});
if(matchMedia('(hover: none)').matches)addEventListener('load',function(){setTimeout(function(){document.querySelectorAll('.pick input').forEach(function(i){get(i.id)})},800)})})()</script>`;

const icons = `<link rel="icon" href="/assets/icons/suite.svg" type="image/svg+xml">
<link rel="icon" href="/assets/favicon-96.png" type="image/png" sizes="96x96">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">`;

const shot = (code, t, { image, alt, caption }, first) => {
  const file = `/assets/screenshots/${image}-${code}`;
  return `<figure><a href="${file}-2080.webp" title="${t.enlarge}"><img src="${file}-1040.webp" srcset="${file}-1040.webp 1040w, ${file}-2080.webp 2080w" sizes="(max-width: 1080px) 96vw, 1040px" width="2080" height="1299" alt="${alt}"${first ? '' : ' loading="lazy"'}></a>${caption ? `<figcaption>${caption}</figcaption>` : ''}</figure>`;
};

const arrow = `<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 4v11m-5-5 5 5 5-5M5 20h14"/></svg>`;
// The sign of FlatPark from its badge (https://flatpark.org/badges/get-it-on-flatpark.svg)
const flatpark = `<svg width="32" height="32" viewBox="6 6 52 52" aria-hidden="true"><rect x="6" y="6" width="52" height="52" rx="14" fill="#2f80e0"/><path d="M32 15 46.7 23.5V40.5L32 49 17.3 40.5V23.5Z" fill="#fff"/><rect x="25.5" y="25.5" width="13" height="13" rx="3" fill="#2f7fe0"/></svg>`;
const released = t => `<div class="get">
<a class="button" href="${repository}/releases/download/v${release}/Marmota-Office-${release}-Setup.exe">${arrow}<span><small>${t.windows}</small> ${t.download}</span></a>
<a class="button" href="https://flatpark.org/apps/net.wi7.MarmotaOffice">${flatpark}<span><small>${t.linux}</small> FlatPark</span></a>
</div>
<p class="note">Version ${release}. <a href="${repository}/releases/tag/v${release}">${t.all}</a></p>`;

const page = code => {
  const t = texts[code], url = origin + t.path, image = `${origin}/assets/og-${code}.png`;
  return `<!DOCTYPE html>
<html lang="${code}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
${code === 'en' ? redirect + '\n' : ''}<title>${t.title}</title>
<meta name="description" content="${t.description}">
<link rel="canonical" href="${url}">
${codes.map(c => `<link rel="alternate" hreflang="${c}" href="${origin}${texts[c].path}">`).join('\n')}
<link rel="alternate" hreflang="x-default" href="${origin}/">
${icons}
<link rel="preload" href="/assets/fonts/figtree-subset.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/style.css">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Marmota Office">
<meta property="og:title" content="${t.title}">
<meta property="og:description" content="${t.description}">
<meta property="og:url" content="${url}">
<meta property="og:locale" content="${t.locale}">
${codes.filter(c => c !== code).map(c => `<meta property="og:locale:alternate" content="${texts[c].locale}">`).join('\n')}
<meta property="og:image" content="${image}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="${t.ogAlt}">
<meta name="twitter:card" content="summary_large_image">
</head>
<body>
<nav class="languages" aria-label="${t.languages}">${codes.map(c => `<a href="${texts[c].path}" lang="${c}" hreflang="${c}"${c === code ? ' aria-current="page"' : ''}>${texts[c].name}</a>`).join('')}</nav>
<header>
<img src="/assets/icons/suite.svg" alt="" width="104" height="104">
<h1>Marmota Office</h1>
<p class="lead">${t.lead}</p>
${release ? released(t.released) : `<a class="button" href="${repository}/releases">${t.pending.button}</a>
<p class="note">${t.pending.note}</p>`}
</header>
<main>
<div class="apps">
<fieldset class="pick"><legend class="sr">${t.choose}</legend>
${Object.entries(t.apps).map(([id, app], i) => `<span><input type="radio" name="app" id="${id}"${i ? '' : ' checked'}><label for="${id}"><img src="/assets/icons/${id}.svg" alt="" width="60" height="60">${app.name}</label></span>`).join('\n')}
</fieldset>
${Object.entries(t.apps).map(([id, app], i) => `<section class="pane ${id}" aria-label="${app.name}"><p>${app.text}</p>${app.shots.map(s => shot(code, t, s, !i)).join('\n')}</section>`).join('\n')}
</div>
${t.sections.map(s => `<section class="about"><h2>${s.title}</h2><div>${s.text.map(p => `<p>${p}</p>`).join('\n')}</div></section>`).join('\n')}
</main>
<footer><p>${t.legal}</p></footer>
${remember}
${fetchEarly}
</body>
</html>
`;
};

const notFound = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>404 | Marmota Office</title>
${icons}
<link rel="stylesheet" href="/style.css">
</head>
<body>
<main class="missing"><img src="/assets/icons/suite.svg" alt="" width="104" height="104"><h1>404</h1>
${codes.map(c => `<p lang="${c}">${texts[c].notFound} <a href="${texts[c].path}">Marmota Office</a></p>`).join('\n')}
</main>
</body>
</html>
`;

rmSync(dist, { recursive: true, force: true });
cpSync(join(site, 'assets'), join(dist, 'assets'), { recursive: true });
for (const name of ['suite', 'documents', 'spreadsheets', 'presentations'])
  write(`assets/icons/${name}.svg`, read(`../icons/app/${name}.svg`).replace(/\s*<!--[\s\S]*?-->/g, ''));
for (const code of codes) write(join(texts[code].path, 'index.html'), page(code));
write('style.css', read('style.css'));
write('404.html', notFound);
write('CNAME', 'marmota-office.wi7.net\n');
write('robots.txt', `User-agent: *\nAllow: /\nSitemap: ${origin}/sitemap.xml\n`);
write('sitemap.xml', `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
${codes.map(code => `<url><loc>${origin}${texts[code].path}</loc>${codes.map(c => `<xhtml:link rel="alternate" hreflang="${c}" href="${origin}${texts[c].path}"/>`).join('')}<xhtml:link rel="alternate" hreflang="x-default" href="${origin}/"/></url>`).join('\n')}
</urlset>
`);
console.log(`Built ${codes.length} languages, ${release ? `release ${release}` : 'no release yet'}`);
