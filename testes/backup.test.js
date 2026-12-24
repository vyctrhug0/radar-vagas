'use strict';
const test = require('node:test');
const assert = require('node:assert');
const Backup = require('../backup.js');

test('cifra e decifra, sem texto legível no arquivo', async () => {
  const dados = { mensagens: { a: 'Olá, sou Pessoa Ficticia' } };
  const pacote = await Backup.cifrar(dados, 'senha-de-teste');
  assert.doesNotMatch(JSON.stringify(pacote), /Ficticia/);
  assert.deepStrictEqual(await Backup.decifrar(pacote, 'senha-de-teste'), dados);
});

test('senha errada não abre', async () => {
  const pacote = await Backup.cifrar({ x: 1 }, 'senha-de-teste');
  await assert.rejects(Backup.decifrar(pacote, 'outra-senha'));
});
