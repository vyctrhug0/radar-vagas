'use strict';
// Dados fictícios: o repositório é público.
const test = require('node:test');
const assert = require('node:assert');
const Curriculo = require('../curriculo.js');

const base = Curriculo.validarBase({
  app: 'radar-vagas-curriculo', nome: 'Pessoa Ficticia', contatos: ['telefone ficticio'], areas: ['A'],
  resumo: 'Trabalho há 7 anos.', competencias: ['C1', 'C2'], formacao: ['F'],
  experiencias: [{ empresa: 'Empresa X', cargos: ['Cargo'], itens: ['um', 'dois', 'tres'] }]
});
const vaga = { titulo: 'Cargo', empresa: 'Empresa Y' };

function gemini(...respostas) {
  const pedidos = [];
  const buscar = async (url, opcoes) => {
    pedidos.push(opcoes.body);
    const r = respostas.shift();
    return { ok: r.status === undefined, status: r.status ?? 200, json: async () => ({ candidates: [{ content: { parts: [{ text: JSON.stringify(r) }] } }] }) };
  };
  return { buscar, pedidos };
}

test('recusa arquivo que não é currículo-base', () => {
  assert.strictEqual(Curriculo.validarBase({ nome: 'x' }), null);
});

test('resumo com número inventado volta ao original', () => {
  const c = Curriculo.aplicar(base, { resumo: 'Trabalho há 15 anos.' });
  assert.strictEqual(c.resumo, base.resumo);
  assert.ok(c.resumoOriginal);
});

test('a IA não recebe nome nem contatos', async () => {
  const g = gemini({ resumo: 'Novo.' }, { mensagem: 'Olá, tudo bem.' });
  await Curriculo.gerar(base, vaga, 'chave', g.buscar);
  await Curriculo.gerarMensagem(base, vaga, 'chave', g.buscar);
  for (const corpo of g.pedidos) assert.doesNotMatch(corpo, /Ficticia|telefone ficticio/);
});

test('mensagem é assinada no aparelho e tenta o segundo modelo', async () => {
  const g = gemini({ status: 503 }, { mensagem: 'Olá.' });
  assert.strictEqual(await Curriculo.gerarMensagem(base, vaga, 'chave', g.buscar), 'Olá.\n\nPessoa Ficticia');
});

test('chave recusada avisa o usuário', async () => {
  const g = gemini({ status: 403 });
  await assert.rejects(Curriculo.gerar(base, vaga, 'chave', g.buscar), /recusou a chave/);
});

test('gera um PDF', async () => {
  const texto = await Curriculo.pdf(Curriculo.aplicar(base, {})).text();
  assert.match(texto, /^%PDF-1\.4/);
  assert.match(texto, /%%EOF\n$/);
});
