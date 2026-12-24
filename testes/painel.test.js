'use strict';
// Erros que deixariam o app em branco: sintaxe, elemento que não existe e arquivo fora do site.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ler = nome => fs.readFileSync(path.join(__dirname, '..', nome), 'utf8');
const html = ler('index.html');

test('o script da página não tem erro de sintaxe', () => {
  for (const [, codigo] of html.matchAll(/<script(?![^>]*src)[^>]*>([\s\S]*?)<\/script>/g)) new Function(codigo);
});

test("todo $('id') existe na página", () => {
  for (const [, id] of html.matchAll(/\$\('([\w-]+)'\)/g)) assert.ok(html.includes(`id="${id}"`), id);
});

test('todo script local é publicado e fica disponível sem internet', () => {
  const publicacao = ler('.github/workflows/rodar_robo.yml'), cache = ler('sw.js');
  for (const [, nome] of html.matchAll(/<script src="\.\/([\w.-]+)"/g)) {
    assert.match(publicacao, new RegExp('cp .*' + nome.replace('.', '\\.')), nome);
    assert.ok(cache.includes(`'./${nome}'`), nome);
  }
});
