'use strict';

// Rede primeiro, cache só quando não há conexão: as vagas nunca ficam velhas
// para quem está online. Mude a versão se a lista de arquivos mudar.
const PREFIXO = 'radar-vagas-';
const CACHE = PREFIXO + 'v2';
const TAILWIND = 'https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4';
// Precisa ser igual ao endereço usado no index.html.
const FONTES = 'https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap';
const EXTERNOS = ['https://fonts.googleapis.com', 'https://fonts.gstatic.com'];
const ESSENCIAIS = ['./', './manifest.json', './icon-192.png', './icon-512.png'];
// Podem falhar sem impedir a instalação (CDN fora do ar, robô que ainda não rodou).
const OPCIONAIS = [TAILWIND, FONTES, './vagas_aprovadas.json'];

self.addEventListener('install', evento => {
  evento.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await cache.addAll(ESSENCIAIS);
    await Promise.allSettled(OPCIONAIS.map(url => cache.add(url)));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', evento => {
  evento.waitUntil((async () => {
    // O domínio github.io é dividido com outros projetos: só apaga os caches deste.
    const nomes = await caches.keys();
    await Promise.all(nomes.filter(n => n.startsWith(PREFIXO) && n !== CACHE).map(n => caches.delete(n)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', evento => {
  const { request } = evento;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  const externo = url.href === TAILWIND || EXTERNOS.includes(url.origin);
  if (url.origin !== location.origin && !externo) return;

  // O painel pede o JSON com ?t=..., então a chave do cache ignora a query.
  const chave = externo ? url.href
    : request.mode === 'navigate' ? new URL('./', location).href
    : url.origin + url.pathname;

  evento.respondWith((async () => {
    const cache = await caches.open(CACHE);
    try {
      const resposta = await fetch(url.href === TAILWIND ? TAILWIND : request);
      if (resposta.ok) evento.waitUntil(cache.put(chave, resposta.clone()));
      return resposta;
    } catch (erro) {
      const salva = await cache.match(chave);
      if (salva) return salva;
      throw erro;
    }
  })());
});
